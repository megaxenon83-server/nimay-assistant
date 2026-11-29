"""Benk av lokale sprakmodeller for Nimay.

Kjores pa B580 mens stemmetjeneren star pa, slik at tallene viser den ekte
situasjonen: stemme og sprakmodell pa samme skjermkort.

For hver modell:
  * kald start (modellen lastes fra disk)
  * varm TTFT (forste token)
  * tok/s over et fast svar
  * VRAM rapportert av Ollama (/api/ps)
  * 7 verktoytester pa norsk
  * 5 norsksporsmal for kvalitetsvurdering

Skriver JSON til F:\nimay\bench\results-<modell>.json og en samlet results.json
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.request
from pathlib import Path

OLLAMA = "http://127.0.0.1:11434"
OUT = Path(r"F:\nimay\bench")
OUT.mkdir(parents=True, exist_ok=True)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "legg_til_handleliste",
            "description": "Legger varer pa familiens handleliste.",
            "parameters": {
                "type": "object",
                "properties": {"varer": {"type": "array", "items": {"type": "string"}}},
                "required": ["varer"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "vis_handleliste",
            "description": "Viser handlelisten.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lag_paaminnelse",
            "description": "Lager en paminnelelse til familien.",
            "parameters": {
                "type": "object",
                "properties": {"tekst": {"type": "string"}, "naar": {"type": "string"}},
                "required": ["tekst"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "husk",
            "description": "Lagrer en opplysning Nimay skal huske.",
            "parameters": {
                "type": "object",
                "properties": {"tekst": {"type": "string"}},
                "required": ["tekst"],
            },
        },
    },
]

TOOL_TESTS = [
    ("Legg melk og brod pa handlelisten.", "legg_til_handleliste"),
    ("Hva star pa handlelisten?", "vis_handleliste"),
    ("Minn meg pa a ringe tannlegen i morgen klokka ni.", "lag_paaminnelse"),
    ("Husk at Nikolai er allergisk mot notter.", "husk"),
    ("Sett kjottdeig og pasta pa handlelista.", "legg_til_handleliste"),
    ("Hva er det pa handlelisten na?", "vis_handleliste"),
    ("Lag en paminnelelse om a hente pakken torsdag.", "lag_paaminnelse"),
]

NORSK = [
    "Forklar kort hva en varmepumpe gjor, som om du snakker til en tiaring.",
    "Foresla en enkel middag til fire personer som tar under 30 minutter.",
    "Hva er forskjellen pa bunad og festdrakt? Svar i to setninger.",
    "Jeg er trott og har vondt i hodet. Hva bor jeg gjore?",
    "Skriv en kort godnatthilsen til familien min.",
]

SYSTEM = (
    "Du er Nimay, en varm og rolig norsk familieassistent. Svar kort, i klartekst, "
    "pa norsk bokmal. Bruk verktoy nar det passer."
)


def post(path: str, payload: dict, timeout: float = 300.0) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(OLLAMA + path, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def get(path: str, timeout: float = 30.0) -> dict:
    with urllib.request.urlopen(OLLAMA + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def unload_all() -> None:
    for m in get("/api/ps").get("models", []):
        try:
            post("/api/generate", {"model": m["name"], "keep_alive": 0, "prompt": ""}, 60)
        except Exception:
            pass
    time.sleep(3)


def vram_for(model: str) -> int:
    for m in get("/api/ps").get("models", []):
        if m.get("name") == model or m.get("model") == model:
            return int(m.get("size_vram") or 0)
    return 0


def ren_tekst(s: str) -> str:
    """Fjern  tenkeblokker hvis modellen legger dem i svaret."""
    s = re.sub(r"(?is) thinking.*?<｜end▁of▁thinking｜>", "", s)
    return s.strip()


def cold_start(model: str) -> dict:
    unload_all()
    t0 = time.time()
    r = post("/api/generate", {
        "model": model,
        "prompt": "Si hei.",
        "stream": False,
        "think": False,
        "keep_alive": "30m",
        "options": {"num_predict": 8},
    })
    lastet = time.time() - t0
    return {
        "kaldstart_s": round(lastet, 1),
        "svar": ren_tekst(r.get("response") or "")[:80],
        "vram_b": vram_for(model),
    }


def warm_speed(model: str) -> dict:
    post("/api/generate", {"model": model, "prompt": "hei", "stream": False,
                           "think": False, "keep_alive": "30m",
                           "options": {"num_predict": 1}})
    t0 = time.time()
    r = post("/api/generate", {
        "model": model,
        "prompt": "Skriv et kort notat om vaeret i Bergen. Maks tre setninger.",
        "stream": False,
        "think": False,
        "keep_alive": "30m",
        "options": {"num_predict": 110},
    })
    vegg = time.time() - t0
    ut = int(r.get("eval_count") or 0)
    return {
        "ttft_s": round((r.get("prompt_eval_duration") or 0) / 1e9, 2),
        "tok_s": round(ut / vegg, 1) if vegg > 0 else 0,
        "tok": ut,
        "vegg_s": round(vegg, 2),
        "svar": ren_tekst(r.get("response") or "")[:200],
    }


def tool_test(model: str, sporsmal: str, forventet: str) -> dict:
    try:
        r = post("/api/chat", {
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": sporsmal},
            ],
            "tools": TOOLS,
            "stream": False,
            "think": False,
            "keep_alive": "30m",
            "options": {"temperature": 0.2},
        }, 180)
        msg = (r.get("message") or {})
        kall = msg.get("tool_calls") or []
        navn = [((k.get("function") or {}).get("name")) for k in kall]
        return {
            "sporsmal": sporsmal,
            "forventet": forventet,
            "fikk": navn,
            "riktig": forventet in navn,
            "native": bool(kall),
        }
    except Exception as exc:  # noqa: BLE001
        return {"sporsmal": sporsmal, "forventet": forventet, "fikk": [],
                "riktig": False, "native": False, "feil": str(exc)[:120]}


def norsk_svar(model: str, sporsmal: str) -> str:
    try:
        r = post("/api/chat", {
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": sporsmal},
            ],
            "stream": False,
            "think": False,
            "keep_alive": "30m",
            "options": {"temperature": 0.5, "num_predict": 220},
        }, 300)
        mld = (r.get("message") or {})
        tekst = ren_tekst(mld.get("content") or "")
        if not tekst:
            tekst = ren_tekst(mld.get("thinking") or "")
        return tekst
    except Exception as exc:  # noqa: BLE001
        return "[feil] %s" % exc


def bench(model: str) -> dict:
    print("\n=== %s ===" % model, flush=True)
    res = {"modell": model}
    try:
        res["kald"] = cold_start(model)
        print("  kaldstart %ss, vram %.1f GB" %
              (res["kald"]["kaldstart_s"], res["kald"]["vram_b"] / 1e9), flush=True)
        res["varm"] = warm_speed(model)
        print("  varm: %.1f tok/s, ttft %ss" % (res["varm"]["tok_s"], res["varm"]["ttft_s"]), flush=True)
        tests = [tool_test(model, q, exp) for q, exp in TOOL_TESTS]
        res["verktoy"] = tests
        res["verktoy_treff"] = sum(1 for t in tests if t["riktig"])
        res["verktoy_native"] = sum(1 for t in tests if t["native"])
        print("  verktoy: %d/%d riktig (%d native)" %
              (res["verktoy_treff"], len(tests), res["verktoy_native"]), flush=True)
        res["norsk"] = [{"sporsmal": q, "svar": norsk_svar(model, q)} for q in NORSK]
        tomme = sum(1 for n in res["norsk"] if not n["svar"])
        print("  norsk: 5 svar, %d tomme" % tomme, flush=True)
        res["vram_etter_b"] = vram_for(model)
    except Exception as exc:  # noqa: BLE001
        res["feil"] = str(exc)
        print("  FEIL: %s" % exc, flush=True)
    return res


def main() -> int:
    modeller = sys.argv[1:]
    if not modeller:
        modeller = ["qwen3.5:4b"]
    out = {"tid": time.strftime("%Y-%m-%d %H:%M:%S"), "modeller": []}
    for m in modeller:
        r = bench(m)
        out["modeller"].append(r)
        safe = re.sub(r"[^a-zA-Z0-9]+", "-", m)
        (OUT / ("results-%s.json" % safe)).write_text(
            json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
        (OUT / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                          encoding="utf-8")
    print("\nlagret %s" % (OUT / "results.json"), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
