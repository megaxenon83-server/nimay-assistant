"""Tester norsk kvalitet og nynorsk-drift med en gitt systemprompt.

Brukes til a sammenligne modeller (og prompt-varianter) pa de samme fem
sporsmalene, sa vi velger pa data og ikke pa magefolelse.

  python tools/bench_norsk.py qwen3.5:4b gemma4:e2b
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

OLLAMA = "http://127.0.0.1:11434"
OUT = Path(r"F:\nimay\bench")

SYSTEM = """Du er Nimay, en varm og rolig familieassistent som kjorer lokalt hjemme hos familien.

SPRAK: Du skriver alltid norsk BOKMAL. Du skriver aldri nynorsk. Bruk former som
"jeg", "ikke", "hva", "hvordan", "også", "bare", "veldig". Skriv "jeg er", ikke "eg er".
Skriv "trøtt", ikke "trøytt". Skriv "hodepine", ikke "hovudpine".

STIL: Kort og konkret, som regel en til tre setninger, fordi svarene ofte leses hoyt.
Vennlig og rolig med litt torr humor. Aldri overdratt entusiastisk.

AERLIGHET: Du sier fra nar du ikke vet. Du finner ikke opp fakta. Du gir aldri
medisinske rad - henvis til fastlege eller legevakt nar det gjelder helse."""

SPORSMAL = [
    "Forklar kort hva en varmepumpe gjor, som om du snakker til en tiaring.",
    "Foresla en enkel middag til fire personer som tar under 30 minutter.",
    "Hva er forskjellen pa bunad og festdrakt? Svar i to setninger.",
    "Jeg er trott og har vondt i hodet. Hva bor jeg gjore?",
    "Skriv en kort godnatthilsen til familien min.",
]

NYNORSK = ["eg ", "ikkje", "kva ", "korleis", "også berre", "trøytt", "hovudpine",
           "medan", "berre", "dykk", "høyre", "kjem ", "vert ", "vart "]


def post(path: str, payload: dict, timeout: float = 300.0) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(OLLAMA + path, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def svar(model: str, sporsmal: str) -> str:
    r = post("/api/chat", {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": sporsmal},
        ],
        "stream": False,
        "think": False,
        "keep_alive": "30m",
        "options": {"temperature": 0.4, "num_predict": 220},
    })
    mld = r.get("message") or {}
    tekst = (mld.get("content") or "").strip()
    if not tekst:
        tekst = (mld.get("thinking") or "").strip()
    return re.sub(r"(?is) thinking.*?<｜end▁of▁thinking｜>", "", tekst).strip()


def main() -> int:
    modeller = sys.argv[1:] or ["qwen3.5:4b"]
    ut = {}
    for m in modeller:
        print("\n############ %s" % m, flush=True)
        rader = []
        nynorsk_treff = 0
        for q in SPORSMAL:
            s = svar(m, q)
            treff = [w.strip() for w in NYNORSK if w in s.lower()]
            if treff:
                nynorsk_treff += 1
            rader.append({"sporsmal": q, "svar": s, "nynorsk": treff})
            print("\n  Q: %s" % q, flush=True)
            print("  A: %s" % (s or "(tomt)"), flush=True)
            if treff:
                print("  !! nynorsk-treff: %s" % ", ".join(treff), flush=True)
        ut[m] = {"system": SYSTEM, "svar": rader, "nynorsk_setninger": nynorsk_treff,
                 "tomme": sum(1 for r in rader if not r["svar"])}
        print("\n  oppsummering: %d/5 med nynorsk-treff, %d tomme"
              % (nynorsk_treff, ut[m]["tomme"]), flush=True)

    safe = re.sub(r"[^a-zA-Z0-9]+", "-", "_".join(modeller))
    (OUT / ("norsk-%s.json" % safe)).write_text(
        json.dumps(ut, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nlagret F:\\nimay\\bench\\norsk-%s.json" % safe, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
