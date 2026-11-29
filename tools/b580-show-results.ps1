# Viser norsksvarene fra benken og dagens VRAM-bilde
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$code = @'
import json
from pathlib import Path
p = Path(r"F:\nimay\bench\results.json")
d = json.loads(p.read_text(encoding="utf-8"))
for m in d["modeller"]:
    print("### %s" % m["modell"])
    print("kaldstart %ss, vram %.1f GB, varm %.1f tok/s, ttft %ss, verktoy %s/%s (native %s)" % (
        m.get("kald", {}).get("kaldstart_s"),
        (m.get("kald", {}).get("vram_b") or 0) / 1e9,
        m.get("varm", {}).get("tok_s", 0),
        m.get("varm", {}).get("ttft_s", 0),
        m.get("verktoy_treff"),
        len(m.get("verktoy", [])),
        m.get("verktoy_native"),
    ))
    for q in m.get("norsk", []):
        print("\n- %s" % q["sporsmal"])
        print("  %s" % q["svar"].replace("\n", " "))
    for t in m.get("verktoy", []):
        if not t["riktig"]:
            print("\nFEIL: %s -> forventet %s, fikk %s" % (t["sporsmal"][:40], t["forventet"], t["fikk"]))
'@
$tmp = 'F:\nimay\bench\show.py'
Set-Content -Path $tmp -Value $code -Encoding UTF8
& $py $tmp 2>&1

Write-Output ""
Write-Output "=== GPU na ==="
$total = (Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage' -ErrorAction SilentlyContinue).CounterSamples |
    Measure-Object -Property CookedValue -Sum
if ($total) { "dedikert brukt: {0:N0} MB" -f ($total.Sum / 1MB) }
Write-Output "=== tjenesten ==="
try { (Invoke-RestMethod 'http://127.0.0.1:8088/api/health' -TimeoutSec 8) | ConvertTo-Json -Compress } catch { "nede" }
