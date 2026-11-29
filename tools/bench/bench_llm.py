#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Nimay fase 1C - realistisk LLM-benchmark mot llama-server (SYCL/Vulkan paa B580).

Kjorer seks oppgaver med systeminstruks + hukommelse + verktoydefinisjoner,
maaler TTFT, tokens/s, total tid, validerer verktoykall og JSON, og sampler
GPU-dedikert minne for serverprosessen.

Bruk:
  python bench_llm.py --url http://127.0.0.1:8080 --model-id qwen35-9b \
      --testpack testpack.json --out results.json --server-pid 1234
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

PS_PREFIX = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command"]


def gpu_mem_mb(pid):
    """Dedikert GPU-minne (MB) for en prosess, via Windows-ytelsestellere."""
    ps = (
        "$s=0; Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory "
        "-ErrorAction SilentlyContinue | Where-Object { $_.Name -like '*pid_%d_*' } | "
        "ForEach-Object { $s += $_.DedicatedUsage }; "
        "[math]::Round($s/1MB,1)" % pid
    )
    try:
        r = subprocess.run(PS_PREFIX + [ps], capture_output=True, text=True, timeout=60)
        txt = r.stdout.strip().replace(",", ".")
        return float(txt) if txt else None
    except Exception:
        return None


def total_gpu_mem_mb():
    ps = (
        "$s=0; Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory "
        "-ErrorAction SilentlyContinue | ForEach-Object { $s += $_.DedicatedUsage }; "
        "[math]::Round($s/1MB,1)"
    )
    try:
        r = subprocess.run(PS_PREFIX + [ps], capture_output=True, text=True, timeout=60)
        return float(r.stdout.strip().replace(",", "."))
    except Exception:
        return None


def build_system(testpack):
    tools_txt = json.dumps(testpack["verktoy"], ensure_ascii=False, indent=2)
    mem = "\n".join("- " + m for m in testpack["hukommelse"])
    return (
        testpack["system_prompt"]
        + "\n\n=== HUKOMMELSE OM BRUKEREN ===\n"
        + mem
        + "\n\n=== TILGJENGELIGE VERKTOEY (JSON-schema) ===\n"
        + tools_txt
        + "\n\n=== " + testpack["historikk"]
    )


def stream_chat(url, messages, max_tokens, tools=None, extra=None, timeout=900):
    payload = {
        "model": "local",
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.2,
        "top_p": 0.9,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    if tools:
        payload["tools"] = [{"type": "function", "function": t} for t in tools]
    if extra:
        payload.update(extra)
    req = urllib.request.Request(
        url.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "text/event-stream"},
    )

    t0 = time.perf_counter()
    ttft = None
    ttft_reasoning = None
    first_content = None
    content_parts = []
    reasoning_parts = []
    tool_calls = []
    usage = {}
    n_chunks = 0

    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line or not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                obj = json.loads(data)
            except json.JSONDecodeError:
                continue
            n_chunks += 1
            if obj.get("usage"):
                usage = obj["usage"]
            for ch in obj.get("choices") or []:
                d = ch.get("delta") or {}
                rc = d.get("reasoning_content") or d.get("reasoning")
                if rc:
                    if ttft_reasoning is None:
                        ttft_reasoning = time.perf_counter() - t0
                    reasoning_parts.append(rc)
                c = d.get("content")
                if c:
                    if ttft is None:
                        ttft = time.perf_counter() - t0
                    if first_content is None:
                        first_content = time.perf_counter() - t0
                    content_parts.append(c)
                tc = d.get("tool_calls")
                if tc:
                    if ttft is None:
                        ttft = time.perf_counter() - t0
                    for call in tc:
                        idx = call.get("index", 0)
                        while len(tool_calls) <= idx:
                            tool_calls.append({"name": "", "arguments": ""})
                        fn = call.get("function") or {}
                        if fn.get("name"):
                            tool_calls[idx]["name"] = fn["name"]
                        if fn.get("arguments"):
                            tool_calls[idx]["arguments"] += fn["arguments"]

    total = time.perf_counter() - t0
    text = "".join(content_parts)
    reasoning = "".join(reasoning_parts)
    ct = usage.get("completion_tokens")
    pt = usage.get("prompt_tokens")
    gen_window = (total - ttft) if ttft else total
    tps = (ct / gen_window) if (ct and gen_window > 0) else None
    return {
        "ttft_s": ttft,
        "ttft_reasoning_s": ttft_reasoning,
        "total_s": total,
        "prompt_tokens": pt,
        "completion_tokens": ct,
        "tokens_per_s": tps,
        "text": text,
        "reasoning": reasoning,
        "tool_calls": tool_calls,
        "chunks": n_chunks,
    }


