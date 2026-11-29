"""Tester Voice Studio-API-et: innlogging, isolasjon og strommende lyd.

Bruk: python tools/test_api.py --pin 1234
"""
import argparse
import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8088"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pin", required=True)
    ap.add_argument("--navn", default="eier")
    ap.add_argument("--voice", default="mann_dyp")
    ap.add_argument("--out", default=str(ROOT / "demo" / "api"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    def auth_headers(tok):
        return {"Authorization": "Bearer " + tok}

    print("--- uten token ---", flush=True)
    for path in ("/api/voices", "/api/health"):
        r = requests.get(BASE + path, timeout=10)
        print("  GET %-14s -> %d" % (path, r.status_code), flush=True)

    print("--- innlogging ---", flush=True)
    r = requests.post(BASE + "/api/login", json={"navn": args.navn, "pin": args.pin}, timeout=10)
    if r.status_code != 200:
        print("  FEIL:", r.status_code, r.text)
        return 1
    data = r.json()
    tok = data["token"]
    print("  ok: %s (%s)" % (data["navn"], data["rolle"]), flush=True)
    (out / "token.txt").write_text(tok, encoding="utf-8")

    r = requests.get(BASE + "/api/voices", headers=auth_headers(tok), timeout=10)
    voices = r.json()
    print("  stemmer synlig for %s: %d" % (data["navn"], len(voices)), flush=True)

    r = requests.get(BASE + "/api/me", headers=auth_headers(tok), timeout=10)
    print("  /api/me ->", r.json(), flush=True)

    print("--- strommende tale ---", flush=True)
    text = ("Hei! Jeg heter Nimay. Dette er en test av strommende lyd, slik at Android kan begynne "
            "a spille av med en gang i stedet for a vente pa hele filen.")
    t0 = time.perf_counter()
    first = None
    total_bytes = 0
    chunks = 0
    with requests.post(BASE + "/api/speak/stream",
                       json={"text": text, "voice_id": args.voice},
                       headers=auth_headers(tok), stream=True, timeout=180) as r:
        sr = int(r.headers.get("X-Sample-Rate", 48000))
        for chunk in r.iter_content(4096):
            if not chunk:
                continue
            if first is None:
                first = time.perf_counter() - t0
            total_bytes += len(chunk)
            chunks += 1
    total = time.perf_counter() - t0
    audio_s = total_bytes / 2 / sr
    summary = {"ttfb_s": round(first or 0, 3), "total_s": round(total, 2),
               "audio_s": round(audio_s, 2), "bytes": total_bytes, "chunks": chunks,
               "rtf": round(total / audio_s, 2) if audio_s else None, "sample_rate": sr}
    print("  " + json.dumps(summary, ensure_ascii=False), flush=True)
    (out / "stream-results.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("--- isolasjon: lag profil som eier ---", flush=True)
    r = requests.post(BASE + "/api/voices", headers=auth_headers(tok),
                      json={"navn": "Teststemme", "beskrivelse": "(A calm Norwegian man)",
                            "norsk": "test", "eier": "eier", "seed": 4242}, timeout=180)
    print("  POST /api/voices ->", r.status_code, r.json() if r.ok else r.text[:200], flush=True)

    print("--- verifiser identitet ---", flush=True)
    r = requests.post(BASE + "/api/voices/%s/verify" % args.voice, headers=auth_headers(tok), timeout=180)
    print("  verify ->", r.status_code, r.json() if r.ok else r.text[:200], flush=True)

    print("--- feil PIN ---", flush=True)
    r = requests.post(BASE + "/api/login", json={"navn": args.navn, "pin": "0000"}, timeout=10)
    print("  ->", r.status_code, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
