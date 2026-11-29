"""Compare Q8 GGUF WAVs with the bf16 (torch-xpu) WAVs on the same machine.

Prints duration / RMS / peak per sentence and the aggregate ratios.
"""
import json
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
Q8 = ROOT / "samples" / "voxcpm2-q8"
BF = ROOT / "samples" / "voxcpm2-b580"


def stats(p):
    x, sr = sf.read(str(p), dtype="float32")
    if x.ndim > 1:
        x = x.mean(axis=1)
    rms = float(np.sqrt(np.mean(x ** 2)) + 1e-12)
    peak = float(np.max(np.abs(x)))
    return len(x) / sr, rms, peak, sr


rows = []
for w in sorted(Q8.glob("*.wav")):
    b = BF / w.name
    if not b.exists():
        continue
    dq, rq, pq, sq = stats(w)
    db, rb, pb, sb = stats(b)
    rows.append({"id": w.stem, "q8_s": round(dq, 2), "bf16_s": round(db, 2),
                 "dur_ratio": round(dq / db, 3), "q8_rms": round(rq, 4), "bf16_rms": round(rb, 4),
                 "q8_peak": round(pq, 3), "bf16_peak": round(pb, 3), "sr": sq})

n = len(rows)
print("%-18s %7s %7s %6s %8s %8s" % ("id", "q8_s", "bf16_s", "ratio", "q8_rms", "bf16_rms"))
for r in rows:
    print("%-18s %7.2f %7.2f %6.3f %8.4f %8.4f" % (r["id"], r["q8_s"], r["bf16_s"], r["dur_ratio"],
                                                   r["q8_rms"], r["bf16_rms"]))
summary = {
    "n": n,
    "q8_total_s": round(sum(r["q8_s"] for r in rows), 2),
    "bf16_total_s": round(sum(r["bf16_s"] for r in rows), 2),
    "duration_ratio_mean": round(float(np.mean([r["dur_ratio"] for r in rows])), 3),
    "duration_ratio_min": round(min(r["dur_ratio"] for r in rows), 3),
    "duration_ratio_max": round(max(r["dur_ratio"] for r in rows), 3),
    "q8_rms_mean": round(float(np.mean([r["q8_rms"] for r in rows])), 4),
    "bf16_rms_mean": round(float(np.mean([r["bf16_rms"] for r in rows])), 4),
}
print(json.dumps(summary, indent=2))
(ROOT / "samples" / "voxcpm2-q8" / "audio-compare.json").write_text(
    json.dumps({"summary": summary, "setninger": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
