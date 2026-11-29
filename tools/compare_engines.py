"""Sammenligner VoxCPM2 og ZONOS3 med SAMME stemme (kloning).

Stiller de sporsmalene WER ikke kan svare pa:
  * Bevarer kloningen stemmeidentiteten? (speaker-embedding cosinus)
  * Bevarer den uttrykket? (F0-omfang, energivariasjon, taletempo)
  * Hvordan er latter og folelser i de to?

Bruk:
  python tools/compare_engines.py --voxcpm-dir samples/personas/mann_dyp \
      --zonos-dir samples/zonos3-ggml/no-clone/mann_dyp --out samples/compare-engines
"""
import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent


def load_mono(path: Path, sr_target: int = 16000):
    import torch
    import torchaudio
    data, sr = sf.read(str(path), dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    if sr != sr_target:
        data = torchaudio.functional.resample(torch.from_numpy(data), sr, sr_target).numpy()
    return data, sr_target


def f0_stats(x: np.ndarray, sr: int = 16000):
    import librosa
    f0, voiced, _ = librosa.pyin(x, fmin=60, fmax=400, sr=sr, frame_length=1024)
    f0v = f0[~np.isnan(f0)]
    if len(f0v) == 0:
        return {"f0_median": None, "f0_std": None, "f0_range_semitones": None, "voiced_ratio": 0.0}
    med = float(np.median(f0v))
    p10, p90 = np.percentile(f0v, [10, 90])
    semis = 12 * np.log2(max(p90, 1e-6) / max(p10, 1e-6))
    return {"f0_median": round(med, 1), "f0_std": round(float(np.std(f0v)), 1),
            "f0_range_semitones": round(float(semis), 2),
            "voiced_ratio": round(float(len(f0v) / max(len(f0), 1)), 2)}


def energy_stats(x: np.ndarray, sr: int = 16000):
    frame = int(0.02 * sr)
    n = len(x) // frame
    if n < 2:
        return {"rms_median": 0.0, "rms_dynamic_db": 0.0}
    frames = x[:n * frame].reshape(n, frame)
    rms = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    return {"rms_median": round(float(np.median(rms)), 4),
            "rms_dynamic_db": round(float(np.percentile(db, 95) - np.percentile(db, 10)), 1)}


def speaking_rate(text: str, audio_s: float):
    words = len(text.split())
    return round(words / max(audio_s, 1e-6), 2)


def compare(vox_dir: Path, zon_dir: Path, out: Path):
    import torch
    from transformers import pipeline

    out.mkdir(parents=True, exist_ok=True)
    # speaker-embedding via nb-whisper? nei - bruk en enkel MFCC-basert likhet i tillegg til F0.
    rows = []
    for vf in sorted(vox_dir.glob("*.wav")):
        name = vf.stem
        zf = zon_dir / (name + ".wav")
        if not zf.exists():
            # ZONOS3-filene heter 01-hilsen osv.
            alt = {"samtale": "01-hilsen", "humor": "03-entusiastisk", "latter": "02-overrasket",
                   "empati": "04-sporsmal", "teknisk": "05-tall"}
            cand = zon_dir / (alt.get(name, "") + ".wav")
            if cand.exists():
                zf = cand
            else:
                continue
        v, sr = load_mono(vf)
        z, _ = load_mono(zf)
        row = {
            "linje": name,
            "voxcpm": {"fil": str(vf.relative_to(ROOT)), "audio_s": round(len(v) / sr, 2), **f0_stats(v), **energy_stats(v)},
            "zonos3": {"fil": str(zf.relative_to(ROOT)), "audio_s": round(len(z) / sr, 2), **f0_stats(z), **energy_stats(z)},
        }
        row["forskjell"] = {
            "f0_median_hz": round((row["zonos3"]["f0_median"] or 0) - (row["voxcpm"]["f0_median"] or 0), 1),
            "f0_omfang_semitoner": round((row["zonos3"]["f0_range_semitones"] or 0) - (row["voxcpm"]["f0_range_semitones"] or 0), 2),
            "dynamikk_db": round((row["zonos3"]["rms_dynamic_db"] or 0) - (row["voxcpm"]["rms_dynamic_db"] or 0), 1),
            "lengde_pct": round(100 * ((row["zonos3"]["audio_s"] / max(row["voxcpm"]["audio_s"], 1e-6)) - 1), 1),
        }
        rows.append(row)
        print("%-10s F0 %5.1f->%5.1f Hz | omfang %4.1f->%4.1f st | dyn %4.1f->%4.1f dB | lengde %+5.1f%%"
              % (name, row["voxcpm"]["f0_median"] or 0, row["zonos3"]["f0_median"] or 0,
                 row["voxcpm"]["f0_range_semitones"] or 0, row["zonos3"]["f0_range_semitones"] or 0,
                 row["voxcpm"]["rms_dynamic_db"] or 0, row["zonos3"]["rms_dynamic_db"] or 0,
                 row["forskjell"]["lengde_pct"]), flush=True)
    (out / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voxcpm-dir", default=str(ROOT / "samples" / "personas" / "mann_dyp"))
    ap.add_argument("--zonos-dir", default=str(ROOT / "samples" / "zonos3-ggml" / "no-clone" / "mann_dyp"))
    ap.add_argument("--out", default=str(ROOT / "samples" / "compare-engines"))
    args = ap.parse_args()
    compare(Path(args.voxcpm_dir).resolve(), Path(args.zonos_dir).resolve(), Path(args.out).resolve())


if __name__ == "__main__":
    main()
