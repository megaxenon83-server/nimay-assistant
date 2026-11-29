# Viser alle benkede modeller side om side
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$code = @'
import json
from pathlib import Path
d = Path(r"F:\nimay\bench")
filer = sorted(d.glob("results-*.json"))
if not filer:
    print("ingen resultatfiler")
for f in filer:
    m = json.loads(f.read_text(encoding="utf-8"))
    print("\n############ %s" % m["modell"])
    k = m.get("kald", {})
    v = m.get("varm", {})
    print("kaldstart %.1fs | vram %.1f GB | varm %.1f tok/s | ttft %.2fs | verktoy %s/%s (native %s)" % (
        k.get("kaldstart_s", 0), (k.get("vram_b") or 0) / 1e9,
        v.get("tok_s", 0), v.get("ttft_s", 0),
        m.get("verktoy_treff"), len(m.get("verktoy", [])), m.get("verktoy_native")))
    for q in m.get("norsk", []):
        print("\n  Q: %s" % q["sporsmal"])
        print("  A: %s" % (q["svar"] or "(tomt)").replace("\n", " "))
    for t in m.get("verktoy", []):
        if not t["riktig"]:
            print("\n  FEIL verktoy: %s -> %s (fikk %s)" % (t["sporsmal"][:45], t["forventet"], t["fikk"]))
'@
$tmp = 'F:\nimay\bench\show_all.py'
Set-Content -Path $tmp -Value $code -Encoding UTF8
& $py $tmp 2>&1
