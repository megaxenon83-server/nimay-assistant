"""Nimay - sanntids samtale med ekte mikrofon, avbrytelse og latensmaling.

Arkitektur (hybrid):
    mikrofon -> VAD -> STT -> LLM (strommende) -> TTS per setning -> avspilling
                    ^                                            |
                    +---------- barge-in: stopp avspilling ------+

Alt kjorer lokalt. Ingen sky, ingen API-noekler.

Malet er a kunne svare pa:
  - Hvor lang tid tar det fra brukeren slutter a snakke til forste horbare lyd?
  - Klarer vi a holde lyden kontinuerlig (underruns), gitt at TTS har RTF < 1?
  - Hvor ofte avbryter brukeren, og reagerer vi raskt nok?
"""
from __future__ import annotations

import json
import queue
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

import numpy as np


@dataclass
class TurnMetrics:
    turn: int
    user_text: str = ""
    reply_text: str = ""
    speech_end_ts: float = 0.0
    stt_done_ts: float = 0.0
    llm_first_token_ts: float = 0.0
    first_audio_ready_ts: float = 0.0
    first_audio_played_ts: float = 0.0
    playback_end_ts: float = 0.0
    barge_in_ts: float = 0.0
    underruns: int = 0
    audio_seconds: float = 0.0
    interrupted: bool = False
    extra: Dict = field(default_factory=dict)

    def summary(self) -> dict:
        def d(a, b):
            return round(b - a, 3) if a and b else None
        return {
            "turn": self.turn,
            "user": self.user_text,
            "reply": self.reply_text,
            "stt_s": d(self.speech_end_ts, self.stt_done_ts),
            "llm_ttft_s": d(self.stt_done_ts, self.llm_first_token_ts),
            "tts_first_audio_s": d(self.llm_first_token_ts, self.first_audio_ready_ts),
            "tid_til_forste_lyd_s": d(self.speech_end_ts, self.first_audio_played_ts),
            "barge_in_reaction_s": d(self.barge_in_ts, self.first_audio_played_ts) if self.barge_in_ts else None,
            "underruns": self.underruns,
            "interrupted": self.interrupted,
            **self.extra,
        }


class Player:
    """Avspilling med buffer, underrun-telling og umiddelbar stopp (barge-in)."""

    def __init__(self, sample_rate: int = 24000, blocksize: int = 1024, device=None):
        import sounddevice as sd
        self.sd = sd
        self.sample_rate = sample_rate
        self.blocksize = blocksize
        self.queue: "queue.Queue[np.ndarray]" = queue.Queue()
        self.current = np.zeros(0, dtype=np.float32)
        self.pos = 0
        self.underruns = 0
        self.playing = False
        self.started = False
        self.recent = np.zeros(4096, dtype=np.float32)
        self._lock = threading.Lock()
        self.stream = sd.OutputStream(samplerate=sample_rate, channels=1, dtype="float32",
                                      blocksize=blocksize, device=device, callback=self._cb)
        self.stream.start()

    def _cb(self, outdata, frames, time_info, status):  # noqa: ANN001
        out = np.zeros(frames, dtype=np.float32)
        filled = 0
        while filled < frames:
            if self.pos >= len(self.current):
                try:
                    self.current = self.queue.get_nowait()
                    self.pos = 0
                except queue.Empty:
                    self.current = np.zeros(0, dtype=np.float32)
                    break
            take = min(frames - filled, len(self.current) - self.pos)
            out[filled:filled + take] = self.current[self.pos:self.pos + take]
            self.pos += take
            filled += take
        if filled < frames and self.playing and self.started:
            self.underruns += 1
            self.on_underrun()
        # oppdater referansebuffer (det vi faktisk spiller) for ekko-demping
        with self._lock:
            self.recent = np.concatenate([self.recent[len(out):], out]) if len(out) < len(self.recent) else out.copy()
        outdata[:] = out.reshape(-1, 1)

    def push(self, audio: np.ndarray):
        if len(audio):
            self.started = True
            self.queue.put(audio.astype(np.float32, copy=False))

    def pending(self) -> bool:
        return (not self.queue.empty()) or (self.pos < len(self.current))

    def stop(self):
        """Stopp umiddelbart - brukes ved barge-in."""
        with self._lock:
            self.queue.queue.clear()
            self.current = np.zeros(0, dtype=np.float32)
            self.pos = 0
            self.underruns = 0
            self.started = False

    def wait_until_done(self, timeout: float = 60.0):
        t0 = time.perf_counter()
        while self.pending() and time.perf_counter() - t0 < timeout:
            time.sleep(0.02)

    def close(self):
        try:
            self.stream.stop()
            self.stream.close()
        except Exception:
            pass


