# Leser norsk-testen og teller nynorsk med ordgrensere (unngar falske treff som "seg")
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$code = @'
import json, re
from pathlib import Path

ORD = [r"\beg\b", r"\bikkje\b", r"\bkva\b", r"\bkorleis\b", r"\btrøytt\b",
       r"\bhovudpine\b", r"\bmedan\b", r"\bberre\b", r"\bdykk\b", r"\bkjem\b",
       r"\bvert\b", r"\bho\b", r"\bvart\b", r"\bfestdraktar\b"]

for f in sorted(Path(r"F:\nimay\bench").glob("norsk-*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    print("\n===== %s =====" % f.name)
    for modell, innhold in d.items():
        print("\n### %s" % modell)
        for r in innhold["svar"]:
            treff = []
            for p in ORD:
                if re.search(p, r["svar"].lower()):
                    treff.append(p.replace(r"\b", ""))
            marker = ("  NYNORSK: " + ", ".join(treff)) if treff else ""
            print("\n  Q: %s" % r["sporsmal"])
            print("  A: %s%s" % ((r["svar"] or "(tomt)").replace("\n", " "), marker))
'@
$tmp = 'F:\nimay\bench\vis_norsk.py'
Set-Content -Path $tmp -Value $code -Encoding UTF8
& $py $tmp 2>&1
