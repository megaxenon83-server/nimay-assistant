"""Forhåndsparer Android-appen mot en tjener, slik at UI-tester kan kjores uten
a taste i paringsdialogen.

  python tools/android_seed.py --base http://192.168.50.3:8088 --pin 9912
"""
from __future__ import annotations

import argparse
import json
import subprocess
import urllib.request

ADB = r"C:\Android\platform-tools\adb.exe"
PKG = "no.nimay.app"


def adb(*args: str, binary: bool = False) -> bytes | str:
    out = subprocess.run([ADB, *args], capture_output=True, timeout=120)
    return out.stdout if binary else out.stdout.decode("utf-8", "replace")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://192.168.50.3:8088")
    ap.add_argument("--pin", default="9912")
    ap.add_argument("--navn", default="eier")
    args = ap.parse_args()

    body = json.dumps({"navn": args.navn, "pin": args.pin}).encode()
    req = urllib.request.Request(args.base.rstrip("/") + "/api/login", data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode())
    token = data["token"]
    print("token hentet for", data.get("navn"))

    xml = (
        '<?xml version="1.0" encoding="utf-8" standalone="yes" ?>\n'
        "<map>\n"
        '    <string name="token">%s</string>\n'
        '    <string name="base_url">%s</string>\n'
        '    <string name="navn">%s</string>\n'
        '    <string name="rolle">%s</string>\n'
        "</map>\n"
    ) % (token, args.base.rstrip("/"), data.get("navn", args.navn), data.get("rolle", "admin"))

    adb("shell", "am", "force-stop", PKG)
    local = r"C:\Prosjekter\nimay-assistant\.cache\voice_session.xml"
    with open(local, "w", encoding="utf-8") as fh:
        fh.write(xml)

    subprocess.run([ADB, "push", local, "/data/local/tmp/voice_session.xml"],
                   capture_output=True, timeout=60)
    out = adb("shell", "run-as", PKG, "mkdir", "-p", "shared_prefs")
    print("mkdir:", out.strip()[:80])
    out = adb("shell", "run-as", PKG, "cp", "/data/local/tmp/voice_session.xml",
              "shared_prefs/voice_session.xml")
    print("cp:", out.strip()[:120])
    out = adb("shell", "run-as", PKG, "ls", "-l", "shared_prefs")
    print("prefs:", out.strip()[:200])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