class VAD:
    """Silero VAD med hangover, sa vi ikke kutter midt i en naturlig pause."""

    def __init__(self, sample_rate: int = 16000, threshold: float = 0.5,
                 min_silence_ms: int = 650, min_speech_ms: int = 200):
        from silero_vad import load_silero_vad
        self.model = load_silero_vad()
        self.sr = sample_rate
        self.threshold = threshold
        self.min_silence = min_silence_ms / 1000.0
        self.min_speech = min_speech_ms / 1000.0

    def is_speech(self, block: np.ndarray) -> float:
        import torch
        t = torch.from_numpy(block.astype(np.float32))
        with torch.no_grad():
            return float(self.model(t, self.sr).item())


class Asr:
    def __init__(self, model: str = "NbAiLab/nb-whisper-large", device: str = "cuda"):
        import torch
        from transformers import pipeline
        self.pipe = pipeline("automatic-speech-recognition", model=model,
                             device=0 if (device == "cuda" and torch.cuda.is_available()) else -1,
                             torch_dtype=torch.float16 if device == "cuda" else torch.float32)

    def transcribe(self, audio: np.ndarray, sample_rate: int) -> str:
        import torch
        import torchaudio
        a = audio.astype(np.float32)
        if sample_rate != 16000:
            a = torchaudio.functional.resample(torch.from_numpy(a), sample_rate, 16000).numpy()
        out = self.pipe({"array": a, "sampling_rate": 16000},
                        generate_kwargs={"language": "no", "task": "transcribe"})
        return out["text"].strip()


class Llm:
    def __init__(self, model: str, host: str = "http://127.0.0.1:11434", system: str = ""):
        import requests
        self.requests = requests
        self.model = model
        self.host = host
        self.system = system

    def stream(self, user_text: str, on_token: Callable[[str], None],
               cancel: threading.Event, history: Optional[List[dict]] = None) -> str:
        messages = [{"role": "system", "content": self.system}]
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": user_text})
        parts = []
        with self.requests.post(self.host + "/api/chat",
                                json={"model": self.model, "messages": messages, "stream": True,
                                      "options": {"num_ctx": 4096, "temperature": 0.7}},
                                stream=True, timeout=300) as r:
            r.raise_for_status()
            for line in r.iter_lines(decode_unicode=True):
                if cancel.is_set():
                    break
                if not line:
                    continue
                chunk = json.loads(line)
                piece = chunk.get("message", {}).get("content", "")
                if piece:
                    parts.append(piece)
                    on_token(piece)
                if chunk.get("done"):
                    break
        return "".join(parts)


def record_utterance(sd, vad: VAD, sample_rate: int = 16000, blocksize: int = 512,
                     max_seconds: float = 20.0, start_timeout: float = 8.0,
                     pre_roll_blocks: int = 6, device=None,
                     abort_flag: Optional[threading.Event] = None,
                     on_speech_start: Optional[Callable[[], None]] = None) -> Optional[np.ndarray]:
    """Venter pa tale, tar opp til stillhet. Returnerer float32-array eller None."""
    buf: List[np.ndarray] = []
    pre: List[np.ndarray] = []
    speaking = False
    silence_s = 0.0
    speech_s = 0.0
    t_start = time.perf_counter()
    block_s = blocksize / sample_rate
    with sd.InputStream(samplerate=sample_rate, channels=1, dtype="float32",
                        blocksize=blocksize, device=device) as stream:
        while True:
            if abort_flag is not None and abort_flag.is_set():
                return None
            data, _ = stream.read(blocksize)
            block = data[:, 0].copy()
            prob = vad.is_speech(block)
            if not speaking:
                pre.append(block)
                if len(pre) > pre_roll_blocks:
                    pre.pop(0)
                if prob >= vad.threshold:
                    speaking = True
                    buf = list(pre)
                    buf.append(block)
                    speech_s = block_s
                    if on_speech_start:
                        on_speech_start()
                elif time.perf_counter() - t_start > start_timeout:
                    return None
            else:
                buf.append(block)
                speech_s += block_s
                if prob >= vad.threshold:
                    silence_s = 0.0
                else:
                    silence_s += block_s
                if silence_s >= vad.min_silence and speech_s >= vad.min_speech:
                    break
                if speech_s >= max_seconds:
                    break
    audio = np.concatenate(buf) if buf else np.zeros(0, dtype=np.float32)
    return audio if len(audio) else None


