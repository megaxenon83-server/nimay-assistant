# -*- coding: utf-8 -*-
"""Maaler kald prefill: bygger opp kjerner med oppvarming, og bryter saa
prefiks-cachen ved aa sette en unik noekkel FORST i systemprompten.
Da maa llama-server prefille hele prompten (~2700 tokens) paa nytt.

Bruk: python cold_prefill.py --url http://127.0.0.1:8091 --model-id x --out y.json
"""
import argparse
import io
import json
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bench_llm import build_system, gpu_mem_mb, stream_chat, total_gpu_mem_mb  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8091")
    ap.add_argument("--model-id", required=True)
    ap.add_argument("--testpack", default="testpack.json")
    ap.add_argument("--out", required=True)
    ap.add_argument("--server-pid", type=int, default=0)
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--warmup", type=int, default=2)
    args = ap.parse_args()

    with io.open(args.testpack, encoding="utf-8") as f:
        tp = json.load(f)
    system = build_system(tp)

    # 1) Varm opp: kompiler SYCL-kjerner for prefill og dekode.
    for w in range(args.warmup):
        r = stream_chat(args.url, [
            {"role": "system", "content": system},
            {"role": "user", "content": "Si hei kort."},
        ], 24)
        print("[warmup %d] ttft=%.2fs ptok=%s" % (w + 1, r["ttft_s"] or -1, r["prompt_tokens"]))
        time.sleep(0.4)

    mem = gpu_mem_mb(args.server_pid) if args.server_pid else None
    rows = []
    for i in range(args.n):
        nonce = "[okt-%d-%08x]\n\n" % (i, int(time.time() * 1000) & 0xFFFFFFFF)
        t0 = time.perf_counter()
        r = stream_chat(args.url, [
            {"role": "system", "content": nonce + system},
            {"role": "user", "content": "Si hei kort."},
        ], 24)
        prefill_tps = (r["prompt_tokens"] / r["ttft_s"]) if (r["prompt_tokens"] and r["ttft_s"]) else None
        rows.append({
            "i": i,
            "ttft_s": r["ttft_s"],
            "total_s": r["total_s"],
            "prompt_tokens": r["prompt_tokens"],
            "completion_tokens": r["completion_tokens"],
            "prefill_tokens_per_s": prefill_tps,
            "tokens_per_s": r["tokens_per_s"],
        })
        print("[kald %d] ttft=%.3fs ptok=%s -> prefill %.0f tok/s | dekode %.1f tok/s"
              % (i, r["ttft_s"] or -1, r["prompt_tokens"], prefill_tps or -1, r["tokens_per_s"] or -1))
        time.sleep(0.4)

    tt = [x["ttft_s"] for x in rows if x["ttft_s"]]
    pf = [x["prefill_tokens_per_s"] for x in rows if x["prefill_tokens_per_s"]]
    dec = [x["tokens_per_s"] for x in rows if x["tokens_per_s"]]
    summary = {
        "model_id": args.model_id,
        "vram_mb": mem,
        "gpu_total_mb": total_gpu_mem_mb(),
        "ttft_cold_median_s": round(statistics.median(tt), 3) if tt else None,
        "ttft_cold_min_s": round(min(tt), 3) if tt else None,
        "prefill_tokens_per_s_median": round(statistics.median(pf), 0) if pf else None,
        "decode_tokens_per_s_median": round(statistics.median(dec), 1) if dec else None,
        "runs": rows,
    }
    with io.open(args.out, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print("[lagret] %s  TTFT_kald_median=%.3fs  prefill=%.0f tok/s  dekode=%.1f tok/s"
          % (args.out, summary["ttft_cold_median_s"] or -1,
             summary["prefill_tokens_per_s_median"] or -1,
             summary["decode_tokens_per_s_median"] or -1))


if __name__ == "__main__":
    main()
