"""Nimay Fase 1 - latens/ kvalitetsavveining for VoxCPM2.

Laster modellen en gang og genererer samme norske setning med ulike
(cfg_value, inference_timesteps). Rapporterer tid, RTF og lagrer wav per config
slik at kvaliteten kan lyttes til.

Bruk: python tools/tune_voxcpm.py [--device cuda|xpu]
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
TEXT = ("Hei! Jeg heter Nimay, og jeg snakker norsk. Nå skal vi se om dette "
        "fungerer bra nok til å bruke hver dag.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="openbmb/VoxCPM2")
    ap.add_argument("--out", default=str(ROOT / "samples" / "voxcpm2-tune"))
    ap.add_argument("--device", default=None)
    args = ap.parse_args()

    import torch
    from voxcpm import VoxCPM

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    kwargs = {"load_denoiser": False}
    if args.device:
        kwargs["device"] = args.device
    model = VoxCPM.from_pretrained(args.model, **kwargs)
    load_s = time.perf_counter() - t0
    sr = int(model.tts_model.sample_rate)
    print("lastetid %.1f s, sr=%d" % (load_s, sr), flush=True)

    rows = []
    for cfg in (2.0, 1.0):
        for steps in (10, 5, 3):
            t = time.perf_counter()
            wav = model.generate(text=TEXT, cfg_value=cfg, inference_timesteps=steps)
            dt = time.perf_counter() - t
            wav = np.asarray(wav, dtype=np.float32).squeeze()
            path = out / ("%s_cfg%.0f_steps%d.wav" % ("cuda" if torch.cuda.is_available() else "xpu", cfg, steps))
            sf.write(path, wav, sr)
            audio_s = len(wav) / sr
            row = {"cfg": cfg, "steps": steps, "gen_s": round(dt, 3),
                   "audio_s": round(audio_s, 3), "rtf": round(dt / audio_s, 3),
                   "fil": str(path.relative_to(ROOT))}
            rows.append(row)
            print("cfg=%.0f steps=%2d  gen=%6.2fs  lyd=%5.2fs  rtf=%.2f" % (cfg, steps, dt, audio_s, row["rtf"]), flush=True)

    (out / "tune.json").write_text(json.dumps({"lastetid_s": round(load_s, 2), "rader": rows},
                                              ensure_ascii=False, indent=2), encoding="utf-8")
    print("skrev", out / "tune.json", flush=True)


if __name__ == "__main__":
    main()
