"""Genererer demo-lyd for alle innebygde stemmer (og valgfritt egne profiler).

Hver stemme far tre demoenheter: samtale, humor og latter/empati. Lagres i
samples/voices/<id>/demo.wav (avspilles av Voice Studio) pluss enkeltfiler.

Bruk: python tools/build_voice_demos.py [--only id1,id2]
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

from nimay.tts import VoxCPMEngine, split_sentences, token_budget  # noqa: E402
from nimay.voices import DEMO_DIR, VoiceStore  # noqa: E402

DEMOS = [
    ("samtale", "Hei! S\u00e5 hyggelig at du ringer. Jeg sitter her med en kopp kaffe og lurer p\u00e5 hva dagen bringer."),
    ("humor", "Du skal rydde hele garasjen i dag? Lykke til. Jeg gir deg tre kvarter f\u00f8r du st\u00e5r der med en skrutrekker og lurer p\u00e5 hvorfor du begynte."),
    ("folelse", "Du, jeg s\u00e5 at du ikke fikk sovet i natt. Det er helt greit \u00e5 ta det litt med ro i dag. Du trenger ikke gj\u00f8re alt samtidig."),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    import torch
    store = VoiceStore()
    only = {x.strip() for x in args.only.split(",") if x.strip()}
    profiles = [p for p in store.list() if not only or p.id in only]

    t0 = time.perf_counter()
    engine = VoxCPMEngine()
    sr = engine.sample_rate
    print("[demos] modell lastet %.1f s" % (time.perf_counter() - t0), flush=True)

    results = []
    for p in profiles:
        pdir = DEMO_DIR / p.id
        pdir.mkdir(parents=True, exist_ok=True)
        parts, rows = [], []
        for tag, text in DEMOS:
            torch.manual_seed(p.seed)
            prompt = (p.beskrivelse + " " + text).strip()
            budgets = [token_budget(s) for s in split_sentences(prompt)]
            t = time.perf_counter()
            wav = engine._raw(prompt, max(budgets) if budgets else 256, p.seed)
            dt = time.perf_counter() - t
            wav = np.asarray(wav, dtype=np.float32).squeeze()
            sf.write(pdir / (tag + ".wav"), wav, sr)
            dur = len(wav) / sr
            rows.append({"tag": tag, "gen_s": round(dt, 2), "audio_s": round(dur, 2),
                         "rtf": round(dt / dur, 2) if dur else None})
            parts.append(wav)
            parts.append(np.zeros(int(0.25 * sr), dtype=np.float32))
            print("  %-14s %-8s gen=%5.2fs lyd=%5.2fs rtf=%.2f" % (p.id, tag, dt, dur, dt / max(dur, 1e-6)), flush=True)
        demo = np.concatenate(parts[:-1])
        sf.write(pdir / "demo.wav", demo, sr)
        results.append({"id": p.id, "navn": p.navn, "kjonn": p.kjonn, "alder": p.alder,
                        "personlighet": p.personlighet, "linjer": rows,
                        "demo_s": round(len(demo) / sr, 1)})

    (DEMO_DIR / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[demos] skrev", DEMO_DIR / "results.json", flush=True)


if __name__ == "__main__":
    main()
