"""Tester tale-til-tekst mot Nimay-tjeneren med en ekte WAV-fil."""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://192.168.50.3:8088")
    ap.add_argument("--pin", default="9912")
    ap.add_argument("--wav", default=r"C:\Prosjekter\nimay-assistant\samples\budget\p11_kort.wav")
    args = ap.parse_args()

    body = json.dumps({"navn": "eier", "pin": args.pin}).encode()
    r = urllib.request.Request(args.base + "/api/login", data=body, method="POST")
    r.add_header("Content-Type", "application/json")
    tok = json.loads(urllib.request.urlopen(r, timeout=30).read())["token"]
    hdr = {"Authorization": "Bearer " + tok}

    st = json.loads(urllib.request.urlopen(
        urllib.request.Request(args.base + "/api/stt", headers=hdr), timeout=30).read())
    print("stt-status:", st)

    wav = Path(args.wav).read_bytes()
    print("sender %s (%d byte)" % (Path(args.wav).name, len(wav)))
    t0 = time.time()
    req = urllib.request.Request(args.base + "/api/stt", data=wav, method="POST", headers=hdr)
    req.add_header("Content-Type", "audio/wav")
    out = json.loads(urllib.request.urlopen(req, timeout=300).read())
    print("tok %.1f s totalt" % (time.time() - t0))
    print("tekst:", out.get("tekst"))
    print("lyd:", out.get("lyd_s"), "s | maskin:", out.get("sekunder"), "s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
