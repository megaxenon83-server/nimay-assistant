"""Royk-test for VoxCPM2: laster modellen og genererer en norsk setning.

Bruk: python tools/smoke_voxcpm.py [--device cuda|xpu|cpu]
"""
import argparse
import time
import traceback
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="openbmb/VoxCPM2")
    ap.add_argument("--out", default=str(ROOT / "samples" / "voxcpm2" / "_smoke.wav"))
    ap.add_argument("--device", default=None)
    args = ap.parse_args()

    import torch
    print("torch", torch.__version__, flush=True)
    print("cuda", torch.cuda.is_available(), flush=True)
    try:
        import torch.xpu as xpu
        print("xpu", xpu.is_available(), xpu.device_count(), flush=True)
    except Exception as e:
        print("xpu: ikke tilgjengelig (%s)" % e, flush=True)

    from voxcpm import VoxCPM

    t0 = time.perf_counter()
    kwargs = {"load_denoiser": False}
    if args.device:
        kwargs["device"] = args.device
    model = VoxCPM.from_pretrained(args.model, **kwargs)
    print("lastetid %.1f s" % (time.perf_counter() - t0), flush=True)
    print("sample_rate", model.tts_model.sample_rate, flush=True)
    try:
        print("device", next(model.tts_model.parameters()).device, flush=True)
    except Exception:
        pass

    text = "Hei! Jeg heter Nimay, og jeg snakker norsk. Na skal vi se om dette fungerer."
    t0 = time.perf_counter()
    wav = model.generate(text=text, cfg_value=2.0, inference_timesteps=10)
    dt = time.perf_counter() - t0
    wav = np.asarray(wav, dtype=np.float32).squeeze()
    sr = int(model.tts_model.sample_rate)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, wav, sr)
    print("genererte %.2f s lyd pa %.2f s (rtf %.2f) -> %s" % (len(wav) / sr, dt, dt / (len(wav) / sr), out), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)

