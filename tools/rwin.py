"""SSH-hjelper for Windows-verter (Nimay). Kjor PowerShell over SSH med -EncodedCommand.

Bruk:
  python tools/rwin.py b580 "hostname"
  python tools/rwin.py b580 --script C:\\sti\\script.ps1
  python tools/rwin.py b580 --put C:\\lokalt\\fil.ps1 F:\\nimay\\fil.ps1
  python tools/rwin.py b580 --detach F:\\nimay\\fil.ps1        (starter i bakgrunnen, logger til fil.log)
  python tools/rwin.py b580 --tail F:\\nimay\\fil.log 40
"""
import base64
import json
import os
import shlex
import sys
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parent
HOSTS_FILE = ROOT / "hosts.json"


def load_host(alias):
    if not HOSTS_FILE.exists():
        raise SystemExit("Mangler tools/hosts.json. Kopier tools/hosts.example.json og fyll inn dine maskiner.")
    hosts = json.loads(HOSTS_FILE.read_text(encoding="utf-8"))
    return hosts[alias]


def connect(h):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    kwargs = dict(hostname=h["host"], username=h["user"], timeout=25,
                  allow_agent=False, look_for_keys=False)
    if os.environ.get("NIMAY_PW"):
        kwargs["password"] = os.environ["NIMAY_PW"]
    else:
        kwargs["key_filename"] = h["key"]
    client.connect(**kwargs)
    return client


def run_ps(client, ps, timeout=900):
    enc = base64.b64encode(ps.encode("utf-16-le")).decode("ascii")
    cmd = "powershell -NoProfile -ExecutionPolicy Bypass -EncodedCommand " + enc
    stdin, out, err = client.exec_command(cmd, timeout=timeout)
    o = out.read().decode("utf-8", "replace")
    e = err.read().decode("utf-8", "replace")
    rc = out.channel.recv_exit_status()
    return o, e, rc


def main():
    alias = sys.argv[1]
    args = sys.argv[2:]
    h = load_host(alias)
    client = connect(h)
    try:
        if args and args[0] == "--run":
            # Kjor en skriptfil som allerede ligger pa fjernmaskinen. Unngar
            # Windows-grensen for hvor lang kommandolinjen kan vaere.
            remote = args[1]
            ps = "& '%s'" % remote.replace("'", "''")
            o, e, rc = run_ps(client, ps, timeout=1800)
            sys.stdout.write(o)
            if e.strip():
                sys.stderr.write(e)
            print("[exit %d]" % rc)
        elif args and args[0] == "--put":
            sftp = client.open_sftp()
            sftp.put(args[1], args[2])
            sftp.close()
            print("[put ok] %s -> %s" % (args[1], args[2]))
        elif args and args[0] == "--detach":
            remote = args[1]
            logbase = remote.rsplit(".", 1)[0]
            ps = (
                "$log='{log}.log'; $errlog='{log}.err.log'; "
                "Start-Process -FilePath 'powershell.exe' "
                "-ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','{script}' "
                "-RedirectStandardOutput $log -RedirectStandardError $errlog "
                "-WindowStyle Hidden | Out-Null; "
                "Write-Output ('[detached] ' + '{script}')"
            ).format(log=logbase, script=remote)
            o, e, rc = run_ps(client, ps, timeout=120)
            print(o)
            if e.strip():
                print("STDERR:", e)
            print("[exit %d]" % rc)
            # Starter en losrevet prosess via WMI: overlever at SSH-okten avsluttes.
            remote = args[1]
            logbase = remote.rsplit(".", 1)[0]
            inner = 'cmd /c powershell.exe -NoProfile -ExecutionPolicy Bypass -File "{s}" > "{l}.log" 2>&1'.format(
                s=remote, l=logbase)
            ps = (
                "$cmd = '{inner}'; "
                "$r = ([wmiclass]'Win32_Process').Create($cmd); "
                "Write-Output ('[wmi] returverdi=' + $r.ReturnValue + ' pid=' + $r.ProcessId)"
            ).format(inner=inner)
            o, e, rc = run_ps(client, ps, timeout=120)
            print(o)
            if e.strip():
                print("STDERR:", e)
            print("[exit %d]" % rc)
        elif args and args[0] == "--tail":
            remote = args[1]
            n = int(args[2]) if len(args) > 2 else 40
            ps = "if (Test-Path -LiteralPath '{p}') {{ Get-Content -LiteralPath '{p}' -Tail {n} }} else {{ '(finnes ikke)' }}".format(p=remote, n=n)
            o, e, rc = run_ps(client, ps, timeout=120)
            sys.stdout.write(o)
            if e.strip():
                sys.stderr.write(e)
        else:
            ps = Path(args[1]).read_text(encoding="utf-8") if args and args[0] == "--script" else " ".join(args)
            o, e, rc = run_ps(client, ps)
            sys.stdout.write(o)
            if e.strip():
                sys.stderr.write(e)
            print("[exit %d]" % rc)
    finally:
        client.close()


if __name__ == "__main__":
    main()

