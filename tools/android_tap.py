"""Finner en tekst pa Android-skjermen og trykker pa den. Brukes til a verifisere UI.

Bruk:
  python tools/android_tap.py --dump
  python tools/android_tap.py --tap "Skriv inn paringskode"
  python tools/android_tap.py --screenshot docs/android-screens/x.png
"""
import argparse
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ADB = r"C:\Android\platform-tools\adb.exe"
ROOT = Path(__file__).resolve().parent.parent


def adb(*args: str) -> str:
    return subprocess.run([ADB, *args], capture_output=True, text=True, timeout=60).stdout


def dump() -> ET.Element:
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    subprocess.run([ADB, "pull", "/sdcard/ui.xml", str(ROOT / ".cache" / "ui.xml")],
                   capture_output=True, text=True, timeout=60)
    return ET.parse(ROOT / ".cache" / "ui.xml").getroot()


def nodes(root: ET.Element):
    for n in root.iter("node"):
        yield n


def center(bounds: str):
    m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds or "")
    if not m:
        return None
    x1, y1, x2, y2 = (int(g) for g in m.groups())
    return (x1 + x2) // 2, (y1 + y2) // 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", action="store_true")
    ap.add_argument("--tap", default="")
    ap.add_argument("--screenshot", default="")
    ap.add_argument("--scroll", default="")
    args = ap.parse_args()

    root = dump()

    if args.dump:
        for n in nodes(root):
            t = n.get("text") or n.get("content-desc") or ""
            if t.strip():
                c = center(n.get("bounds", ""))
                print("%-45s %s" % (t.strip()[:45], c))

    if args.tap:
        target = args.tap.lower()
        for n in nodes(root):
            t = (n.get("text") or "") + " " + (n.get("content-desc") or "")
            if target in t.lower():
                c = center(n.get("bounds", ""))
                if c:
                    adb("shell", "input", "tap", str(c[0]), str(c[1]))
                    print("trykket '%s' ved %s" % (n.get("text") or n.get("content-desc"), c))
                    return 0
        print("fant ikke '%s'" % args.tap)
        return 1

    if args.scroll:
        x1, y1, x2, y2 = (int(v) for v in args.scroll.split(","))
        adb("shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), "300")
        print("rullet")
        return 0

    if args.screenshot:
        out = Path(args.screenshot)
        if not out.is_absolute():
            out = ROOT / out
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "wb") as f:
            subprocess.run([ADB, "exec-out", "screencap", "-p"], stdout=f, timeout=60)
        print("lagret", out)
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
