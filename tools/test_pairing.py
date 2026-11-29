"""Tester QR-paring: start, dekod QR med OpenCV, claim, og avvis gjenbruk."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nimay.pairing import Pairing, pairing_uri, qr_png  # noqa: E402


def main():
    p = Pairing()
    start = p.start(port=8088, version="0.4.0")
    print("kode:", start["kode"])
    print("adresser:", json.dumps(start["adresser"], ensure_ascii=False))
    print("uri:", pairing_uri(start["payload"]))

    png = qr_png(start["payload"])
    out = ROOT / "demo" / "pairing"
    out.mkdir(parents=True, exist_ok=True)
    (out / "qr.png").write_bytes(png)

    img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
    det = cv2.QRCodeDetector()
    data, pts, _ = det.detectAndDecode(img)
    ok = bool(data)
    print("QR dekodet:", ok, "| lengde:", len(data))
    if ok:
        decoded = json.loads(data)
        print("payload stemmer:", decoded["code"] == start["kode"],
              "| porter:", decoded["port"], "| verter:", list(decoded["hosts"].keys()))

    claim = p.claim(start["kode"], "Moto G86", "nikolai")
    print("claim forste gang:", claim is not None)
    claim2 = p.claim(start["kode"], "annen telefon", "eier")
    print("claim andre gang (skal vaere False):", claim2 is not None)
    claim3 = p.claim("FEILKODE12", "x", "eier")
    print("claim feil kode:", claim3 is not None)

    summary = {"dekodet": ok, "kode_lengde": len(start["kode"]),
               "forste_claim": claim is not None, "gjenbruk_avvist": claim2 is None,
               "feil_kode_avvist": claim3 is None,
               "adresser": start["adresser"]}
    (out / "results.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
