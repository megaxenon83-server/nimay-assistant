"""Measure the PyTorch bf16 original (torch 2.15.0+xpu) on the Arc B580 the same
OS-level way as the GGUF run: load once, generate two sentences, print timings."""
import json
import os
import time

os.environ.setdefault("HF_HOME", r"F:\nimay\hf")
import numpy as np
import soundfile as sf
import torch
from voxcpm import VoxCPM

OUT = r"F:\nimay\voxcpm-gguf\out\pt-orig"
os.makedirs(OUT, exist_ok=True)

LINES = [
    ("no02_latter", "Haha, nei, det der hadde jeg virkelig ikke forventet! Du er helt umulig noen ganger."),
    ("no12_lang", "Her er planen for kvelden. Først tar vi oppvasken, så lager vi middag sammen. Etter det setter vi oss ned og ser gjennom kalenderen for neste uke."),
]

t0 = time.perf_counter()
model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)
load_s = time.perf_counter() - t0
sr = int(model.tts_model.sample_rate)
print(json.dumps({"ev": "init", "load_s": round(load_s, 2), "sample_rate": sr}), flush=True)

t = time.perf_counter()
wav = model.generate(text="Hei, dette er en kort oppvarming.", cfg_value=2.0, inference_timesteps=10)
print(json.dumps({"ev": "warmup", "ms": round((time.perf_counter() - t) * 1000, 1)}), flush=True)

for sid, text in LINES:
    t = time.perf_counter()
    wav = model.generate(text=text, cfg_value=2.0, inference_timesteps=10)
    dt = time.perf_counter() - t
    wav = np.asarray(wav, dtype=np.float32).squeeze()
    sf.write(os.path.join(OUT, sid + ".wav"), wav, sr)
    dur = len(wav) / sr
    print(json.dumps({"ev": "utt", "id": sid, "gen_ms": round(dt * 1000, 1), "audio_s": round(dur, 2),
                      "rtf": round(dt / dur, 3)}), flush=True)

print(json.dumps({"ev": "done", "peak_xpu_gb": round(torch.xpu.max_memory_allocated() / 1e9, 3)}), flush=True)
