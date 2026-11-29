"""Nettsok via lokal SearXNG.

Ingen API-nokkel, ingen sky: SearXNG kjorer pa hjemmeserveren og samler
resultater fra flere motorer. Vi gir modellen korte, ryddige utdrag med
kilde-URL, slik at svaret kan begrunnes.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request

STANDARD = os.environ.get("NIMAY_SEARX", "http://192.168.50.222:8090")

# Sider vi ikke vil ha som "svar" (annonser, sosiale medier)
BLOKKERT = ("facebook.", "instagram.", "tiktok.", "twitter.", "x.com", "pinterest.")


def sok(sporsmal: str, antall: int = 5, base: str | None = None) -> dict:
    base = (base or STANDARD).rstrip("/")
    q = urllib.parse.quote((sporsmal or "").strip())
    url = "%s/search?q=%s&format=json&language=nb-NO&safesearch=1" % (base, q)
    req = urllib.request.Request(url)
    req.add_header("User-Agent", "Nimay/0.7 (lokal assistent)")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        return {"feil": "nettsok feilet: %s" % exc, "treff": [], "tekst": ""}

    treff = []
    for rad in data.get("results", []):
        u = (rad.get("url") or "").strip()
        if not u or any(b in u for b in BLOKKERT):
            continue
        treff.append({
            "tittel": (rad.get("title") or "").strip()[:120],
            "url": u[:200],
            "utdrag": (rad.get("content") or "").strip()[:300],
        })
        if len(treff) >= antall:
            break

    linjer = []
    for i, t in enumerate(treff, 1):
        linjer.append("%d. %s (%s): %s" % (i, t["tittel"], t["url"], t["utdrag"]))

    return {
        "feil": "",
        "treff": treff,
        "tekst": "\n".join(linjer) if linjer else "Ingen treff.",
        "sporsmal": sporsmal,
    }
