"""Tester at budsjett + tidsavbrudd + gjenoppretting faktisk loser non-terminering.

Kjorer de fire setningene som tok 33-130 sekunder uten budsjett, og sammenligner.
Bruk: python tools/test_budget.py --engine voxcpm --out samples/budget
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nimay.tts import (ChatterboxEngine, PiperEngine, VoxCPMEngine,  # noqa: E402
                       estimate_audio_seconds, synthesize, token_budget)

PROBLEM = [
    ("p11_kort", "Vent litt, mente du at du skulle handle f\u00f8r du dro hjem, eller etterp\u00e5?"),
    ("p12_lang", "Her er planen for kvelden. F\u00f8rst tar vi oppvasken, s\u00e5 lager vi middag sammen. Etter det setter vi oss ned og ser gjennom kalenderen for neste uke. Du har tre avtaler p\u00e5 tirsdag, og jeg tror det er lurt \u00e5 flytte den ene til onsdag, s\u00e5 blir det litt luft mellom slagene. S\u00e5 kan vi heller ta en tidlig kveld, for du sa selv at du var sliten."),
    ("p10_blandet", "Jeg kj\u00f8rte en benchmark med llama.cpp over Vulkan, og fikk omtrent atten tokens per sekund. Men KV-cachen spiste opp skjermkortminnet, s\u00e5 jeg m\u00e5tte senke context length til fire tusen."),
    ("p13_uttale", "Kjell kj\u00f8pte skjorte og sju kilo sjokolade i Skien. Han sa: jeg skj\u00f8nner ikke hvorfor skjermen skurrer n\u00e5r jeg skrur den av og p\u00e5."),
    ("kontroll_kort", "Hei! S\u00e5 bra at du ringte. Hva har du lyst til \u00e5 gj\u00f8re i dag?"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="voxcpm", choices=["voxcpm", "chatterbox"])
    ap.add_argument("--out", default=str(ROOT / "samples" / "budget"))
    ap.add_argument("--timeout", type=float, default=25.0)
    ap.add_argument("--device", default=None)
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    engine = VoxCPMEngine(args.device) if args.engine == "voxcpm" else ChatterboxEngine()
    fallback = PiperEngine()
    load_s = time.perf_counter() - t0
    print("[budget] motor %s lastet pa %.1f s" % (engine.name, load_s), flush=True)

    rows = []
    for sid, text in PROBLEM:
        budgets = [token_budget(s) for s in __import__("nimay.tts", fromlist=["split_sentences"]).split_sentences(text)]
        t = time.perf_counter()
        res = synthesize(engine, text, segment_timeout=args.timeout, fallback=fallback)
        wall = time.perf_counter() - t
        path = out / (sid + ".wav")
        sf.write(path, res.audio, res.sample_rate)
        row = {
            "id": sid,
            "tegn": len(text),
            "budsjetter": budgets,
            "veggklokke_s": round(wall, 2),
            "sum_gen_s": round(res.total_gen_s, 2),
            "audio_s": round(res.audio_seconds, 2),
            "rtf": round(res.total_gen_s / res.audio_seconds, 2) if res.audio_seconds else None,
            "segmenter": len(res.segments),
            "fallback": any(s.engine != engine.name for s in res.segments),
            "retries": sum(s.tries - 1 for s in res.segments),
            "ikke_ok": sum(0 if s.quality_ok else 1 for s in res.segments),
            "notater": [n for s in res.segments for n in s.notes][:6],
        }
        rows.append(row)
        print("[%s] %3d tegn | %2d segmenter | vegg %6.2fs | lyd %5.2fs | rtf %s | retries %d | fallback %s | %s"
              % (sid, row["tegn"], row["segmenter"], wall, row["audio_s"], row["rtf"],
                 row["retries"], row["fallback"], ",".join(row["notater"])[:60]), flush=True)

    total_wall = sum(r["veggklokke_s"] for r in rows)
    total_audio = sum(r["audio_s"] for r in rows)
    summary = {
        "engine": engine.name,
        "lastetid_s": round(load_s, 2),
        "setninger": len(rows),
        "veggklokke_sum_s": round(total_wall, 2),
        "audio_sum_s": round(total_audio, 2),
        "rtf_samlet": round(total_wall / total_audio, 2) if total_audio else None,
        "verste_s": max(r["veggklokke_s"] for r in rows),
        "fallbacks": sum(1 for r in rows if r["fallback"]),
        "rader": rows,
    }
    (out / "results.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "rader"}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
