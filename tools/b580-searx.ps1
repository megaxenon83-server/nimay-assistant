# Sjekker at B580 nar SearXNG og internett
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$code = @'
import json, urllib.request, time
url = "http://192.168.50.222:8090/search?q=fotball+kamper+i+dag&format=json"
t0 = time.time()
try:
    d = json.loads(urllib.request.urlopen(url, timeout=15).read())
    print("searxng: %d treff paa %.1f s" % (len(d.get("results", [])), time.time()-t0))
    for r in d.get("results", [])[:3]:
        print("  -", r.get("title", "")[:60], "|", r.get("url", "")[:50])
except Exception as e:
    print("feil:", type(e).__name__, e)
'@
$tmp = 'F:\nimay\bench\searx.py'
Set-Content -Path $tmp -Value $code -Encoding UTF8
& $py $tmp 2>&1
