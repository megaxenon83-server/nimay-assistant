"""Hjernen til Nimay: snakker med en lokal, OpenAI-kompatibel språkmodell.

Ingen sky, ingen API-nokkel. Tjeneren peker pa en modell som kjorer pa samme
maskin (Ollama pa :11434 eller llama.cpp pa en valgfri port) og bruker
/chat/completions med verktoykall.

Modellen velges med miljovariablene NIMAY_LLM_URL og NIMAY_LLM_MODEL, sa vi kan
bytte modell uten a endre kode - og uten at appen merker det.
"""
from __future__ import annotations

import json
import os
import re
import time

from . import websearch
import urllib.error
import urllib.request
from typing import Any, Dict, Iterator, List, Optional

DEFAULT_URL = os.environ.get("NIMAY_LLM_URL", "http://127.0.0.1:11434/v1")
DEFAULT_MODEL = os.environ.get("NIMAY_LLM_MODEL", "qwen3.5:4b")

PERSONA = """Du er Nimay, en varm og rolig familieassistent som kjorer lokalt hjemme hos familien.

SPRAK: Du skriver alltid norsk BOKMAL. Du skriver aldri nynorsk. Bruk former som
"jeg", "ikke", "hva", "hvordan", "også", "bare", "veldig". Skriv "jeg er", ikke "eg er".
Skriv "trøtt", ikke "trøytt". Skriv "hodepine", ikke "hovudpine".

STIL: Kort og konkret, som regel en til tre setninger, fordi svarene ofte leses hoyt.
Vennlig og rolig med litt torr humor. Aldri overdratt entusiastisk.

AERLIGHET: Du sier fra nar du ikke vet. Du finner ikke opp fakta - er du usikker pa
et arstall, et navn eller en definisjon, sier du det heller enn a gjette. Du gir
aldri medisinske rad; henvis til fastlege eller legevakt nar det gjelder helse.

Dette kan du gjore for familien:
- legge varer pa handlelisten
- lage paminnelser
- huske ting de ber deg huske
- svare pa sporsmal og forklare ting enkelt

Bruk verktoyene nar det er naturlig, ikke nar det bare er hyggelig. Svar alltid
i klartekst etterpa, sa brukeren forstar hva som skjedde.

NETTSOK: Du vet ikke hva som skjer i dag. For sporsmal om sport, vaer, nyheter,
priser, apningstider eller andre dagsaktuelle ting, bruk ALLTID verktoyet
sok_pa_nett. Si forst en kort setning som "La meg soke pa nettet", og oppsummer
deretter funnet med kilde."""


class BrainError(RuntimeError):
    pass


# Ord som tyder pa at brukeren ber om en handling, ikke stiller et sporsmal.
HANDLINGSMONSTER = [
    r"\blegg\b",
    r"\bsett\b",
    r"\bminn meg\b",
    r"\bhusk\b",
    r"\bfjern\b",
    r"\bslett\b",
    r"\btom (handlelisten|lista)\b",
    r"\bhandleliste\b",
]


def ser_ut_som_handling(tekst: str) -> bool:
    import re as _re
    t = (tekst or "").lower()
    return any(_re.search(m, t) for m in HANDLINGSMONSTER)


def _post(url: str, payload: dict, timeout: float, stream: bool = False):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "text/event-stream" if stream else "application/json")
    return urllib.request.urlopen(req, timeout=timeout)


# Den vanligste kommandoen i en familie: legg noe pa handlelisten.
# Vi lar ikke en 4B-modell avgjore om den skal kalle verktoyet - vi gjor det selv,
# og svarer kort. Da kan assistenten aldri pastaa at den har lagt noe til uten a ha gjort det.
_LEGG_TIL = re.compile(
    r"(?:legg|sett|tilføy|tilfoy)\s+(?:til\s+)?(.+?)\s+(?:på|pa|paa|til)\s+handlelist",
    re.IGNORECASE,
)


