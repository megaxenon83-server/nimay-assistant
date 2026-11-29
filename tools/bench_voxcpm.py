"""Nimay Fase 1 - benk for VoxCPM2 (norsk).

Maaler: kaldslastetid, genereringstid, lydlengde, RTF, tid-til-forste-lyd (streaming),
topp VRAM (prosess) og topp RAM. Lagrer WAV per setning + results.json.

Bruk:
  python tools/bench_voxcpm.py --out samples/voxcpm2 --device cuda
"""
import argparse
import gc
import json
import os
import statistics
import sys
import time
import wave
from pathlib import Path

import numpy as np
import psutil
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent


def peak_vram_gb(torch):
    try:
        if hasattr(torch, "xpu") and torch.xpu.is_available():
            return torch.xpu.max_memory_allocated() / 1e9
        if torch.cuda.is_available():
            return torch.cuda.max_memory_allocated() / 1e9
    except Exception:
        pass
    return None


def reset_peak(torch):
    try:
        if hasattr(torch, "xpu") and torch.xpu.is_available():
            torch.xpu.reset_peak_memory_stats()
        elif torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
    except Exception:
        pass


def vram_used_gb(torch):
    try:
        if hasattr(torch, "xpu") and torch.xpu.is_available():
            return torch.xpu.memory_allocated() / 1e9
        if torch.cuda.is_available():
            return torch.cuda.memory_allocated() / 1e9
    except Exception:
        pass
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="openbmb/VoxCPM2")
    ap.add_argument("--corpus", default=str(ROOT / "demo" / "corpus-no.json"))
    ap.add_argument("--out", default=str(ROOT / "samples" / "voxcpm2"))
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--cfg", type=float, default=2.0)
    ap.add_argument("--timesteps", type=int, default=10)
    ap.add_argument("--streaming-items", type=int, default=3)
    ap.add_argument("--max-len", type=int, default=2048)
    ap.add_argument("--retry", action="store_true", help="skru pa retry_badcase (ustabilt)")
    args = ap.parse_args()

    import torch
    from voxcpm import VoxCPM

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    corpus = json.loads(Path(args.corpus).read_text(encoding="utf-8"))
    items = corpus["setninger"]
    if args.limit:
        items = items[: args.limit]

    t0 = time.perf_counter()
    kw = {"load_denoiser": False}
    if args.device and args.device != "auto":
        kw["device"] = args.device
    model = VoxCPM.from_pretrained(args.model, **kw)
    load_s = time.perf_counter() - t0
    sr = int(model.tts_model.sample_rate)
    print("[bench] modell lastet pa %.2f s, sr=%d" % (load_s, sr), flush=True)

    results = {
        "modell": args.model,
        "device": args.device,
        "torch": torch.__version__,
        "gpu": (torch.cuda.get_device_name(0) if torch.cuda.is_available() else None),
        "sample_rate": sr,
        "cfg_value": args.cfg,
        "inference_timesteps": args.timesteps,
        "lastetid_s": round(load_s, 3),
        "vram_etter_last_gb": round(vram_used_gb(torch) or 0, 3),
        "setninger": [],
    }

    # oppvarming (teller ikke i statistikken)
    t = time.perf_counter()
    _ = model.generate(text="Hei, dette er en kort oppvarming.", cfg_value=args.cfg,
                       inference_timesteps=args.timesteps)
    warm_s = time.perf_counter() - t
    print("[bench] oppvarming %.2f s" % warm_s, flush=True)
    results["oppvarming_s"] = round(warm_s, 3)

    proc = psutil.Process()
    for i, item in enumerate(items):
        reset_peak(torch)
        text = item["tekst"]
        path = out / (item["id"] + ".wav")
        t = time.perf_counter()
        wav = model.generate(text=text, cfg_value=args.cfg, inference_timesteps=args.timesteps, max_len=args.max_len, retry_badcase=args.retry)
        gen_s = time.perf_counter() - t
        wav = np.asarray(wav, dtype=np.float32).squeeze()
        sf.write(path, wav, sr)
        audio_s = len(wav) / sr
        rms = float(np.sqrt(np.mean(wav ** 2)) + 1e-12)
        row = {
            "id": item["id"],
            "scenario": item["scenario"],
            "tekst": text,
            "fil": str(path.relative_to(ROOT)),
            "gen_s": round(gen_s, 3),
            "audio_s": round(audio_s, 3),
            "rtf": round(gen_s / audio_s, 3) if audio_s else None,
            "rms": round(rms, 4),
            "peak_gb": round(peak_vram_gb(torch) or 0, 3),
            "ram_mb": round(proc.memory_info().rss / 1e6, 1),
        }
        results["setninger"].append(row)
        print("[%02d] %-16s gen=%5.2fs lyd=%5.2fs rtf=%.2f vram=%.2fGB rms=%.3f"
              % (i + 1, item["id"], gen_s, audio_s, row["rtf"] or 0, row["peak_gb"], rms), flush=True)

    # streaming: tid til forste lydchunk
    stream_rows = []
    for item in items[: args.streaming_items]:
        reset_peak(torch)
        t = time.perf_counter()
        ttfa = None
        chunks = []
        for chunk in model.generate_streaming(text=item["tekst"], cfg_value=args.cfg,
                                              inference_timesteps=args.timesteps, max_len=args.max_len):
            if ttfa is None:
                ttfa = time.perf_counter() - t
            chunks.append(np.asarray(chunk, dtype=np.float32).squeeze())
        total = time.perf_counter() - t
        audio_s = sum(len(c) for c in chunks) / sr
        stream_rows.append({
            "id": item["id"],
            "ttfa_s": round(ttfa or 0, 3),
            "total_s": round(total, 3),
            "audio_s": round(audio_s, 3),
            "rtf": round(total / audio_s, 3) if audio_s else None,
            "peak_gb": round(peak_vram_gb(torch) or 0, 3),
        })
        print("[stream] %-16s ttfa=%.2fs total=%.2fs rtf=%.2f"
              % (item["id"], ttfa or 0, total, stream_rows[-1]["rtf"] or 0), flush=True)

    results["streaming"] = stream_rows
    gen_times = [r["gen_s"] for r in results["setninger"]]
    rtfs = [r["rtf"] for r in results["setninger"] if r["rtf"]]
    results["oppsummering"] = {
        "n": len(gen_times),
        "gen_median_s": round(statistics.median(gen_times), 3),
        "gen_p95_s": round(sorted(gen_times)[max(0, int(0.95 * len(gen_times)) - 1)], 3),
        "gen_max_s": round(max(gen_times), 3),
        "rtf_median": round(statistics.median(rtfs), 3) if rtfs else None,
        "peak_gb_max": max((r["peak_gb"] for r in results["setninger"]), default=0),
    }
    (out / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2),
                                      encoding="utf-8")
    print("[bench] skrev", out / "results.json", flush=True)
    print(json.dumps(results["oppsummering"], ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()



