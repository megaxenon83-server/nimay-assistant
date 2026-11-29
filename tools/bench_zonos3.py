"""Nimay Fase 1 - benk for ZONOS3-Mini (Apache-2.0).

Maaler kaldslastetid, genereringstid, lydlengde, RTF og topp VRAM for de samme
norske setningene som VoxCPM2 ble malt pa.

Bruk: python tools/bench_zonos3.py --out samples/zonos3
"""
import argparse
import json
import statistics
import time
from pathlib import Path

import numpy as np
import psutil
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Zyphra/ZONOS3-Mini-transformers")
    ap.add_argument("--voice", default="voices/Savannah.safetensors")
    ap.add_argument("--corpus", default=str(ROOT / "demo" / "corpus-no.json"))
    ap.add_argument("--out", default=str(ROOT / "samples" / "zonos3"))
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    import torch
    # Workaround: transformers 5.24.1 krasjer i get_possibly_dynamic_module fordi
    # IMAGE_PROCESSOR_MAPPING mangler _extra_content. Legg den inn for hand.
    try:
        from transformers.models.auto import image_processing_auto as _ipa
        if not hasattr(_ipa.IMAGE_PROCESSOR_MAPPING, "_extra_content"):
            object.__setattr__(_ipa.IMAGE_PROCESSOR_MAPPING, "_extra_content", {})
    except Exception as _e:
        print("[zonos3] kunne ikke patche transformers:", _e)
    from huggingface_hub import hf_hub_download
    from safetensors.torch import load_file
    from transformers import AutoModelForTextToWaveform, AutoProcessor

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    items = json.loads(Path(args.corpus).read_text(encoding="utf-8"))["setninger"]
    if args.limit:
        items = items[: args.limit]

    t0 = time.perf_counter()
    processor = AutoProcessor.from_pretrained(args.model)
    model = AutoModelForTextToWaveform.from_pretrained(args.model, device_map="auto")
    voice = load_file(hf_hub_download(args.model, args.voice))
    load_s = time.perf_counter() - t0
    sr = getattr(processor, "sampling_rate", 44100)
    print("[zonos3] lastetid %.1f s, sr=%s, device=%s" % (load_s, sr, model.device), flush=True)

    def synth(text):
        conv = [{"role": "user", "content": text}]
        inputs = processor.apply_chat_template(
            conv, tokenize=True, return_dict=True,
            processor_kwargs={"speaker_reference_codes": [voice["codes"]]},
        ).to(model.device)
        audio = processor.decode(model.generate(**inputs))
        if hasattr(audio, "detach"):
            audio = audio.detach().float().cpu().numpy()
        return np.asarray(audio, dtype=np.float32).squeeze()

    # oppvarming
    t = time.perf_counter()
    _ = synth("Hei, dette er en kort oppvarming.")
    warm = time.perf_counter() - t
    print("[zonos3] oppvarming %.2f s" % warm, flush=True)

    proc = psutil.Process()
    rows = []
    for i, item in enumerate(items):
        try:
            torch.cuda.reset_peak_memory_stats()
        except Exception:
            pass
        t = time.perf_counter()
        wav = synth(item["tekst"])
        dt = time.perf_counter() - t
        audio_s = len(wav) / sr
        path = out / (item["id"] + ".wav")
        sf.write(path, wav, sr)
        peak = torch.cuda.max_memory_allocated() / 1e9 if torch.cuda.is_available() else 0
        rows.append({
            "id": item["id"], "scenario": item["scenario"], "tekst": item["tekst"],
            "fil": str(path.relative_to(ROOT)), "gen_s": round(dt, 3),
            "audio_s": round(audio_s, 3), "rtf": round(dt / audio_s, 3) if audio_s else None,
            "peak_gb": round(peak, 3), "ram_mb": round(proc.memory_info().rss / 1e6, 1),
        })
        print("[%02d] %-16s gen=%5.2fs lyd=%5.2fs rtf=%.2f vram=%.2fGB"
              % (i + 1, item["id"], dt, audio_s, rows[-1]["rtf"] or 0, peak), flush=True)

    gen = [r["gen_s"] for r in rows]
    rtfs = [r["rtf"] for r in rows if r["rtf"]]
    res = {
        "modell": args.model, "device": str(model.device),
        "torch": torch.__version__, "sample_rate": sr,
        "lastetid_s": round(load_s, 2), "oppvarming_s": round(warm, 2),
        "setninger": rows,
        "oppsummering": {
            "n": len(rows),
            "gen_median_s": round(statistics.median(gen), 3),
            "gen_p95_s": round(sorted(gen)[max(0, int(0.95 * len(gen)) - 1)], 3),
            "gen_max_s": round(max(gen), 3),
            "rtf_median": round(statistics.median(rtfs), 3) if rtfs else None,
            "peak_gb_max": max((r["peak_gb"] for r in rows), default=0),
        },
    }
    (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res["oppsummering"], ensure_ascii=False), flush=True)
    print("[zonos3] skrev", out / "results.json", flush=True)


if __name__ == "__main__":
    main()

