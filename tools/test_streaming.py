"""Maler strommende VoxCPM2: hvor raskt kommer forste bit, og hvor jevnt kommer resten?

Bruk: python tools/test_streaming.py --out demo/streaming
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nimay.streaming import stream_synthesize  # noqa: E402
from nimay.tts import VoxCPMEngine  # noqa: E402

TEXT = ("Hei! S\u00e5 hyggelig at du ringer. Jeg sitter her med en kopp kaffe og lurer p\u00e5 hva dagen bringer. "
        "Skal vi finne ut hva du har lyst til \u00e5 gj\u00f8re i dag?")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "demo" / "streaming"))
    ap.add_argument("--repeat", type=int, default=2)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    engine = VoxCPMEngine()
    load_s = time.perf_counter() - t0
    print("[stream] modell lastet %.1f s" % load_s, flush=True)

    rows = []
    for run in range(args.repeat):
        t_start = time.perf_counter()
        first = None
        chunks = []
        gaps = []
        last_t = None
        for ch in stream_synthesize(engine, TEXT):
            now = time.perf_counter()
            if ch.is_last_in_sentence:
                continue
            chunks.append(ch.audio)
            if last_t is not None:
                gaps.append(now - last_t)
            last_t = now
            if first is None:
                first = now - t_start
        audio = np.concatenate(chunks) if chunks else np.zeros(1, np.float32)
        total = time.perf_counter() - t_start
        dur = len(audio) / engine.sample_rate
        sf.write(out / ("stream_%d.wav" % run), audio, engine.sample_rate)
        row = {"run": run, "ttfb_s": round(first or 0, 3), "total_s": round(total, 3),
               "audio_s": round(dur, 2), "rtf": round(total / dur, 2) if dur else None,
               "chunks": len(chunks), "max_gap_ms": round(1000 * max(gaps), 1) if gaps else None,
               "median_gap_ms": round(1000 * float(np.median(gaps)), 1) if gaps else None}
        rows.append(row)
        print("[stream] ttfb=%.3fs total=%.2fs lyd=%.2fs rtf=%.2f biter=%d maks_hull=%sms"
              % (row["ttfb_s"], row["total_s"], row["audio_s"], row["rtf"] or 0, row["chunks"],
                 row["max_gap_ms"]), flush=True)

    summary = {"lastetid_s": round(load_s, 1), "kjoringer": rows,
               "ttfb_median_s": round(float(np.median([r["ttfb_s"] for r in rows])), 3)}
    (out / "results.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "kjoringer"}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
