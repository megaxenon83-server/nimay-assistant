"""Engangsscript: installer Nimay sin offentlige SSH-nokkel pa en Windows-vert.

Bruk: $env:NIMAY_PW='<passord>'; python tools/bootstrap-ssh-win.py <host> <bruker>
"""
import base64
import os
import sys

import paramiko

host, user = sys.argv[1], sys.argv[2]
password = os.environ["NIMAY_PW"]
pub = open(os.path.expanduser("~/.ssh/nimay_fase1.pub"), encoding="utf-8").read().strip()

ps = r"""
$ErrorActionPreference = 'Stop'
$pub = '__PUB__'
$dir = Join-Path $env:USERPROFILE '.ssh'
if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
$ak = Join-Path $dir 'authorized_keys'
$existing = if (Test-Path $ak) { Get-Content $ak -Raw } else { '' }
if ($existing -notmatch [regex]::Escape($pub)) { Add-Content -Path $ak -Value $pub -Encoding ascii }
# Windows OpenSSH bruker en egen fil for administratorer
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if ($isAdmin) {
  $adm = Join-Path $env:ProgramData 'ssh\administrators_authorized_keys'
  $d2 = Split-Path $adm
  if (-not (Test-Path $d2)) { New-Item -ItemType Directory -Path $d2 | Out-Null }
  $ex2 = if (Test-Path $adm) { Get-Content $adm -Raw } else { '' }
  if ($ex2 -notmatch [regex]::Escape($pub)) { Add-Content -Path $adm -Value $pub -Encoding ascii }
  icacls $adm /inheritance:r /grant 'Administrators:F' /grant 'SYSTEM:F' | Out-Null
}
Write-Output ('INSTALLED admin=' + $isAdmin)
Write-Output (hostname)
Write-Output ([Environment]::OSVersion.VersionString)
""".replace("__PUB__", pub)

encoded = base64.b64encode(ps.encode("utf-16-le")).decode("ascii")
client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(host, username=user, password=password, timeout=25,
               allow_agent=False, look_for_keys=False)
cmd = "powershell -NoProfile -ExecutionPolicy Bypass -EncodedCommand " + encoded
_, out, err = client.exec_command(cmd, timeout=120)
print(out.read().decode("utf-8", "replace"))
e = err.read().decode("utf-8", "replace")
if e.strip():
    print("STDERR:", e)
client.close()
