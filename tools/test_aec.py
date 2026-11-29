"""Test av kalibrert ekko-demping + barge-in uten fysisk hoyttaler.

Simulerer romekko, kalibrerer, og maler:
  * falske avbrudd nar bare assistenten snakker
  * deteksjonsforsinkelse nar brukeren avbryter
  * hvor mye ekkoet dempes nar vi ikke lytter
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nimay.aec import EchoSuppressor, simulate_echo  # noqa: E402

SR = 16000
BLOCK = 512


def load(path: Path) -> np.ndarray:
    import soundfile as sf
    import torch
    import torchaudio
    x, sr = sf.read(str(path), dtype="float32")
    if x.ndim > 1:
        x = x.mean(axis=1)
    if sr != SR:
        x = torchaudio.functional.resample(torch.from_numpy(x), sr, SR).numpy()
    return x.astype(np.float32)


def db(x):
    return 10 * np.log10(float(np.mean(np.asarray(x, dtype=np.float64) ** 2)) + 1e-12)


def main():
    far = load(ROOT / "samples" / "personas" / "kvinne_varm" / "samtale.wav")
    near = load(ROOT / "samples" / "personas" / "mann_dyp" / "samtale.wav")
    echo = simulate_echo(far, SR, delay_ms=40, gain=0.35)
    noise = np.random.default_rng(3).normal(0, 0.002, len(echo)).astype(np.float32)

    # --- kalibrering: bare assistenten snakker ---
    cal_mic = echo + noise
    sup = EchoSuppressor()
    gain = sup.calibrate(far, cal_mic)
    print("Kalibrert ekko-gain: %.3f" % gain)

    # --- scenario 1: bare assistent, ingen bruker ---
    false_detect, suppressed = 0, []
    blocks = 0
    for i in range(0, len(cal_mic) - BLOCK, BLOCK):
        clean, st = sup.process(cal_mic[i:i + BLOCK], far[i:i + BLOCK])
        blocks += 1
        if st["speaking"]:
            false_detect += 1
        suppressed.append(clean)
    sup_all = np.concatenate(suppressed)
    suppression_db = db(cal_mic) - db(sup_all)
    print("Scenario 1 (bare assistent): %d/%d falske avbrudd, demping %.1f dB" % (false_detect, blocks, suppression_db))

    # --- scenario 2: bruker avbryter etter 2 s ---
    start = int(2.0 * SR)
    mic2 = echo.copy()
    seg = near[: len(mic2) - start] * 0.8
    mic2[start:start + len(seg)] += seg
    mic2 += np.random.default_rng(5).normal(0, 0.002, len(mic2)).astype(np.float32)

    sup2 = EchoSuppressor()
    sup2.calibrate(far, cal_mic)
    detect_at = None
    for i in range(0, len(mic2) - BLOCK, BLOCK):
        clean, st = sup2.process(mic2[i:i + BLOCK], far[i:i + BLOCK])
        if st["speaking"] and i >= start and detect_at is None:
            detect_at = i
    lat = (detect_at - start) / SR * 1000 if detect_at is not None else None
    print("Scenario 2 (avbrytelse etter 2,0 s): %s" % ("detektert etter %.0f ms" % lat if lat is not None else "IKKE DETEKTERT"))

    # --- scenario 3: uten demping (rå energi-detektor) ---
    raw_thr = db(echo + noise) + 7
    false_raw = 0
    for i in range(0, len(cal_mic) - BLOCK, BLOCK):
        if db(cal_mic[i:i + BLOCK]) > raw_thr:
            false_raw += 1
    print("Scenario 3 (uten kalibrering): %d/%d falske avbrudd" % (false_raw, blocks))

    summary = {
        "ekko_gain": round(gain, 3),
        "falske_avbrudd_kalibrert": false_detect,
        "falske_avbrudd_ukalibrert": false_raw,
        "blokker": blocks,
        "demping_db": round(suppression_db, 1),
        "deteksjon_ms": round(lat, 0) if lat is not None else None,
    }
    out = ROOT / "demo" / "aec"
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
