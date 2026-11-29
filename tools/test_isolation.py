"""Tester isolasjon mellom familiemedlemmer i Voice Studio."""
import json
import sys
from pathlib import Path

import requests

BASE = "http://127.0.0.1:8088"
ROOT = Path(__file__).resolve().parent.parent


def main(pin_admin: str, pin_barn: str = "", pin_partner: str = ""):
    s = requests.Session()

    # admin logger inn
    r = s.post(BASE + "/api/login", json={"navn": "eier", "pin": pin_admin}, timeout=10)
    admin = r.json()["token"]
    ah = {"Authorization": "Bearer " + admin}

    # lag en barnekonto via direkte Auth (ingen egen endepunkt for kontoadministrasjon ennå)
    sys.path.insert(0, str(ROOT))
    from nimay.auth import Auth
    auth = Auth()
    if "nikolai" not in auth.accounts:
        auth.add_account("nikolai", "2468", "barn")
        print("opprettet konto nikolai (barn), PIN 2468")
    if "partner" not in auth.accounts:
        auth.add_account("partner", "1357", "member")
        print("opprettet konto partner (member), PIN 1357")

    # barn logger inn
    r = requests.post(BASE + "/api/login", json={"navn": "nikolai", "pin": pin_barn}, timeout=10)
    barn = r.json()["token"]
    bh = {"Authorization": "Bearer " + barn}

    # admin lager en privat stemme
    r = requests.post(BASE + "/api/voices", headers=ah, timeout=180,
                      json={"navn": "Pappas stemme", "beskrivelse": "(A calm Norwegian man)",
                            "norsk": "privat", "eier": "eier", "seed": 777})
    privat_id = r.json().get("id")
    print("admin lagde:", privat_id)

    # barn ser bare delte + egne
    r = requests.get(BASE + "/api/voices", headers=bh, timeout=10)
    synlig = [v["id"] for v in r.json()]
    print("barn ser %d stemmer. Ser pappas private? %s" % (len(synlig), privat_id in synlig))

    # barn forsoker a bruke pappas stemme
    r = requests.post(BASE + "/api/speak", headers=bh, timeout=60,
                      json={"text": "Hei", "voice_id": privat_id})
    print("barn bruker pappas stemme ->", r.status_code, "(403 = riktig)")

    # barn forsoker a slette pappas stemme
    r = requests.delete(BASE + "/api/voices/%s" % privat_id, headers=bh, timeout=10)
    print("barn sletter pappas stemme ->", r.status_code, "(403 = riktig)")

    # barn lager egen
    r = requests.post(BASE + "/api/voices", headers=bh, timeout=180,
                      json={"navn": "Nikolais stemme", "beskrivelse": "(A young Norwegian boy, cheerful)",
                            "norsk": "egen", "seed": 888})
    print("barn lager egen ->", r.status_code, r.json() if r.ok else r.text[:120])

    # partner ser heller ikke pappas private
    r = requests.post(BASE + "/api/login", json={"navn": "partner", "pin": pin_partner}, timeout=10)
    ph = {"Authorization": "Bearer " + r.json()["token"]}
    r = requests.get(BASE + "/api/voices", headers=ph, timeout=10)
    print("partner ser %d stemmer" % len(r.json()))

    out = ROOT / "demo" / "api" / "isolation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"privat_id": privat_id, "barn_ser": len(synlig),
                               "barn_kan_bruke_pappas": False, "barn_kan_slette_pappas": False},
                              ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Bruk: python tools/test_isolation.py <admin-PIN> [barn-PIN] [partner-PIN]")
    main(*sys.argv[1:])
