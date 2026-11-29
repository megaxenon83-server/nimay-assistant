"""Aggregate the VoxCPM2 Q8 GGUF bench logs into results.json + printed tables.

Bruk:
  python .cache/voxcpm-gguf/analyze.py .cache/voxcpm-gguf/bench-q8-gpu2.out.log \
         .cache/voxcpm-gguf/bench-q8-gpu2.samples.csv samples/voxcpm2-q8
"""
import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def num(x):
    return float(str(x).replace(" ", "").replace("\u00a0", "").replace(",", "."))


def read_jsonl(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def samples(path):
    out = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            out.append({"t": r["t"], "vram_mb": num(r["vram_mb"]),
                        "gpu_pct": num(r["gpu_pct"]), "ram_mb": num(r["ram_mb"]),
                        "gpu_other_mb": num(r.get("gpu_other_mb") or 0)})
    return out


def main():
    log_path, csv_path, outdir = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    rows = read_jsonl(log_path)
    init = next(r for r in rows if r["ev"] == "init")
    warm = next((r for r in rows if r["ev"] == "warmup"), None)
    utt = {r["id"]: r for r in rows if r["ev"] == "utt"}
    stream = {r["id"]: r for r in rows if r["ev"] == "stream"}
    smp = samples(csv_path)

    bf16 = json.loads((ROOT / "samples" / "voxcpm2-b580" / "results.json").read_text(encoding="utf-8"))
    bf16_by_id = {r["id"]: r for r in bf16["setninger"]}

    table = []
    for sid, r in utt.items():
        b = bf16_by_id.get(sid, {})
        table.append({
            "id": sid,
            "q8_gen_s": round(r["gen_ms"] / 1000.0, 2),
            "q8_audio_s": round(r["audio_s"], 2),
            "q8_rtf": round(r["rtf"], 3),
            "q8_rms": round(r["rms"], 4),
            "bf16_gen_s": b.get("gen_s"),
            "bf16_audio_s": b.get("audio_s"),
            "bf16_rtf": b.get("rtf"),
            "bf16_rms": b.get("rms"),
            "ttfa_ms": round(stream.get(sid, {}).get("ttfa_ms", float("nan")), 1),
            "stream_total_s": round(stream.get(sid, {}).get("total_ms", float("nan")) / 1000.0, 2),
            "stream_rtf": round(stream.get(sid, {}).get("rtf", float("nan")), 3),
        })

    rtfs = [t["q8_rtf"] for t in table]
    ttfas = [t["ttfa_ms"] for t in table]
    audio = [t["q8_audio_s"] for t in table]
    summary = {
        "n": len(table),
        "load_ms": init["load_ms"],
        "warmup_ms": warm["ms"] if warm else None,
        "rtf_median": round(statistics.median(rtfs), 3),
        "rtf_max": round(max(rtfs), 3),
        "rtf_min": round(min(rtfs), 3),
        "rtf_mean": round(statistics.mean(rtfs), 3),
        "audio_total_s": round(sum(audio), 2),
        "gen_total_s": round(sum(t["q8_gen_s"] for t in table), 2),
        "ttfa_median_ms": round(statistics.median(ttfas), 1),
        "ttfa_max_ms": round(max(ttfas), 1),
        "ttfa_min_ms": round(min(ttfas), 1),
        "stream_rtf_median": round(statistics.median([t["stream_rtf"] for t in table]), 3),
        "vram_median_mb": round(statistics.median([s["vram_mb"] for s in smp]), 1),
        "vram_max_mb": round(max(s["vram_mb"] for s in smp), 1),
        "ram_median_mb": round(statistics.median([s["ram_mb"] for s in smp]), 1),
        "ram_max_mb": round(max(s["ram_mb"] for s in smp), 1),
        "gpu_pct_median": round(statistics.median([s["gpu_pct"] for s in smp]), 1),
        "gpu_pct_avg": round(statistics.mean([s["gpu_pct"] for s in smp]), 1),
        "gpu_samples_over_25pct": sum(1 for s in smp if s["gpu_pct"] > 25),
        "gpu_samples": len(smp),
        "gpu_other_median_mb": round(statistics.median([s["gpu_other_mb"] for s in smp]), 1),
        "gpu_other_max_mb": round(max(s["gpu_other_mb"] for s in smp), 1),
    }

    print("%-18s %8s %8s %7s %8s %8s %8s %8s" % ("id", "q8_gen_s", "q8_aud_s", "q8_rtf",
                                                 "bf16_gen", "bf16_rtf", "ttfa_ms", "str_rtf"))
    for t in table:
        print("%-18s %8.2f %8.2f %7.3f %8s %8s %8.0f %8.2f" % (
            t["id"], t["q8_gen_s"], t["q8_audio_s"], t["q8_rtf"],
            t["bf16_gen_s"], t["bf16_rtf"], t["ttfa_ms"], t["stream_rtf"]))
    print(json.dumps(summary, indent=2))

    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "results.json").write_text(json.dumps({
        "modell": "DennisHuang648/VoxCPM2-GGUF (BaseLM Q8_0 + Acoustic F16)",
        "runtime": "llama.cpp-omni voxcpm2-cli/voxcpm2-bench (Vulkan, Arc B580)",
        "method": {
            "gen": "non-streaming generate(), wall clock around the call, 1 warmup excluded",
            "ttfa": "streaming generate_streaming(), time to first audio chunk, model already loaded",
            "vram": "sum of DedicatedUsage from Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory for the bench pid, sampled every ~0.5 s",
            "ram": "Get-Process WorkingSet64 for the bench pid, sampled every ~0.5 s",
        },
        "summary": summary,
        "setninger": table,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[analyze] wrote", outdir / "results.json")


if __name__ == "__main__":
    main()
