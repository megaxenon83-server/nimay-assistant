"""Nimay - TTS-laget med budsjett, tidsavbrudd og gjenoppretting.

Problemet som løses her: autoregressive TTS-modeller hender at de ikke emitterer
EOS. Da genererer de til token-taket, og en setning som skulle tatt 6 sekunder
bruker 130. Det er målt på både VoxCPM2 og Chatterbox (se rapporten).

Løsningen er fire lag, i denne rekkefølgen:
  1. SETNINGSDELING   - del teksten ved naturlige grenser, aldri midt i en klausul.
  2. TOKENBUDSJETT    - regn ut hvor mange lyd-tokens setningen trenger (+ margin)
                        og sett max_len der, i stedet for 2048 (som er 5,5 minutter).
  3. TIDSAVBRUDD      - watchdog som gir opp kallet og går videre til neste setning.
  4. GJENOPPRETTING   - ved tom/klippet/gjentakende/for lang lyd: prov igjen med nytt
                        seed, deretter fallback til en rask og palitelig motor.

Naturlighet bevares ved at vi bare deler ved . ! ? ; : og — og aldri kutter ord.
"""
from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, List, Optional

import numpy as np

# Norsk tale ligger rundt 12-15 tegn per sekund i normalt tempo.
CHARS_PER_SECOND = 13.0
# VoxCPM2 har 6.25 lyd-tokens per sekund.
TOKENS_PER_SECOND = 6.25


