"""Nettsok via lokal SearXNG.

Ingen API-nokkel, ingen sky: SearXNG kjorer pa hjemmeserveren og samler
resultater fra flere motorer. Vi gir modellen korte, ryddige utdrag med
kilde-URL, slik at svaret kan begrunnes.
"""
from __future__ import annotations

import html
import json
import os
import re
import urllib.parse
import urllib.request

STANDARD = os.environ.get("NIMAY_SEARX", "http://192.168.50.222:8090")

# Sider vi ikke vil ha som "svar" (annonser, sosiale medier)
BLOKKERT = ("facebook.", "instagram.", "tiktok.", "twitter.", "x.com", "pinterest.")


def _til_tekst(ra_html: str, maks: int = 3000) -> str:
    """Gjor om HTML til lesbar tekst uten tagger."""
    t = re.sub(r"(?is)<(script|style|nav|footer|header|aside)[^>]*>.*?</\1>", " ", ra_html)
    t = re.sub(r"(?is)<br\s*/?>", "\n", t)
    t = re.sub(r"(?is)</p>", "\n", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n", t)
    return t.strip()[:maks]


def les_side(url: str, maks: int = 2500) -> str:
    """Henter en nettside og returnerer tekstinnholdet."""
    try:
        req = urllib.request.Request(url)
        req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Nimay/0.7")
        req.add_header("Accept-Language", "nb-NO,nb;q=0.9,en;q=0.8")
        with urllib.request.urlopen(req, timeout=12) as r:
            raa = r.read(900_000).decode("utf-8", "replace")
        return _til_tekst(raa, maks)
    except Exception:  # noqa: BLE001
        return ""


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

    # Hent innholdet fra de overste sidene - utdrag alene er ofte for tynt
    # til at en liten modell kan svare pa dagsaktuelle spoersmal.
    for t in treff[:2]:
        side = les_side(t["url"], 2200)
        t["side"] = side

    linjer = []
    for i, t in enumerate(treff, 1):
        linjer.append("%d. %s (%s)" % (i, t["tittel"], t["url"]))
        if t["utdrag"]:
            linjer.append("   Utdrag: %s" % t["utdrag"])
        if t.get("side"):
            linjer.append("   Fra siden: %s" % t["side"][:900])

    return {
        "feil": "",
        "treff": treff,
        "tekst": "\n".join(linjer) if linjer else "Ingen treff.",
        "sporsmal": sporsmal,
    }
