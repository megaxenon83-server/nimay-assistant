"""Nimay Fase 1 - baseline: Piper norsk (no_NO-talesyntese-medium), CPU.

Dette er stemmen som allerede brukes i OMP Bridge i dag. Den er referansen
"nye modeller ma sla" - ikke en kandidat til Nimay.

Bruk: python tools/bench_piper.py --out samples/piper
"""
import argparse
import json
import statistics
import time
import wave
from pathlib import Path

import psutil
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
REPO = "rhasspy/piper-voices"
FOLDER = "no/no_NO/talesyntese/medium"
NAME = "no_NO-talesyntese-medium"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=str(ROOT / "demo" / "corpus-no.json"))
    ap.add_argument("--out", default=str(ROOT / "samples" / "piper"))
    args = ap.parse_args()

    from huggingface_hub import hf_hub_download
    from piper import PiperVoice

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    items = json.loads(Path(args.corpus).read_text(encoding="utf-8"))["setninger"]

    t0 = time.perf_counter()
    onnx = hf_hub_download(REPO, f"{FOLDER}/{NAME}.onnx")
    hf_hub_download(REPO, f"{FOLDER}/{NAME}.onnx.json")
    voice = PiperVoice.load(onnx)
    load_s = time.perf_counter() - t0
    sr = voice.config.sample_rate
    print("[piper] lastetid %.2f s, sr=%d" % (load_s, sr), flush=True)

    proc = psutil.Process()
    rows = []
    for i, item in enumerate(items):
        tmp = out / (item["id"] + ".tmp.wav")
        t = time.perf_counter()
        with wave.open(str(tmp), "wb") as wf:
            voice.synthesize_wav(item["tekst"], wf)
        dt = time.perf_counter() - t
        data, _ = sf.read(str(tmp))
        final = out / (item["id"] + ".wav")
        sf.write(final, data, sr)
        tmp.unlink(missing_ok=True)
        audio_s = len(data) / sr
        rows.append({
            "id": item["id"], "scenario": item["scenario"], "tekst": item["tekst"],
            "fil": str(final.relative_to(ROOT)), "gen_s": round(dt, 3),
            "audio_s": round(audio_s, 3), "rtf": round(dt / audio_s, 3) if audio_s else None,
            "peak_gb": 0.0, "ram_mb": round(proc.memory_info().rss / 1e6, 1),
        })
        print("[%02d] %-16s gen=%5.2fs lyd=%5.2fs rtf=%.2f"
              % (i + 1, item["id"], dt, audio_s, rows[-1]["rtf"] or 0), flush=True)

    gen = [r["gen_s"] for r in rows]
    rtfs = [r["rtf"] for r in rows if r["rtf"]]
    res = {
        "modell": "piper %s (MIT, CPU)" % NAME,
        "device": "cpu", "sample_rate": sr, "lastetid_s": round(load_s, 2),
        "setninger": rows,
        "oppsummering": {
            "n": len(rows), "gen_median_s": round(statistics.median(gen), 3),
            "gen_p95_s": round(sorted(gen)[max(0, int(0.95 * len(gen)) - 1)], 3),
            "gen_max_s": round(max(gen), 3),
            "rtf_median": round(statistics.median(rtfs), 3) if rtfs else None,
            "peak_gb_max": 0.0,
        },
    }
    (out / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res["oppsummering"], ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