def run_live(engine, asr, llm, *, system: str, turns: int = 3, input_device=None,
             output_device=None, log_path: Optional[str] = None, half_duplex: bool = True,
             on_metrics: Optional[Callable[[TurnMetrics], None]] = None,
             cancel_event: Optional[threading.Event] = None) -> List[TurnMetrics]:
    """Kjorer en levende samtale. Returnerer metrikker per tur."""
    import sounddevice as sd
    from .tts import synthesize

    sr_in = 16000
    player = Player(sample_rate=engine.sample_rate, device=output_device)
    vad = VAD(sample_rate=sr_in)
    metrics: List[TurnMetrics] = []
    history: List[dict] = []
    cancel = cancel_event or threading.Event()

    try:
        for turn in range(1, turns + 1):
            m = TurnMetrics(turn=turn)
            audio = record_utterance(sd, vad, sample_rate=sr_in, device=input_device,
                                     abort_flag=cancel)
            if audio is None:
                break
            m.speech_end_ts = time.perf_counter()

            m.user_text = asr.transcribe(audio, sr_in)
            m.stt_done_ts = time.perf_counter()

            # TTS-arbeider: syntetiserer setning for setning og skyver til avspilling
            seg_queue: "queue.Queue[str]" = queue.Queue()
            stop_flag = threading.Event()
            first_ready = {"ts": 0.0}
            audio_total = {"s": 0.0}

            def tts_worker():
                while not stop_flag.is_set():
                    try:
                        seg = seg_queue.get(timeout=0.1)
                    except queue.Empty:
                        continue
                    if seg is None:
                        break
                    res = synthesize(engine, seg, segment_timeout=25.0)
                    if stop_flag.is_set():
                        break
                    if len(res.audio):
                        if first_ready["ts"] == 0.0:
                            first_ready["ts"] = time.perf_counter()
                        audio_total["s"] += res.audio_seconds
                        player.push(res.audio)

            tw = threading.Thread(target=tts_worker, daemon=True)
            tw.start()

            buf = {"text": "", "first_ts": 0.0}
            boundary = set(".!?;:")

            def on_token(piece: str):
                if buf["first_ts"] == 0.0:
                    buf["first_ts"] = time.perf_counter()
                    m.llm_first_token_ts = buf["first_ts"]
                buf["text"] += piece
                # send hele setninger til TTS mens LLM fortsatt genererer
                while True:
                    text = buf["text"]
                    idx = max((text.rfind(c) for c in boundary), default=-1)
                    if idx < 12:
                        break
                    seg, buf["text"] = text[:idx + 1].strip(), text[idx + 1:]
                    if seg:
                        seg_queue.put(seg)

            reply = llm.stream(m.user_text, on_token, cancel, history=history)
            m.reply_text = reply
            if buf["text"].strip():
                seg_queue.put(buf["text"].strip())
            seg_queue.put(None)

            # forste lyd skal ut sa fort den er klar
            t0 = time.perf_counter()
            while first_ready["ts"] == 0.0 and player.queue.empty():
                time.sleep(0.01)
                if time.perf_counter() - t0 > 30:
                    break
            player.playing = True
            m.first_audio_ready_ts = first_ready["ts"] or time.perf_counter()
            m.first_audio_played_ts = time.perf_counter()

            # avspilling + barge-in: lytt mens vi snakker
            barge = threading.Event()
            if not half_duplex:
                def listen_for_barge():
                    try:
                        with sd.InputStream(samplerate=sr_in, channels=1, dtype="float32",
                                            blocksize=512, device=input_device) as st:
                            while player.pending() and not stop_flag.is_set():
                                d, _ = st.read(512)
                                if barge.is_set():
                                    break
                                p = vad.is_speech(d[:, 0])
                                if p >= vad.threshold + 0.15:
                                    barge.set()
                                    m.barge_in_ts = time.perf_counter()
                                    stop_flag.set()
                                    player.stop()
                                    break
                    except Exception:
                        pass

                bt = threading.Thread(target=listen_for_barge, daemon=True)
                bt.start()

            tw.join(timeout=240)
            player.wait_until_done(timeout=120)
            stop_flag.set()
            seg_queue.put(None)
            player.playing = False
            m.playback_end_ts = time.perf_counter()
            m.underruns = player.underruns
            m.audio_seconds = round(audio_total["s"], 2)
            m.interrupted = barge.is_set()
            player.underruns = 0
            history.extend([{"role": "user", "content": m.user_text},
                            {"role": "assistant", "content": reply}])
            metrics.append(m)
            if on_metrics:
                on_metrics(m)
            if m.interrupted:
                cancel.clear()
            print("[tur %d] %s" % (turn, json.dumps(m.summary(), ensure_ascii=False)), flush=True)
    finally:
        player.close()
        if log_path:
            import pathlib
            pathlib.Path(log_path).write_text(
                json.dumps([m.summary() for m in metrics], ensure_ascii=False, indent=2),
                encoding="utf-8")
    return metrics