def direkte_handleliste(tekst: str, family) -> Optional[str]:
    """Returnerer et ferdig svar hvis teksten er en klar 'legg X pa handlelisten'."""
    t = (tekst or "").strip()
    if not t or t.endswith("?") or family is None:
        return None
    lav = t.lower()
    if lav.startswith(("skal jeg", "kan du", "kan dere", "bor jeg", "hva")):
        return None
    m = _LEGG_TIL.search(t)
    if not m:
        return None
    raa = m.group(1)
    varer = [v.strip(" .!,") for v in re.split(r",|\s+og\s+|\s+\+\s+", raa) if v.strip(" .!,")]
    if not varer:
        return None
    nye = family.legg_til(varer)
    if nye:
        if len(nye) == 1:
            return "La til %s på handlelisten." % nye[0]
        return "La til %s og %s på handlelisten." % (", ".join(nye[:-1]), nye[-1])
    return "De står allerede på handlelisten."


_AAPNE = re.compile(
    r"^(?:kan du\s+)?(?:vær så snill\s+)?(?:åpne|apne|opne|gå til|ga til)\s+(.+)$",
    re.IGNORECASE,
)


def direkte_aapne(tekst: str):
    """Returnerer (url, svar) hvis brukeren ber oss apne et nettsted."""
    t = (tekst or "").strip().rstrip(".!")
    m = _AAPNE.match(t)
    if not m:
        return None
    raa = m.group(1).strip().strip('"').strip()
    if not raa or " " in raa.strip() and "." not in raa:
        return None
    domene = raa.split()[0] if " " in raa else raa
    if "." not in domene and not domene.startswith("http"):
        return None
    url = domene if domene.startswith("http") else "https://" + domene
    return url, "Åpner %s." % domene


_ALARM = re.compile(
    r"(?:sett|still|lag|lag\s+en)\s+(?:en\s+)?alarm\s+(?:pa\s+|til\s+)?(?:klokka\s+|kl\.?\s*)?"
    r"(\d{1,2})(?:[:.](\d{2}))?",
    re.IGNORECASE,
)
_ALARM_ORD = re.compile(
    r"(?:sett|still|lag|lag\s+en)\s+(?:en\s+)?alarm\s+(?:pa\s+|til\s+)?(?:klokka\s+|kl\.?\s*)?"
    r"([a-zæøå]+)",
    re.IGNORECASE,
)
_TIMER = {
    "ett": 1, "to": 2, "tre": 3, "fire": 4, "fem": 5, "seks": 6, "sju": 7, "syv": 7,
    "åtte": 8, "atte": 8, "ni": 9, "ti": 10, "elleve": 11, "tolv": 12,
}


def direkte_alarm(tekst: str):
    """Returnerer (tid, svar) hvis brukeren ber om en alarm med klokkeslett."""
    t = (tekst or "").strip()
    m = _ALARM.search(t)
    if m:
        time = int(m.group(1))
        minutt = int(m.group(2) or 0)
        if 0 <= time <= 23 and 0 <= minutt <= 59:
            return "%02d:%02d" % (time, minutt), "Alarmen er satt til %02d:%02d." % (time, minutt)
    m = _ALARM_ORD.search(t)
    if m:
        ord_ = m.group(1).lower()
        if ord_ in _TIMER:
            time = _TIMER[ord_]
            return "%02d:00" % time, "Alarmen er satt til %02d:00." % time
    return None


