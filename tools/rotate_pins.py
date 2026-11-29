"""Roterer PIN-kodene for alle kontoer i Voice Studio.

Brukes nar en PIN kan ha blitt eksponert (f.eks. i en testfil eller en skjermdump).
Skriver de nye PIN-ene til konsollet - de lagres bare som hash.

Bruk: python tools/rotate_pins.py [--only eier]
"""
import argparse
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nimay.auth import Auth, _hash_pin  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="kommaseparerte kontonavn")
    args = ap.parse_args()

    auth = Auth()
    if not auth.accounts:
        print("Ingen kontoer funnet. Start tjeneren en gang forst.")
        return 1

    only = {x.strip() for x in args.only.split(",") if x.strip()}
    changed = []
    for navn, konto in auth.accounts.items():
        if only and navn not in only:
            continue
        ny = "%04d" % secrets.randbelow(10000)
        konto.pin_hash = _hash_pin(ny, konto.salt)
        changed.append((navn, konto.rolle, ny))

    # alle eksisterende sesjoner blir ugyldige nar PIN-en endres
    auth.sessions.clear()
    auth.save()

    print("Nye PIN-koder (lagres bare som hash):")
    for navn, rolle, pin in changed:
        print("  %-10s %-7s %s" % (navn, rolle, pin))
    print("\nAlle innloggede enheter ma pare eller logge inn pa nytt.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
