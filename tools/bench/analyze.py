# -*- coding: utf-8 -*-
"""Lager markdown-tabell av bench-resultatene."""
import glob
import io
import json
import os
import statistics

RD = r"C:\Prosjekter\nimay-assistant\.cache\bench-results"
ORDER = ["gemma3-4b", "qwen35-9b", "gemma4-12b", "gemma3-12b", "mistral-nemo-12b", "gpt-oss-20b"]

data = {}
for p in glob.glob(os.path.join(RD, "result_*.json")):
    d = json.load(io.open(p, encoding="utf-8-sig"))
    data[d["model_id"]] = d
for p in glob.glob(os.path.join(RD, "cold_*.json")):
    d = json.load(io.open(p, encoding="utf-8-sig"))
    data.setdefault(d["model_id"], {})["cold"] = d
for p in glob.glob(os.path.join(RD, "util_*.json")):
    d = json.load(io.open(p, encoding="utf-8-sig"))
    mid = os.path.basename(p)[5:-5]
    data.setdefault(mid, {})["util"] = d

hdr = ("| Modell | VRAM (MB) | GPU-util maks | TTFT varm, median (s) | TTFT kald (s) | Prefill kald (tok/s) "
       "| Dekode (tok/s) | T1 minne | T2 verktoy tekst | T2b verktoy native | T3 JSON | T4 regning | T5 norsk | T6 midt-i-kontekst |")
print(hdr)
print("|" + "---|" * 14)
for mid in ORDER:
    d = data.get(mid)
    if not d or "tasks" not in d:
        print("| %s | MANGLER |" % mid)
        continue
    tasks = {(t["task"], t["rep"]): t for t in d["tasks"]}
    warm = [t["ttft_s"] for t in d["tasks"] if t["task"] in
            ("T1_minne", "T2_verktoy", "T3_json", "T4_resonnement", "T5_norsk", "T6_lang_kontekst")
            and t["ttft_s"]]
    dec = [t["tokens_per_s"] for t in d["tasks"] if t["task"] in ("T1_minne","T2_verktoy","T3_json","T4_resonnement","T5_norsk","T6_lang_kontekst")
           and t["tokens_per_s"]]
    cold = d.get("cold") or {}
    util = d.get("util") or {}

    def ok(name, key="inneholder_alle"):
        t = tasks.get((name, 0))
        if not t:
            return "-"
        c = t.get("checks") or {}
        if "verktoy_ok" in c and name.startswith("T2"):
            return "ja" if c.get("verktoy_ok") else "nei"
        if key in c:
            return "ja" if c[key] else "nei"
        return "-"

    print("| %s | %s | %s%% | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
        mid,
        ("%.0f" % d["vram_peak_mb"]) if d.get("vram_peak_mb") else "-",
        util.get("max", "-"),
        ("%.2f" % statistics.median(warm)) if warm else "-",
        ("%.2f" % cold.get("ttft_cold_median_s")) if cold.get("ttft_cold_median_s") else "-",
        ("%.0f" % cold.get("prefill_tokens_per_s_median")) if cold.get("prefill_tokens_per_s_median") else "-",
        ("%.1f" % statistics.median(dec)) if dec else "-",
        ok("T1_minne"), ok("T2_verktoy"), ok("T2b_verktoy_native"),
        "ja" if (tasks.get(("T3_json", 0)) or {}).get("checks", {}).get("gyldig_json") else "nei",
        ok("T4_resonnement"), ok("T5_norsk"), ok("T6_lang_kontekst"),
    ))

print()
print("=== detaljer per oppgave ===")
for mid in ORDER:
    d = data.get(mid)
    if not d or "tasks" not in d:
        continue
    print("\n## " + mid)
    for t in d["tasks"]:
        if t["task"].startswith("T0"):
            continue
        print("  %-22s ttft=%-6s tot=%-6s ptok=%-5s ctok=%-4s tps=%-5s %s" % (
            t["task"],
            ("%.2f" % t["ttft_s"]) if t["ttft_s"] else "None",
            ("%.2f" % t["total_s"]) if t["total_s"] else "None",
            t["prompt_tokens"], t["completion_tokens"],
            ("%.1f" % t["tokens_per_s"]) if t["tokens_per_s"] else "None",
            {k: v for k, v in (t.get("checks") or {}).items()
             if k in ("inneholder_alle", "verktoy_ok", "gyldig_json", "uten_uonskede", "kilde")}))