class AdaptivePlayer(Player):
    """Avspiller med adaptiv forhandsbuffer.

    Ideen: vi vet ikke pa forhand hvor fort TTS-en produserer lyd. I stedet for en
    fast buffer starter vi med et lavt niva (lav latens) og oker det hver gang vi
    far et hull. Etter en periode uten hull trappes det langsomt ned igjen.

    Det gir lav latens nar genereringen er rask, og fa hull nar den er treg -
    uten at brukeren ma velge.
    """

    def __init__(self, sample_rate: int = 24000, blocksize: int = 1024, device=None,
                 start_ms: float = 250.0, min_ms: float = 150.0, max_ms: float = 2000.0,
                 step_ms: float = 120.0, decay_every_s: float = 8.0):
        super().__init__(sample_rate=sample_rate, blocksize=blocksize, device=device)
        self.target_s = start_ms / 1000.0
        self.min_s = min_ms / 1000.0
        self.max_s = max_ms / 1000.0
        self.step_s = step_ms / 1000.0
        self.decay_every_s = decay_every_s
        self._pending = []
        self._last_underrun = 0.0
        self._last_decay = time.time()
        self.buffer_events = []

    def on_underrun(self):
        now = time.time()
        if now - self._last_underrun > 0.5:
            old = self.target_s
            self.target_s = min(self.max_s, self.target_s + self.step_s)
            self.buffer_events.append({"tid": round(now, 2), "fra_ms": round(1000 * old),
                                       "til_ms": round(1000 * self.target_s)})
        self._last_underrun = now

    def push(self, audio):
        if not len(audio):
            return
        self._pending.append(audio)
        now = time.time()
        if now - self._last_decay > self.decay_every_s and self.target_s > self.min_s:
            self.target_s = max(self.min_s, self.target_s * 0.9)
            self._last_decay = now
        buffered = sum(len(a) for a in self._pending) / self.sample_rate
        if buffered >= self.target_s:
            for a in self._pending:
                super().push(a)
            self._pending = []

    def flush(self):
        for a in self._pending:
            super().push(a)
        self._pending = []

    def pending(self) -> bool:
        return bool(self._pending) or super().pending()


def target_buffer_ms(rtf: float, chunk_s: float = 1.2) -> float:
    """Tommelfingerregel for hvor mye buffer som trengs ved en gitt RTF."""
    if rtf <= 0.3:
        return 150.0
    if rtf <= 0.6:
        return 400.0
    if rtf <= 0.9:
        return 900.0
    return 2000.0