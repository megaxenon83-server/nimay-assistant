"""Nimay Fase 1 - benk for Chatterbox Multilingual V3 (MIT, 500M).

Bruk: python tools/bench_chatterbox.py --out samples/chatterbox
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
    ap.add_argument("--corpus", default=str(ROOT / "demo" / "corpus-no.json"))
    ap.add_argument("--out", default=str(ROOT / "samples" / "chatterbox"))
    ap.add_argument("--exaggeration", type=float, default=0.7)
    ap.add_argument("--cfg-weight", type=float, default=0.3)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    items = json.loads(Path(args.corpus).read_text(encoding="utf-8"))["setninger"]
    if args.limit:
        items = items[: args.limit]

    t0 = time.perf_counter()
    model = ChatterboxMultilingualTTS.from_pretrained(device="cuda")
    load_s = time.perf_counter() - t0
    sr = model.sr
    print("[chatterbox] lastetid %.1f s, sr=%d" % (load_s, sr), flush=True)

    t = time.perf_counter()
    _ = model.generate("Hei, dette er en kort oppvarming.", language_id="no",
                       exaggeration=args.exaggeration, cfg_weight=args.cfg_weight)
    warm = time.perf_counter() - t
    print("[chatterbox] oppvarming %.2f s" % warm, flush=True)

    proc = psutil.Process()
    rows = []
    for i, item in enumerate(items):
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
        t = time.perf_counter()
        wav = model.generate(item["tekst"], language_id="no",
                             exaggeration=args.exaggeration, cfg_weight=args.cfg_weight)
        dt = time.perf_counter() - t
        wav = np.asarray(wav.detach().float().cpu().numpy() if hasattr(wav, "detach") else wav).squeeze()
        path = out / (item["id"] + ".wav")
        sf.write(path, wav, sr)
        audio_s = len(wav) / sr
        peak = torch.cuda.max_memory_allocated() / 1e9 if torch.cuda.is_available() else 0
        rows.append({"id": item["id"], "scenario": item["scenario"], "tekst": item["tekst"],
                     "fil": str(path.relative_to(ROOT)), "gen_s": round(dt, 3),
                     "audio_s": round(audio_s, 3), "rtf": round(dt / audio_s, 3) if audio_s else None,
                     "peak_gb": round(peak, 3), "ram_mb": round(proc.memory_info().rss / 1e6, 1)})
        print("[%02d] %-16s gen=%5.2fs lyd=%5.2fs rtf=%.2f vram=%.2fGB"
              % (i + 1, item["id"], dt, audio_s, rows[-1]["rtf"] or 0, peak), flush=True)

    gen = [r["gen_s"] for r in rows]
    rtfs = [r["rtf"] for r in rows if r["rtf"]]
    res = {"modell": "Chatterbox Multilingual V3 (MIT)", "device": "cuda",
           "torch": torch.__version__, "sample_rate": sr, "lastetid_s": round(load_s, 2),
           "oppvarming_s": round(warm, 2), "exaggeration": args.exaggeration,
           "setninger": rows,
           "oppsummering": {"n": len(rows), "gen_median_s": round(statistics.median(gen), 3),
                            "gen_p95_s": round(sorted(gen)[max(0, int(0.95 * len(gen)) - 1)], 3),
                            "gen_max_s": round(max(gen), 3),
                            "rtf_median": round(statistics.median(rtfs), 3) if rtfs else None,
                            "peak_gb_max": max((r["peak_gb"] for r in rows), default=0)}}
    (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res["oppsummering"], ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

