"""Nimay Fase 1B - nye norske lydprover med ulike stemmer og personligheter.

VoxCPM2 kan designe en stemme fra en naturlig beskrivelse. Her lages fire
personligheter (to kvinner, to menn) med samme fire replikker, slik at de kan
sammenlignes direkte: vanlig samtale, humor, latter og empati.

Bruk: python tools/gen_personas.py --out samples/personas
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent

PERSONAS = [
    {
        "id": "kvinne_varm",
        "beskrivelse": "(A warm Norwegian woman in her thirties, friendly and calm, speaking natural Norwegian bokm\u00e5l)",
        "norsk": "varm kvinne, 30-\u00e5rene, rolig",
    },
    {
        "id": "kvinne_lekende",
        "beskrivelse": "(A young Norwegian woman, playful and quick, smiling voice, light and energetic, speaking natural Norwegian)",
        "norsk": "ung kvinne, lekende og rask",
    },
    {
        "id": "mann_dyp",
        "beskrivelse": "(A Norwegian man in his forties, deep warm voice, relaxed and confident, speaking natural Norwegian bokm\u00e5l)",
        "norsk": "mann, 40-\u00e5rene, dyp og rolig",
    },
    {
        "id": "mann_torr",
        "beskrivelse": "(A Norwegian man in his thirties, dry humour, understated and slightly ironic, speaking natural Norwegian)",
        "norsk": "mann, 30-\u00e5rene, t\u00f8rr humor",
    },
]

LINES = [
    ("samtale", "Hei! S\u00e5 hyggelig at du ringer. Jeg sitter her med en kopp kaffe og lurer p\u00e5 hva dagen bringer."),
    ("humor", "Du skal rydde hele garasjen i dag? Lykke til. Jeg gir deg tre kvarter f\u00f8r du st\u00e5r der med en skrutrekker og lurer p\u00e5 hvorfor du begynte."),
    ("latter", "Haha, nei, det der hadde jeg virkelig ikke forventet! Du er helt umulig noen ganger."),
    ("empati", "Du, jeg s\u00e5 at du ikke fikk sovet i natt. Det er helt greit \u00e5 ta det litt med ro i dag. Du trenger ikke gj\u00f8re alt samtidig."),
    ("teknisk", "Jeg kj\u00f8rte en benchmark med llama.cpp over Vulkan og fikk atten tokens per sekund. Men KV-cachen spiste opp skjermkortminnet."),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "samples" / "personas"))
    ap.add_argument("--timesteps", type=int, default=10)
    ap.add_argument("--only", default="", help="kommaseparerte persona-id-er")
    args = ap.parse_args()

    import torch
    from voxcpm import VoxCPM

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)
    sr = int(model.tts_model.sample_rate)
    print("[personas] modell lastet %.1f s" % (time.perf_counter() - t0), flush=True)

    only = set(x.strip() for x in args.only.split(",") if x.strip())
    results = []
    for p in PERSONAS:
        if only and p["id"] not in only:
            continue
        pdir = out / p["id"]
        pdir.mkdir(exist_ok=True)
        rows = []
        for tag, text in LINES:
            torch.cuda.reset_peak_memory_stats()
            t = time.perf_counter()
            wav = model.generate(text=p["beskrivelse"] + text, cfg_value=2.0,
                                 inference_timesteps=args.timesteps, max_len=512,
                                 retry_badcase=False)
            dt = time.perf_counter() - t
            wav = np.asarray(wav, dtype=np.float32).squeeze()
            path = pdir / (tag + ".wav")
            sf.write(path, wav, sr)
            dur = len(wav) / sr
            rows.append({"tag": tag, "fil": str(path.relative_to(ROOT)), "gen_s": round(dt, 2),
                         "audio_s": round(dur, 2), "rtf": round(dt / dur, 2) if dur else None})
            print("  %-14s %-9s gen=%5.2fs lyd=%5.2fs rtf=%.2f" % (p["id"], tag, dt, dur, dt / max(dur, 1e-6)), flush=True)
        results.append({"persona": p["id"], "norsk": p["norsk"], "beskrivelse": p["beskrivelse"], "linjer": rows})

    (out / "results.json").write_text(json.dumps({"timesteps": args.timesteps, "sample_rate": sr,
                                                  "personas": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[personas] skrev", out / "results.json", flush=True)


if __name__ == "__main__":
    main()
