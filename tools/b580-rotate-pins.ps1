# Roterer PIN-koder pa B580-tjeneren og skriver dem ut.
$ErrorActionPreference = 'Continue'
$env:PYTHONPATH = 'F:\nimay\app'
$env:PYTHONIOENCODING = 'utf-8'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'

$code = @'
import sys
sys.path.insert(0, r"F:\nimay\app")
import secrets
from nimay.auth import Auth, _hash_pin

auth = Auth()
print("kontoer:", ", ".join(auth.accounts) or "(ingen)")
if not auth.accounts:
    pin = auth.ensure_bootstrap()
    print("BOOTSTRAP eier:", pin)
else:
    for navn, konto in auth.accounts.items():
        ny = "%04d" % secrets.randbelow(10000)
        konto.pin_hash = _hash_pin(ny, konto.salt)
        print(f"{navn:12s} {konto.rolle:8s} {ny}")
    auth.sessions.clear()
    auth.save()
'@
$tmp = 'F:\nimay\app\rotate.py'
Set-Content -Path $tmp -Value $code -Encoding UTF8
& $py $tmp
Remove-Item $tmp -Force
