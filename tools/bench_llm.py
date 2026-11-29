"""Sammenlign lokale LLM-er for Nimay: norsk kvalitet, TTFT, verktoybruk.

Bruk: python tools/bench_llm.py --models gpt-oss:20b qwen3:4b gemma3:4b
"""
import argparse
import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
HOST = "http://127.0.0.1:11434"  # kan overstyres med --host

SYSTEM = ("Du er Nimay, en norsk personlig assistent. Svar kort og naturlig paa norsk bokmaal. "
          "Du har verktoyet `lag_handleliste(varer: list[str])` som lager en handleliste.")

PROMPTS = [
    ("samtale", "Hei! Jeg er litt sliten i dag. Kan du foreslå noe enkelt til middag?"),
    ("verktoy", "Legg til melk, brød og kaffe på handlelisten min."),
    ("resonnement", "Jeg har en avtale klokka 14.00 i byen, og det tar 35 minutter å kjøre dit. "
                    "Når bør jeg dra hjemmefra for å være der fem minutter før?"),
    ("norsk", "Forklar med én setning hva som er forskjellen på 'å ligge' og 'å legge seg'."),
]


def call(model, messages, timeout=180, host=None):
    t0 = time.perf_counter()
    ttft = None
    parts = []
    with requests.post((host or HOST) + "/api/chat",
                       json={"model": model, "messages": messages, "stream": True,
                             "options": {"num_ctx": 4096, "temperature": 0.6}},
                       stream=True, timeout=timeout) as r:
        r.raise_for_status()
        for line in r.iter_lines(decode_unicode=True):
            if not line:
                continue
            c = json.loads(line)
            piece = c.get("message", {}).get("content", "")
            if piece and ttft is None:
                ttft = time.perf_counter() - t0
            parts.append(piece)
            if c.get("done"):
                stats = {"eval_count": c.get("eval_count"), "eval_duration": c.get("eval_duration")}
                break
        else:
            stats = {}
    return "".join(parts), ttft or 0.0, time.perf_counter() - t0, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["gpt-oss:20b", "qwen3:4b"])
    ap.add_argument("--out", default=str(ROOT / "demo" / "llm-bench"))
    ap.add_argument("--host", default="")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    all_rows = []
    for model in args.models:
        print("=== %s ===" % model, flush=True)
        # varm opp (laster modellen)
        try:
            call(model, [{"role": "user", "content": "Hei"}], host=args.host)
        except Exception as exc:  # noqa: BLE001
            print("  hoppet over: %s" % exc, flush=True)
            continue
        rows = []
        for name, prompt in PROMPTS:
            try:
                reply, ttft, total, stats = call(model, [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": prompt}], host=args.host)
                toks = stats.get("eval_count") or 0
                dur = (stats.get("eval_duration") or 1) / 1e9
                row = {"prompt": name, "ttft_s": round(ttft, 3), "total_s": round(total, 3),
                       "tokens": toks, "tok_per_s": round(toks / dur, 1) if dur else None,
                       "svar": reply.strip()}
                rows.append(row)
                print("  %-10s ttft=%5.2fs total=%5.2fs tok/s=%s" % (name, ttft, total, row["tok_per_s"]), flush=True)
                print("      %s" % reply.strip().replace("\n", " ")[:150], flush=True)
            except Exception as exc:  # noqa: BLE001
                print("  %-10s FEIL: %s" % (name, exc), flush=True)
        all_rows.append({"model": model, "rows": rows})

    (out / "results.json").write_text(json.dumps(all_rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print("skrev", out / "results.json", flush=True)


if __name__ == "__main__":
    main()
