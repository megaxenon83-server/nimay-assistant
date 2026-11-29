"""Kjor kommandoer pa Nimay-vertar over SSH med prosjektnokkelen.

Bruk:
  python tools/rssh.py server "uname -a"
  python tools/rssh.py server --sudo "docker ps"      (bruker sudo -S med passord fra NIMAY_SUDO_PW)
  python tools/rssh.py b580   "hostname"

Vertene er definert i tools/hosts.json (opprettes lokalt, ikke i git).
Fallback: NIMAY_HOST / NIMAY_USER / NIMAY_KEY miljovariabler.
"""
import json
import os
import sys
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parent
HOSTS_FILE = ROOT / "hosts.json"
DEFAULT_KEY = Path(os.environ["USERPROFILE"]) / ".ssh" / "nimay_fase1"


def load_host(alias):
    if HOSTS_FILE.exists():
        hosts = json.loads(HOSTS_FILE.read_text(encoding="utf-8"))
        if alias in hosts:
            return hosts[alias]
    return {
        "host": os.environ.get("NIMAY_HOST", alias),
        "user": os.environ.get("NIMAY_USER", "megaxenon"),
        "key": os.environ.get("NIMAY_KEY", str(DEFAULT_KEY)),
    }


def main():
    alias = sys.argv[1]
    args = sys.argv[2:]
    use_sudo = False
    if args and args[0] == "--sudo":
        use_sudo = True
        args = args[1:]
    command = " ".join(args) if args else "true"
    h = load_host(alias)

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(h["host"], username=h["user"], key_filename=h["key"],
                   timeout=20, allow_agent=False, look_for_keys=False)
    if use_sudo:
        pw = os.environ.get("NIMAY_SUDO_PW", "")
        command = "sudo -S -p '' bash -lc %s" % json.dumps(command)
        stdin, out, err = client.exec_command(command, timeout=180, get_pty=False)
        stdin.write(pw + "\n")
        stdin.flush()
    else:
        stdin, out, err = client.exec_command(command, timeout=180)
    o = out.read().decode("utf-8", "replace")
    e = err.read().decode("utf-8", "replace")
    rc = out.channel.recv_exit_status()
    sys.stdout.write(o)
    if e.strip():
        sys.stderr.write(e)
    print("[exit %d]" % rc)
    client.close()


if __name__ == "__main__":
    main()