class Brain:
    """Tynn klient mot en OpenAI-kompatibel lokalmodell."""

    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None,
                 timeout: float = 180.0, family=None):
        self.base_url = (base_url or DEFAULT_URL).rstrip("/")
        self.model = model or DEFAULT_MODEL
        self.timeout = timeout
        self.family = family
        self.siste_feil = ""
        self.siste_handling: Optional[dict] = None

    # ---------- status ----------

    def modeller(self) -> List[str]:
        try:
            with urllib.request.urlopen(self.base_url + "/models", timeout=5) as r:
                d = json.loads(r.read().decode("utf-8"))
            return [m.get("id", "") for m in d.get("data", [])]
        except Exception as exc:  # noqa: BLE001
            self.siste_feil = str(exc)
            return []

    def tilgjengelig(self) -> bool:
        return bool(self.modeller())

    def status(self) -> Dict[str, Any]:
        mods = self.modeller()
        return {
            "modell": self.model,
            "url": self.base_url,
            "tilgjengelig": bool(mods),
            "modeller": mods,
            "feil": self.siste_feil if not mods else "",
        }

    # ---------- verktøy ----------

    def verktoydefinisjoner(self) -> List[dict]:
        if not self.family:
            return []
        return [
            {
                "type": "function",
                "function": {
                    "name": "legg_til_handleliste",
                    "description": "Legger en eller flere varer pa familiens handleliste.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "varer": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Varene som skal legges til, f.eks. ['melk', 'brod']",
                            }
                        },
                        "required": ["varer"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "vis_handleliste",
                    "description": "Viser det som star pa handlelisten na.",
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
                        "properties": {
                            "tekst": {"type": "string", "description": "Hva det gjelder"},
                            "naar": {"type": "string", "description": "Nar, f.eks. 'i morgen klokka 08'"},
                        },
                        "required": ["tekst"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "aapne_nettsted",
                    "description": (
                        "Apner et nettsted pa brukerens telefon. Bruk denne nar brukeren "
                        "ber deg apne en side, f.eks. jobbinnlogging, bank eller skoleskjema."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "url": {"type": "string", "description": "Full adresse, f.eks. https://jobb.no/login"},
                        },
                        "required": ["url"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "ring",
                    "description": "Apner telefonappen med et nummer klart (ringer ikke selv).",
                    "parameters": {
                        "type": "object",
                        "properties": {"nummer": {"type": "string"}},
                        "required": ["nummer"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "sett_alarm",
                    "description": "Setter en alarm pa telefonen.",
                    "parameters": {
                        "type": "object",
                        "properties": {"tid": {"type": "string", "description": "HH:MM"}},
                        "required": ["tid"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "send_melding",
                    "description": "Apner meldingsappen med mottaker og tekst klar (sender ikke selv).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "til": {"type": "string", "description": "Navn eller nummer"},
                            "tekst": {"type": "string"},
                        },
                        "required": ["tekst"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "sok_pa_nett",
                    "description": (
                        "Soker pa internett etter fersk informasjon: sport, vaer, nyheter, "
                        "priser, apningstider, arrangement. Bruk denne nar du ikke vet hva "
                        "som skjer i dag."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "sporsmal": {"type": "string", "description": "Hva du leter etter"},
                        },
                        "required": ["sporsmal"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "husk",
                    "description": "Lagrer en faktisk opplysning om familien som Nimay skal huske senere.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "tekst": {"type": "string", "description": "Det som skal huskes"},
                        },
                        "required": ["tekst"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "hva_husker_du",
                    "description": "Viser det Nimay har lagret om familien.",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
        ]

    def kjor_verktoy(self, navn: str, args: dict) -> str:
        fam = self.family
        if fam is None:
            return "Ingen familietilgang."
        try:
            if navn == "legg_til_handleliste":
                varer = args.get("varer") or []
                if isinstance(varer, str):
                    varer = [v.strip() for v in varer.split(",") if v.strip()]
                nye = fam.legg_til(varer)
                return ("La til: " + ", ".join(nye)) if nye else "Ingen nye varer (de sto der allerede)."
            if navn == "vis_handleliste":
                h = fam.handleliste()
                return ("Handlelisten: " + ", ".join(h)) if h else "Handlelisten er tom."
            if navn == "lag_paaminnelse":
                p = fam.ny_paaminnelse(args.get("tekst", ""), args.get("naar", ""))
                return "Lagret paminnelelse: %s %s" % (p["tekst"], p["naar"])
            if navn == "aapne_nettsted":
                url = (args.get("url") or "").strip()
                if not url.startswith("http"):
                    return "Ugyldig adresse."
                self.siste_handling = {"type": "aapne_url", "url": url[:500]}
                return "Apnet %s pa telefonen." % url
            if navn == "ring":
                nummer = (args.get("nummer") or "").strip()
                if not nummer:
                    return "Jeg trenger et nummer."
                self.siste_handling = {"type": "ring", "nummer": nummer[:40]}
                return "Apnet telefonappen med %s." % nummer
            if navn == "sett_alarm":
                tid = (args.get("tid") or "").strip()
                if not tid:
                    return "Jeg trenger et klokkeslett."
                self.siste_handling = {"type": "alarm", "tid": tid[:20]}
                return "Satte alarm pa %s." % tid
            if navn == "send_melding":
                self.siste_handling = {
                    "type": "sms",
                    "til": (args.get("til") or "").strip()[:60],
                    "tekst": (args.get("tekst") or "").strip()[:400],
                }
                return "Apnet meldingsappen med teksten klar."
            if navn == "sok_pa_nett":
                r = websearch.sok(args.get("sporsmal", ""))
                if r.get("feil"):
                    return r["feil"]
                return r["tekst"] or "Ingen treff."
            if navn == "husk":
                fam.husk(args.get("tekst", ""))
                return "Lagret."
            if navn == "hva_husker_du":
                m = fam.minner()
                return ("Jeg husker: " + "; ".join(x["tekst"] for x in m)) if m else "Jeg husker ingenting enna."
        except Exception as exc:  # noqa: BLE001
            return "Verktoyfeil: %s" % exc
        return "Ukjent verktoy: %s" % navn

    # ---------- samtale ----------

    def _system(self) -> str:
        tekst = PERSONA
        if self.family:
            h = self.family.handleliste()
            m = self.family.minner(6)
            deler = []
            if h:
                deler.append("Handlelisten akkurat na: " + ", ".join(h))
            if m:
                deler.append("Det du husker om familien: " + "; ".join(x["tekst"] for x in m))
            if deler:
                tekst += "\n\n" + "\n".join(deler)
        return tekst

    def _meldinger(self, historikk: Optional[List[dict]], tekst: str) -> List[dict]:
        msgs = [{"role": "system", "content": self._system()}]
        for h in (historikk or [])[-12:]:
            rolle = h.get("role")
            if rolle in ("user", "assistant") and h.get("content"):
                msgs.append({"role": rolle, "content": str(h["content"])[:2000]})
        msgs.append({"role": "user", "content": tekst})
        return msgs

    def svar(self, tekst: str, historikk: Optional[List[dict]] = None,
             maks_runder: int = 4) -> Dict[str, Any]:
        """Ett svar, med opptil `maks_runder` verktoykall."""
        alarm = direkte_alarm(tekst)
        if alarm is not None:
            self.siste_handling = {"type": "alarm", "tid": alarm[0]}
            return {"svar": alarm[1], "verktoy": ["sett_alarm"],
                    "modell": "regel", "sekunder": 0.0}

        aapne = direkte_aapne(tekst)
        if aapne is not None:
            self.siste_handling = {"type": "aapne_url", "url": aapne[0]}
            return {"svar": aapne[1], "verktoy": ["aapne_nettsted"],
                    "modell": "regel", "sekunder": 0.0}

        direkte = direkte_handleliste(tekst, self.family)
        if direkte is not None:
            return {"svar": direkte, "verktoy": ["legg_til_handleliste"],
                    "modell": "regel", "sekunder": 0.0}

        msgs = self._meldinger(historikk, tekst)
        verktoy = self.verktoydefinisjoner()
        brukt: List[str] = []
        forord: List[str] = []
        self.siste_handling = None
        start = time.time()

        tving_forst = False
        for runde in range(maks_runder):
            payload = {
                "model": self.model,
                "messages": msgs,
                "temperature": 0.35,
                "stream": False,
                "think": False,
                "keep_alive": "30m",
            }
            if verktoy:
                payload["tools"] = verktoy
                payload["tool_choice"] = "required" if tving_forst else "auto"
            try:
                with _post(self.base_url + "/chat/completions", payload, self.timeout) as r:
                    data = json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                raise BrainError("modellen svarte %s: %s" % (exc.code, exc.read()[:200])) from exc
            except Exception as exc:  # noqa: BLE001
                raise BrainError("fikk ikke kontakt med modellen: %s" % exc) from exc

            valg = (data.get("choices") or [{}])[0]
            mld = valg.get("message") or {}
            kall = mld.get("tool_calls") or []
            if not kall:
                # Modellen svarte med tekst. Ber brukeren om en handling, gjor vi
                # ett forsok til der verktoykall er pakrevd - ellers kunne den
                # pastatt at den la noe pa handlelisten uten aa gjore det.
                if verktoy and not brukt and not tving_forst and ser_ut_som_handling(tekst):
                    tving_forst = True
                    continue
                svar = (mld.get("content") or "").strip()
                if forord:
                    svar = " ".join(forord + [svar]).strip()
                return {
                    "svar": svar,
                    "verktoy": brukt,
                    "modell": data.get("model", self.model),
                    "sekunder": round(time.time() - start, 2),
                }

            forut = (mld.get("content") or "").strip()
            if forut:
                forord.append(forut)
            msgs.append({"role": "assistant", "content": forut, "tool_calls": kall})
            for k in kall:
                fn = k.get("function") or {}
                navn = fn.get("name") or ""
                try:
                    args = json.loads(fn.get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {}
                resultat = self.kjor_verktoy(navn, args)
                brukt.append(navn)
                msgs.append({"role": "tool", "tool_call_id": k.get("id", navn),
                             "content": resultat})

        # Modellen brukte alle rundene pa verktoy. Da ber vi om et svar uten
        # verktoy, slik at brukeren alltid far noe - aldri en tom hånd.
        try:
            msgs.append({
                "role": "system",
                "content": "Svar na med det du har funnet. Ikke bruk verktoy. Vær kort.",
            })
            with _post(self.base_url + "/chat/completions",
                       {"model": self.model, "messages": msgs, "temperature": 0.35,
                        "stream": False, "think": False, "keep_alive": "30m"},
                       self.timeout) as r:
                data = json.loads(r.read().decode("utf-8"))
            mld = (data.get("choices") or [{}])[0].get("message") or {}
            svar = (mld.get("content") or "").strip()
        except Exception:  # noqa: BLE001
            svar = ""
        if not svar:
            svar = "Jeg fant ikke et klart svar. Kan du sporre litt mer presist?"
        if forord:
            svar = " ".join(forord + [svar]).strip()
        return {
            "svar": svar,
            "verktoy": brukt,
            "modell": self.model,
            "sekunder": round(time.time() - start, 2),
        }

    def strom(self, tekst: str, historikk: Optional[List[dict]] = None) -> Iterator[str]:
        """Strommer tekstbiter. Verktoykall handteres forst uten strom."""
        msgs = self._meldinger(historikk, tekst)
        payload = {
            "model": self.model,
            "messages": msgs,
            "temperature": 0.6,
            "stream": True,
            "think": False,
            "keep_alive": "30m",
        }
        try:
            resp = _post(self.base_url + "/chat/completions", payload, self.timeout, stream=True)
        except Exception as exc:  # noqa: BLE001
            raise BrainError("fikk ikke kontakt med modellen: %s" % exc) from exc
        with resp:
            for raw in resp:
                linje = raw.decode("utf-8", "replace").strip()
                if not linje.startswith("data:"):
                    continue
                bit = linje[5:].strip()
                if bit == "[DONE]":
                    break
                try:
                    d = json.loads(bit)
                except json.JSONDecodeError:
                    continue
                delta = ((d.get("choices") or [{}])[0].get("delta") or {}).get("content")
                if delta:
                    yield delta
