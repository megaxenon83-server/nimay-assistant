"""Ende-til-ende-test av QR-paring mot den kjorende tjeneren, pluss Tailscale-tilgang."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import requests

BASE = "http://127.0.0.1:8088"
ROOT = Path(__file__).resolve().parent.parent


def main(pin: str):
    out = ROOT / "demo" / "pairing"
    out.mkdir(parents=True, exist_ok=True)

    r = requests.post(BASE + "/api/login", json={"navn": "eier", "pin": pin}, timeout=10)
    r.raise_for_status()
    admin = {"Authorization": "Bearer " + r.json()["token"]}

    print("--- 1. start paring (admin) ---")
    r = requests.post(BASE + "/api/pair/start", headers=admin, timeout=10)
    print("  status:", r.status_code)
    data = r.json()
    kode = data["kode"]
    print("  kode:", kode, "| utloper:", data["utloper_s"], "s")
    print("  adresser:", json.dumps(data["adresser"], ensure_ascii=False))
    print("  uri:", data["uri"])

    print("--- 2. dekod QR-bildet ---")
    png = __import__("base64").b64decode(data["qr_png_base64"])
    (out / "pair-qr.png").write_bytes(png)
    img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
    decoded, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
    ok = bool(decoded) and json.loads(decoded)["code"] == kode
    print("  QR dekodet og kode stemmer:", ok)

    print("--- 3. telefon claimer koden ---")
    r = requests.post(BASE + "/api/pair/claim", json={"code": kode, "enhet": "Moto G86"}, timeout=10)
    print("  status:", r.status_code)
    tok = r.json().get("token")
    navn = r.json().get("navn")
    print("  konto:", navn, "| token mottatt:", bool(tok))
    (out / "device-token.txt").write_text(tok or "", encoding="utf-8")

    print("--- 4. gjenbruk av koden skal avvises ---")
    r2 = requests.post(BASE + "/api/pair/claim", json={"code": kode, "enhet": "annen"}, timeout=10)
    print("  status:", r2.status_code, "(400 = riktig)")

    print("--- 5. enheten bruker tokenet ---")
    h = {"Authorization": "Bearer " + tok}
    r = requests.get(BASE + "/api/voices", headers=h, timeout=10)
    print("  /api/voices ->", r.status_code, "| antall:", len(r.json()) if r.ok else r.text[:80])
    r = requests.get(BASE + "/api/me", headers=h, timeout=10)
    print("  /api/me ->", r.json())

    print("--- 6. tailscale-adresse ---")
    ts = data["adresser"].get("tailscale")
    result = {"kode": kode, "qr_dekodet": ok, "claim_ok": bool(tok),
              "gjenbruk_avvist": r2.status_code == 400, "enhet_navn": navn,
              "tailscale_ip": ts, "magicdns": data["adresser"].get("magicdns")}
    if ts:
        try:
            rr = requests.get("http://%s:8088/api/health" % ts, timeout=6)
            result["tailscale_health"] = rr.status_code
            print("  http://%s:8088/api/health -> %d %s" % (ts, rr.status_code, rr.json().get("status")))
        except Exception as exc:
            result["tailscale_health"] = "feil: %s" % exc
            print("  tailscale feilet:", exc)

    (out / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Bruk: python tools/test_pair_endpoint.py <admin-PIN>")
    main(sys.argv[1])
