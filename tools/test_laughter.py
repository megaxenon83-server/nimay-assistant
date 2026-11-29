"""Tester hvordan VoxCPM2 kan lage naturlig latter.

Vi prover fire mater a fa latter ut av samme stemme:
  1. Bare teksten «Haha» (ingen instruks)
  2. Stemmebeskrivelse med «laughing warmly»
  3. Instruks i parentes foran teksten
  4. Lengre latter med pust og avbrudd

Maaler akustiske trekk som kjennetegner latter (rytmiske energipuff, pitch-variasjon)
og lagrer lyden slik at den kan lyttes til. Vi kan ikke avgjore om det hores bra ut -
bare om det er latter-lignende struktur i signalet.
"""
import json
from pathlib import Path

import numpy as np
import requests
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8088"
OUT = ROOT / "samples" / "laughter"

VARIANTER = [
    ("01_plain", "(A warm Norwegian woman in her thirties, friendly and calm, speaking natural Norwegian bokm\u00e5l)",
     "Haha, nei, det der hadde jeg virkelig ikke forventet!"),
    ("02_beskrivelse", "(A warm Norwegian woman in her thirties, laughing warmly, genuinely amused, speaking natural Norwegian bokm\u00e5l)",
     "Nei, det der hadde jeg virkelig ikke forventet!"),
    ("03_instruks", "(A warm Norwegian woman in her thirties, friendly, speaking natural Norwegian bokm\u00e5l)",
     "(laughing softly) Haha, nei, det der hadde jeg virkelig ikke forventet!"),
    ("04_lang", "(A warm Norwegian woman in her thirties, laughing out loud, playful, speaking natural Norwegian bokm\u00e5l)",
     "Hahaha! Nei, nei, nei. Det der var helt utrolig. Jeg klarer ikke a slutte a le."),
]


def burst_metrics(x: np.ndarray, sr: int) -> dict:
    frame = int(0.02 * sr)
    n = len(x) // frame
    if n < 3:
        return {}
    rms = np.sqrt(np.mean(x[:n * frame].reshape(n, frame) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    # tell energipuff: lokal topp som ligger > 6 dB over nabovinduene
    peaks = 0
    for i in range(2, n - 2):
        if db[i] > db[i - 2] + 6 and db[i] > db[i + 2] + 6:
            peaks += 1
    # rytme: avstand mellom puffene
    return {"varighet_s": round(len(x) / sr, 2), "energipuff": peaks,
            "puff_per_s": round(peaks / (len(x) / sr), 2),
            "dynamikk_db": round(float(np.percentile(db, 95) - np.percentile(db, 10)), 1)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tok = (ROOT / "demo" / "api" / "token.txt").read_text(encoding="utf-8").strip()
    h = {"Authorization": "Bearer " + tok}
    rows = []
    for name, desc, text in VARIANTER:
        r = requests.post(BASE + "/api/preview", headers=h,
                          json={"text": text, "beskrivelse": desc, "seed": 1000}, timeout=180)
        if r.status_code != 200:
            print(name, "FEIL", r.status_code, r.text[:120])
            continue
        path = OUT / (name + ".wav")
        path.write_bytes(r.content)
        x, sr = sf.read(str(path), dtype="float32")
        m = burst_metrics(x, sr)
        meta = json.loads(r.headers.get("X-Nimay-Meta", "{}"))
        row = {"variant": name, "beskrivelse": desc, "tekst": text, **m,
               "gen_s": meta.get("gen_s"), "rtf": meta.get("rtf")}
        rows.append(row)
        print("%-14s varighet=%4.1fs puff=%2d (%4.1f/s) dynamikk=%4.1f dB rtf=%s"
              % (name, m.get("varighet_s", 0), m.get("energipuff", 0), m.get("puff_per_s", 0),
                 m.get("dynamikk_db", 0), meta.get("rtf")), flush=True)
    (OUT / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print("skrev", OUT / "results.json")


if __name__ == "__main__":
    main()
