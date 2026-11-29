"""Nimay - levende samtale. Ekte mikrofon, eller injisert lyd for reproduserbare tester.

Eksempler:
  # ekte samtale med mikrofon (3 turer)
  python tools/live_conversation.py --mic --turns 3

  # reproduserbar test uten mikrofon: samme kodevei, men lyden kommer fra fil
  python tools/live_conversation.py --wav samples/voxcpm2/no01_hverdag.wav --turns 1

Krever at Ollama kjorer lokalt med modellen du velger.
"""
import argparse
import json
import sys
import threading
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SYSTEM = (
    "Du er Nimay, en varm og levende norsk assistent for en familie. "
    "Svar kort, naturlig og muntlig paa norsk bokmaal, med korte setninger. "
    "Du kan tulle litt og vaere uenig, men ikke konstant. Ingen markdown, ingen punktlister, "
    "ingen emoji - svaret skal kunne leses hoyt. Hvis du ikke vet noe, si det."
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mic", action="store_true", help="bruk ekte mikrofon")
    ap.add_argument("--wav", default="", help="bruk denne filen som brukerens tale (repeterbart)")
    ap.add_argument("--turns", type=int, default=2)
    ap.add_argument("--llm-model", default="gpt-oss:20b")
    ap.add_argument("--llm-host", default="http://127.0.0.1:11434")
    ap.add_argument("--tts", default="voxcpm", choices=["voxcpm", "chatterbox", "piper"])
    ap.add_argument("--half-duplex", action="store_true", default=True)
    ap.add_argument("--out", default=str(ROOT / "demo" / "live"))
    ap.add_argument("--prebuffer", type=int, default=1, help="antall TTS-segmenter som bufres for avspilling starter")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    from nimay.realtime import Asr, Llm, Player, TurnMetrics
    from nimay.tts import ChatterboxEngine, PiperEngine, VoxCPMEngine

    print("[live] laster TTS ...", flush=True)
    t0 = time.perf_counter()
    engine = {"voxcpm": VoxCPMEngine, "chatterbox": ChatterboxEngine, "piper": PiperEngine}[args.tts]()
    print("[live] TTS klar paa %.1f s (%s, %d Hz)" % (time.perf_counter() - t0, engine.name, engine.sample_rate), flush=True)

    print("[live] laster STT ...", flush=True)
    t0 = time.perf_counter()
    asr = Asr()
    print("[live] STT klar paa %.1f s" % (time.perf_counter() - t0), flush=True)

    llm = Llm(args.llm_model, host=args.llm_host, system=SYSTEM)
    t0 = time.perf_counter()
    try:
        llm.stream("Hei", lambda _t: None, threading.Event())
        print("[live] LLM varmet opp paa %.1f s" % (time.perf_counter() - t0), flush=True)
    except Exception as exc:  # noqa: BLE001
        print("[live] LLM-oppvarming feilet: %s" % exc, flush=True)

    metrics = []
    if args.wav:
        # Samme kodevei som live, men brukerteksten kommer fra en fil.
        import soundfile as sf
        audio, sr = sf.read(args.wav, dtype="float32")
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        print("[live] injisert tale: %s (%.2f s)" % (args.wav, len(audio) / sr), flush=True)
        metrics = run_injected(engine, asr, llm, audio, sr, out, prebuffer=args.prebuffer)
    else:
        from nimay.realtime import run_live
        metrics = run_live(engine, asr, llm, system=SYSTEM, turns=args.turns,
                           log_path=str(out / "turns.json"))

    (out / "summary.json").write_text(
        json.dumps([m.summary() for m in metrics], ensure_ascii=False, indent=2), encoding="utf-8")
    print("[live] skrev", out / "summary.json", flush=True)


def run_injected(engine, asr, llm, audio, sr, out: Path, prebuffer: int = 1):
    """Kjorer kjeden med en gitt lydbuffer som 'brukerens tur', med overlapp
    mellom LLM-generering, TTS og avspilling - som i en ekte samtale."""
    import queue as _queue
    from nimay.realtime import Player, TurnMetrics
    from nimay.tts import iter_synthesize

    m = TurnMetrics(turn=1)
    m.user_text = asr.transcribe(audio, sr)
    m.speech_end_ts = time.perf_counter()
    m.stt_done_ts = time.perf_counter()
    print("[live] STT: %s" % m.user_text, flush=True)

    player = Player(sample_rate=engine.sample_rate)
    seg_q: "_queue.Queue[str]" = _queue.Queue()
    stop = threading.Event()
    stats = {"first_ready": 0.0, "audio_s": 0.0, "segments": 0, "gen_s": 0.0, "engines": set()}
    pending_audio = []
    started = {"v": False}

    def tts_worker():
        while not stop.is_set():
            try:
                seg = seg_q.get(timeout=0.05)
            except _queue.Empty:
                continue
            if seg is None:
                if pending_audio:
                    for a in pending_audio:
                        player.push(a)
                    pending_audio.clear()
                return
            for r in iter_synthesize(engine, seg, segment_timeout=25.0):
                if len(r.audio):
                    if stats["first_ready"] == 0.0:
                        stats["first_ready"] = time.perf_counter()
                        m.first_audio_ready_ts = stats["first_ready"]
                        m.first_audio_played_ts = stats["first_ready"]
                        player.playing = True
                    stats["audio_s"] += len(r.audio) / r.sample_rate
                    stats["segments"] += 1
                    stats["gen_s"] += r.gen_s
                    stats["engines"].add(r.engine)
                    player.push(r.audio)

    tw = threading.Thread(target=tts_worker, daemon=True)
    tw.start()

    buf = {"text": "", "first": 0.0}
    boundary = set(".!?;:")

    def on_token(piece):
        if buf["first"] == 0.0:
            buf["first"] = time.perf_counter()
            m.llm_first_token_ts = buf["first"]
        buf["text"] += piece
        while True:
            text = buf["text"]
            idx = max((text.rfind(c) for c in boundary), default=-1)
            if idx < 12:
                break
            seg, buf["text"] = text[:idx + 1].strip(), text[idx + 1:]
            if seg:
                seg_q.put(seg)

    m.reply_text = llm.stream(m.user_text, on_token, threading.Event())
    if buf["text"].strip():
        seg_q.put(buf["text"].strip())
    seg_q.put(None)
    tw.join(timeout=240)
    player.wait_until_done(timeout=180)
    stop.set()
    player.playing = False
    m.playback_end_ts = time.perf_counter()
    m.underruns = player.underruns
    m.audio_seconds = round(stats["audio_s"], 2)
    m.extra = {"tts_segments": stats["segments"],
               "tts_gen_s": round(stats["gen_s"], 2),
               "tts_rtf": round(stats["gen_s"] / stats["audio_s"], 2) if stats["audio_s"] else None,
               "tts_engine": ",".join(sorted(stats["engines"]))}
    player.close()
    print("[live] LLM: %s" % m.reply_text, flush=True)
    print("[live] " + json.dumps(m.summary(), ensure_ascii=False), flush=True)
    return [m]

if __name__ == "__main__":
    main()