def extract_json(text):
    """Finner forste JSON-objekt i teksten (haandterer ``` fences)."""
    s = text.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1] if "\n" in s else s
        if s.endswith("```"):
            s = s[:-3]
        s = s.strip()
        if s.startswith("json"):
            s = s[4:].strip()
    try:
        return json.loads(s), True
    except Exception:
        pass
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                try:
                    return json.loads(text[start:i + 1]), True
                except Exception:
                    start = None
    return None, False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8080")
    ap.add_argument("--model-id", required=True)
    ap.add_argument("--testpack", default="testpack.json")
    ap.add_argument("--out", required=True)
    ap.add_argument("--server-pid", type=int, default=0)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--cold", type=int, default=1)
    ap.add_argument("--only", default="")
    ap.add_argument("--native-tools", action="store_true")
    args = ap.parse_args()

    with open(args.testpack, "r", encoding="utf-8") as f:
        tp = json.load(f)

    system = build_system(tp)
    print("[testpack] system+minne+verktoy = %d tegn" % len(system))

    # Oppvarming: SYCL kompilerer/planlegger kjerner ved forste inferens. Uten
    # dette ville TTFT for oppgave 1 blitt dominert av engangskostnad.
    for w in range(args.warmup):
        try:
            wr = stream_chat(args.url, [
                {"role": "system", "content": system},
                {"role": "user", "content": "Si hei kort."},
            ], 24)
            print("[warmup %d] ttft=%.2fs total=%.2fs tok=%s"
                  % (w + 1, wr["ttft_s"] or -1, wr["total_s"] or -1, wr["completion_tokens"]))
        except Exception as e:
            print("[warmup %d] FEIL: %s" % (w + 1, e))
        time.sleep(0.5)

    results = []
    # Kald prefill: samme systemprompt + en unik hale, slik at llama-servers
    # prefiks-cache garantert bommer og hele prompten maa prefilles paa nytt.
    if not (args.only and "T0" not in args.only):
        for c in range(args.cold):
            nonce = "x%08x" % (int(time.time() * 1000) & 0xFFFFFFFF)
            try:
                cr = stream_chat(args.url, [
                    {"role": "system", "content": system + "\n\n[okt-id: " + nonce + "]"},
                    {"role": "user", "content": "Si hei kort."},
                ], 24)
                results.append({
                    "task": "T0_kald_prefill", "type": "prefill", "rep": c, "error": None,
                    "ttft_s": cr["ttft_s"], "ttft_reasoning_s": cr["ttft_reasoning_s"],
                    "total_s": cr["total_s"], "prompt_tokens": cr["prompt_tokens"],
                    "completion_tokens": cr["completion_tokens"],
                    "tokens_per_s": cr["tokens_per_s"], "vram_mb": None,
                    "checks": {"prefill_tokens_per_s": (
                        (cr["prompt_tokens"] / cr["ttft_s"]) if (cr["prompt_tokens"] and cr["ttft_s"]) else None)},
                    "has_reasoning": bool(cr["reasoning"]),
                    "text": cr["text"], "reasoning_text": "",
                })
                print("[T0_kald_prefill#%d] ttft=%.2fs ptok=%s -> %.0f tok/s prefill"
                      % (c, cr["ttft_s"] or -1, cr["prompt_tokens"],
                         (cr["prompt_tokens"] / cr["ttft_s"]) if cr["ttft_s"] else -1))
            except Exception as e:
                print("[T0_kald_prefill#%d] FEIL: %s" % (c, e))
            time.sleep(0.5)

    base_mem = gpu_mem_mb(args.server_pid) if args.server_pid else None
    base_total = total_gpu_mem_mb()
    print("[vram] server-pid=%s dedikert=%.1f MB, total GPU=%s MB"
          % (args.server_pid, base_mem or -1, base_total))

    only = [x for x in args.only.split(",") if x]
    for task in tp["oppgaver"]:
        if only and task["id"] not in only:
            continue
        for rep in range(args.repeat):
            messages = [
                {"role": "system", "content": system},
                {"role": "user", "content": task["prompt"]},
            ]
            extra = None
            mt = task.get("max_tokens", 200)
            tools_param = None
            if task["type"] == "verktoy_native":
                tools_param = tp["verktoy"]
            try:
                r = stream_chat(args.url, messages, mt, tools=tools_param, extra=extra)
                err = None
            except Exception as e:
                r = {"ttft_s": None, "total_s": None, "text": "", "reasoning": "",
                     "tool_calls": [], "prompt_tokens": None, "completion_tokens": None,
                     "tokens_per_s": None, "chunks": 0, "ttft_reasoning_s": None}
                err = "%s: %s" % (type(e).__name__, e)

            mem = gpu_mem_mb(args.server_pid) if args.server_pid else None
            text = r["text"]
            low = text.lower()
            checks = {}
            if task.get("forventet_alle"):
                checks["inneholder_alle"] = all(
                    k.lower() in low for k in task["forventet_alle"])
                checks["mangler"] = [k for k in task["forventet_alle"] if k.lower() not in low]
            if task.get("forventet_ikke"):
                checks["uten_uonskede"] = not any(k.lower() in low for k in task["forventet_ikke"])
                checks["uonskede_funnet"] = [k for k in task["forventet_ikke"] if k.lower() in low]

            obj, valid_json = extract_json(text)
            checks["gyldig_json"] = valid_json

            tool_ok = None
            tool_name = None
            tool_args = None
            if task["type"] in ("verktoy", "verktoy_native"):
                if r["tool_calls"]:
                    tool_name = r["tool_calls"][0]["name"]
                    try:
                        tool_args = json.loads(r["tool_calls"][0]["arguments"] or "{}")
                    except Exception:
                        tool_args = None
                    tool_ok = (tool_name == task["forventet_verktoy"]
                               and isinstance(tool_args, dict)
                               and "varer" in tool_args)
                    checks["kilde"] = "native_tool_calls"
                elif valid_json and isinstance(obj, dict):
                    tool_name = obj.get("tool") or obj.get("name")
                    tool_args = obj.get("args") or obj.get("arguments") or {}
                    tool_ok = (tool_name == task["forventet_verktoy"]
                               and isinstance(tool_args, dict)
                               and "varer" in tool_args)
                    checks["kilde"] = "json_i_tekst"
                else:
                    tool_ok = False
                    checks["kilde"] = "ingen"
                checks["verktoy_ok"] = tool_ok
                checks["verktoy_navn"] = tool_name
                checks["verktoy_args"] = tool_args

            results.append({
                "task": task["id"],
                "type": task["type"],
                "rep": rep,
                "error": err,
                "ttft_s": r["ttft_s"],
                "ttft_reasoning_s": r["ttft_reasoning_s"],
                "total_s": r["total_s"],
                "prompt_tokens": r["prompt_tokens"],
                "completion_tokens": r["completion_tokens"],
                "tokens_per_s": r["tokens_per_s"],
                "vram_mb": mem,
                "checks": checks,
                "has_reasoning": bool(r["reasoning"]),
                "text": text,
                "reasoning_text": r["reasoning"][:2000],
            })
            print("[%s#%d] ttft=%s total=%s tok=%s tps=%s checks=%s"
                  % (task["id"], rep,
                     ("%.2f" % r["ttft_s"]) if r["ttft_s"] else "None",
                     ("%.2f" % r["total_s"]) if r["total_s"] else "None",
                     r["completion_tokens"],
                     ("%.1f" % r["tokens_per_s"]) if r["tokens_per_s"] else "None",
                     {k: v for k, v in checks.items() if k in
                      ("inneholder_alle", "gyldig_json", "verktoy_ok", "uten_uonskede")}))
            if err:
                print("   FEIL: %s" % err)
            time.sleep(0.3)

    peak = max([x["vram_mb"] for x in results if x.get("vram_mb")] or [0])
    summary = {
        "model_id": args.model_id,
        "url": args.url,
        "server_pid": args.server_pid,
        "system_chars": len(system),
        "vram_base_mb": base_mem,
        "vram_peak_mb": peak,
        "gpu_total_base_mb": base_total,
        "tasks": results,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print("[lagret] %s" % args.out)


if __name__ == "__main__":
    main()
