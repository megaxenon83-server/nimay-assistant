"""Ende-til-ende-test av hjernen mot en kjorende Nimay-tjener.

  python tools/test_chat.py --base http://192.168.50.3:8088 --pin 9912
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

PASS = 0
FAIL = 0


def req(base: str, path: str, token: str | None = None, body: dict | None = None,
        method: str | None = None):
    url = base.rstrip("/") + path
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    r = urllib.request.Request(url, data=data, method=method or ("POST" if data else "GET"))
    if data:
        r.add_header("Content-Type", "application/json")
    if token:
        r.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(r, timeout=180) as resp:
        raw = resp.read()
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {"raw": raw.decode("utf-8", "replace")}


def check(navn: str, ok: bool, detalj: str = "") -> None:
    global PASS, FAIL
    if ok:
        PASS += 1
        print("  OK   %s %s" % (navn, detalj))
    else:
        FAIL += 1
        print("  FEIL %s %s" % (navn, detalj))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://192.168.50.3:8088")
    ap.add_argument("--pin", default="9912")
    ap.add_argument("--navn", default="eier")
    args = ap.parse_args()
    base = args.base

    print("=== 1. innlogging ===")
    try:
        tok = req(base, "/api/login", body={"navn": args.navn, "pin": args.pin})["token"]
        check("login", bool(tok))
    except Exception as exc:  # noqa: BLE001
        check("login", False, str(exc))
        return 1

    print("=== 2. hjernestatus ===")
    try:
        b = req(base, "/api/brain", tok)
        check("brain", b.get("tilgjengelig", False),
              "modell=%s modeller=%s" % (b.get("modell"), len(b.get("modeller") or [])))
    except Exception as exc:  # noqa: BLE001
        check("brain", False, str(exc))

    print("=== 3. samtale uten verktoy ===")
    try:
        s = req(base, "/api/chat", tok, {"tekst": "Si hei pa en kort og vennlig mate."})
        svar = (s.get("svar") or "").strip()
        check("chat-svar", bool(svar), "%d tegn, %.1f s: %s" %
              (len(svar), s.get("sekunder") or 0, svar[:120]))
        import re as _re
        monster = {"eg": r"\beg\b", "ikkje": r"\bikkje\b", "kva": r"\bkva\b", "korleis": r"\bkorleis\b"}
        nynorsk = [k for k, m in monster.items() if _re.search(m, svar.lower())]
        check("bokmal", not nynorsk, ("nynorsk: " + ", ".join(nynorsk)) if nynorsk else "")
    except Exception as exc:  # noqa: BLE001
        check("chat-svar", False, str(exc))

    print("=== 4. verktoy: legg pa handlelisten ===")
    try:
        req(base, "/api/family/handleliste", tok, method="DELETE")
    except Exception:
        pass
    try:
        s = req(base, "/api/chat", tok, {"tekst": "Legg melk og brod pa handlelisten."})
        check("verktoy-kall", "legg_til_handleliste" in (s.get("verktoy") or []),
              str(s.get("verktoy")))
        st = req(base, "/api/family/state", tok)
        check("handleliste", any("melk" in v.lower() for v in st.get("handleliste", [])),
              str(st.get("handleliste")))
    except Exception as exc:  # noqa: BLE001
        check("verktoy-kall", False, str(exc))

    print("=== 5. verktoy: husk ===")
    try:
        s = req(base, "/api/chat", tok, {"tekst": "Husk at Nikolai er allergisk mot notter."})
        check("husk-kall", "husk" in (s.get("verktoy") or []), str(s.get("verktoy")))
        st = req(base, "/api/family/state", tok)
        check("minne-lagret", any("notter" in m.lower() or "nøtter" in m.lower()
                                  for m in st.get("minner", [])), str(st.get("minner")))
    except Exception as exc:  # noqa: BLE001
        check("husk-kall", False, str(exc))

    print("=== 6. stromming ===")
    try:
        u = base.rstrip("/") + "/api/chat/stream"
        body = json.dumps({"tekst": "Tell til tre."}, ensure_ascii=False).encode("utf-8")
        r = urllib.request.Request(u, data=body, method="POST")
        r.add_header("Content-Type", "application/json")
        r.add_header("Authorization", "Bearer " + tok)
        with urllib.request.urlopen(r, timeout=120) as resp:
            tekst = resp.read().decode("utf-8")
        check("stream", len(tekst.strip()) > 0, "%d tegn" % len(tekst))
    except Exception as exc:  # noqa: BLE001
        check("stream", False, str(exc))

    print("\n%d bestatt, %d feilet" % (PASS, FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
