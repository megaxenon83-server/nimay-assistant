"""Diagnose: er de langsomme TTS-kallene minnepress eller modellatferd?

Kjorer samme setning flere ganger i samme prosess og logger
torch-allocert/Reservert VRAM og nvidia-smi-forbruk for hvert kall.

Bruk:
  python tools/diag_mem.py                    (standard)
  $env:PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True'; python tools/diag_mem.py
"""
import subprocess
import time
from pathlib import Path

import numpy as np
import psutil

SHORT = "Vent litt, mente du at du skulle handle f\u00f8r du dro hjem, eller etterp\u00e5?"
NORMAL = "Hei! S\u00e5 bra at du ringte. Hva har du lyst til \u00e5 gj\u00f8re i dag?"
LONG = ("Her er planen for kvelden. F\u00f8rst tar vi oppvasken, s\u00e5 lager vi middag sammen. "
        "Etter det setter vi oss ned og ser gjennom kalenderen for neste uke.")


def smi() -> str:
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader"],
            timeout=10).decode().strip()
        return out
    except Exception:
        return "?"


def main():
    import torch
    from voxcpm import VoxCPM

    print("alloc conf:", __import__("os").environ.get("PYTORCH_CUDA_ALLOC_CONF", "(standard)"), flush=True)
    t0 = time.perf_counter()
    model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)
    print("lastetid %.1f s" % (time.perf_counter() - t0), flush=True)

    def run(text, budget):
        torch.cuda.reset_peak_memory_stats()
        t = time.perf_counter()
        wav = model.generate(text=text, cfg_value=2.0, inference_timesteps=10,
                             max_len=budget, retry_badcase=False)
        dt = time.perf_counter() - t
        wav = np.asarray(wav, dtype=np.float32).squeeze()
        dur = len(wav) / model.tts_model.sample_rate
        print("  %-9s budget=%3d  gen=%6.2fs  lyd=%5.2fs  rtf=%4.2f  alloc=%5.2fGB  res=%5.2fGB  peak=%5.2fGB  smi=%s"
              % ("kort" if len(text) < 80 else "lang", budget, dt, dur, dt / max(dur, 1e-6),
                 torch.cuda.memory_allocated() / 1e9, torch.cuda.memory_reserved() / 1e9,
                 torch.cuda.max_memory_allocated() / 1e9, smi()), flush=True)
        return dt

    print("--- kort setning, 5 kall paa rad ---", flush=True)
    for i in range(5):
        run(SHORT, 48)

    print("--- normal setning, 3 kall ---", flush=True)
    for i in range(3):
        run(NORMAL, 60)

    print("--- lang setning, 2 kall ---", flush=True)
    for i in range(2):
        run(LONG, 160)


if __name__ == "__main__":
    main()