def split_sentences(text: str, max_chars: int = 180, min_chars: int = 8) -> List[str]:
    """Del ved naturlige grenser. Kutter aldri midt i et ord eller en klausul."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    # 1) setningsgrenser
    raw = re.split(r"(?<=[.!?])\s+", text)
    out: List[str] = []
    for part in raw:
        part = part.strip()
        if not part:
            continue
        if len(part) <= max_chars:
            out.append(part)
            continue
        # 2) for lange setninger: del ved semikolon, kolon og komma
        pieces = re.split(r"(?<=[;:])\s+|(?<=,)\s+", part)
        buf = ""
        for piece in pieces:
            cand = (buf + " " + piece).strip() if buf else piece
            if len(cand) <= max_chars:
                buf = cand
            else:
                if buf:
                    out.append(buf)
                buf = piece
        if buf:
            out.append(buf)
    # 3) slå sammen bittesmå biter med neste, så vi ikke får 2-ords-setninger
    merged: List[str] = []
    for s in out:
        if merged and len(s) < min_chars:
            merged[-1] = merged[-1] + " " + s
        else:
            merged.append(s)
    return merged


def estimate_audio_seconds(text: str) -> float:
    return max(0.6, len(text) / CHARS_PER_SECOND)


def token_budget(text: str, safety: float = 1.6, minimum: int = 24, maximum: int = 512) -> int:
    """Hvor mange lyd-tokens trengs + margin. Dette er kjernen i non-terminering-fiksen."""
    est = estimate_audio_seconds(text) * TOKENS_PER_SECOND * safety + 16
    return int(max(minimum, min(maximum, round(est))))


@dataclass
class SegmentResult:
    text: str
    audio: np.ndarray
    sample_rate: int
    tries: int
    gen_s: float
    budget: int
    quality_ok: bool
    engine: str
    notes: List[str] = field(default_factory=list)


@dataclass
class SpeechResult:
    audio: np.ndarray
    sample_rate: int
    segments: List[SegmentResult]
    total_gen_s: float
    engine: str

    @property
    def audio_seconds(self) -> float:
        return len(self.audio) / self.sample_rate

    def summary(self) -> dict:
        return {
            "engine": self.engine,
            "audio_s": round(self.audio_seconds, 3),
            "gen_s": round(self.total_gen_s, 3),
            "rtf": round(self.total_gen_s / self.audio_seconds, 3) if self.audio_seconds else None,
            "segments": [
                {"text": s.text[:80], "tries": s.tries, "gen_s": round(s.gen_s, 2),
                 "audio_s": round(len(s.audio) / s.sample_rate, 2), "budget": s.budget,
                 "ok": s.quality_ok, "notes": s.notes}
                for s in self.segments
            ],
        }


class Engine:
    """Felles grensesnitt. Hver motor implementerer _raw()."""
    name = "base"
    sample_rate = 24000
    supports_streaming = False

    def _raw(self, text: str, max_len: int, seed: Optional[int]) -> np.ndarray:
        raise NotImplementedError

    def _raw_stream(self, text: str, max_len: int, seed: Optional[int]):
        """Yield lydbiter mens de genereres. Standard: hele lyden i én bit."""
        yield self._raw(text, max_len, seed)

    def warmup(self) -> None:
        try:
            self._raw("Hei.", 24, 0)
        except Exception:
            pass


class VoxCPMEngine(Engine):
    name = "voxcpm2"

    def __init__(self, device: Optional[str] = None):
        from voxcpm import VoxCPM
        kw = {"load_denoiser": False}
        if device:
            kw["device"] = device
        self.model = VoxCPM.from_pretrained("openbmb/VoxCPM2", **kw)
        self.sample_rate = int(self.model.tts_model.sample_rate)
        self.supports_streaming = True

    def _raw(self, text, max_len, seed):
        import torch
        if seed is not None:
            torch.manual_seed(seed)
        wav = self.model.generate(text=text, cfg_value=2.0, inference_timesteps=10,
                                  max_len=int(max_len), retry_badcase=False)
        return np.asarray(wav, dtype=np.float32).squeeze()

    def _raw_stream(self, text, max_len, seed):
        """Ekte inkrementell generering: forste bit kommer lenge for setningen er ferdig."""
        import torch
        if seed is not None:
            torch.manual_seed(seed)
        for chunk in self.model.generate_streaming(text=text, cfg_value=2.0,
                                                   inference_timesteps=10, max_len=int(max_len)):
            arr = np.asarray(chunk, dtype=np.float32).squeeze()
            if arr.size:
                yield arr


class ChatterboxEngine(Engine):
    name = "chatterbox"
    sample_rate = 24000

    def __init__(self, exaggeration: float = 0.7, device: str = "cuda"):
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        self.model = ChatterboxMultilingualTTS.from_pretrained(device=device)
        self.sample_rate = self.model.sr
        self.exaggeration = exaggeration

    def _raw(self, text, max_len, seed):
        import torch
        if seed is not None:
            torch.manual_seed(seed)
        wav = self.model.generate(text, language_id="no",
                                  exaggeration=self.exaggeration, cfg_weight=0.3)
        if hasattr(wav, "detach"):
            wav = wav.detach().float().cpu().numpy()
        return np.asarray(wav, dtype=np.float32).squeeze()


class PiperEngine(Engine):
    name = "piper"
    sample_rate = 22050

    def __init__(self):
        import wave, tempfile, os
        from huggingface_hub import hf_hub_download
        from piper import PiperVoice
        folder = "no/no_NO/talesyntese/medium"
        name = "no_NO-talesyntese-medium"
        onnx = hf_hub_download("rhasspy/piper-voices", f"{folder}/{name}.onnx")
        hf_hub_download("rhasspy/piper-voices", f"{folder}/{name}.onnx.json")
        self.voice = PiperVoice.load(onnx)
        self.sample_rate = self.voice.config.sample_rate
        self._wave = wave
        self._tempfile = tempfile
        self._os = os

    def _raw(self, text, max_len, seed):
        import soundfile as sf
        fd, path = self._tempfile.mkstemp(suffix=".wav")
        self._os.close(fd)
        with self._wave.open(path, "wb") as wf:
            self.voice.synthesize_wav(text, wf)
        data, _ = sf.read(path)
        self._os.unlink(path)
        return np.asarray(data, dtype=np.float32).squeeze()


def _looks_bad(audio: np.ndarray, sr: int, expected_s: float) -> tuple[bool, str]:
    if audio is None or len(audio) == 0:
        return False, "tom lyd"
    dur = len(audio) / sr
    rms = float(np.sqrt(np.mean(audio ** 2)) + 1e-12)
    if rms < 0.002:
        return False, "nesten stille (rms %.4f)" % rms
    if dur < 0.25:
        return False, "for kort (%.2f s)" % dur
    if dur > expected_s * 2.5 + 2.0:
        return False, "for lang: %.1f s mot forventet %.1f s" % (dur, expected_s)
    return True, "ok"


def iter_synthesize(engine: Engine, text: str, *, max_retries: int = 2,
                    segment_timeout: float = 30.0, fallback: Optional[Engine] = None):
    """Genererer segment for segment. Gir hvert segment saa fort det er ferdig,
    slik at avspilling kan starte forste setning mens neste syntes."""
    segments = split_sentences(text)
    used_engine = engine
    for seg in segments:
        budget = token_budget(seg)
        expected = estimate_audio_seconds(seg)
        best: Optional[SegmentResult] = None
        for attempt in range(max_retries + 1):
            seed = 1000 + attempt * 17
            box: dict = {}

            def work():
                try:
                    box["audio"] = engine._raw(seg, budget, seed)
                except Exception as exc:  # noqa: BLE001
                    box["error"] = exc

            th = threading.Thread(target=work, daemon=True)
            t0 = time.perf_counter()
            th.start()
            th.join(segment_timeout)
            gen_s = time.perf_counter() - t0
            notes = []
            if th.is_alive():
                notes.append("tidsavbrudd etter %.0f s" % segment_timeout)
                ok = False
                audio = np.zeros(1, dtype=np.float32)
            elif "error" in box:
                notes.append("feil: %s" % box["error"])
                ok = False
                audio = np.zeros(1, dtype=np.float32)
            else:
                audio = box["audio"]
                ok, reason = _looks_bad(audio, engine.sample_rate, expected)
                if not ok:
                    notes.append(reason)

            cand = SegmentResult(text=seg, audio=audio, sample_rate=engine.sample_rate,
                                 tries=attempt + 1, gen_s=gen_s, budget=budget,
                                 quality_ok=ok, engine=engine.name, notes=notes)
            if ok:
                best = cand
                break
            if best is None or (len(cand.audio) > len(best.audio)):
                best = cand

        if (best is None or not best.quality_ok) and fallback is not None:
            t0 = time.perf_counter()
            try:
                audio = fallback._raw(seg, 0, None)
                gen_s = time.perf_counter() - t0
                ok, _ = _looks_bad(audio, fallback.sample_rate, expected)
                best = SegmentResult(text=seg, audio=audio, sample_rate=fallback.sample_rate,
                                     tries=1, gen_s=gen_s, budget=0, quality_ok=ok,
                                     engine=fallback.name, notes=["fallback"])
                used_engine = fallback
            except Exception as exc:  # noqa: BLE001
                best.notes.append("fallback feilet: %s" % exc)
        yield best


def synthesize(engine: Engine, text: str, *, max_retries: int = 2,
               segment_timeout: float = 30.0, fallback: Optional[Engine] = None,
               on_segment: Optional[Callable[[SegmentResult], None]] = None) -> SpeechResult:
    """Synter hele teksten, men internt segment for segment."""
    t_start = time.perf_counter()
    results: List[SegmentResult] = []
    engine_name = engine.name
    for r in iter_synthesize(engine, text, max_retries=max_retries,
                             segment_timeout=segment_timeout, fallback=fallback):
        results.append(r)
        engine_name = r.engine
        if on_segment:
            on_segment(r)

    if not results:
        return SpeechResult(np.zeros(1, dtype=np.float32), engine.sample_rate, [], 0.0, engine.name)

    sr = results[0].sample_rate
    parts = []
    for r in results:
        a = r.audio
        if r.sample_rate != sr and len(a):
            idx = np.linspace(0, len(a) - 1, max(1, int(len(a) * sr / r.sample_rate)))
            a = np.interp(idx, np.arange(len(a)), a).astype(np.float32)
        if len(a):
            parts.append(a)
            parts.append(np.zeros(int(0.06 * sr), dtype=np.float32))
    audio = np.concatenate(parts[:-1]) if parts else np.zeros(1, dtype=np.float32)
    return SpeechResult(audio=audio, sample_rate=sr, segments=results,
                        total_gen_s=time.perf_counter() - t_start, engine=engine_name)