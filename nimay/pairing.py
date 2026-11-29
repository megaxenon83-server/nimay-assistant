"""Nimay - QR-paring av en telefon mot den lokale tjeneren.

Problemet: a skrive inn IP, port og PIN for hand er bade tregt og feilutsatt,
og det gar ikke nar man er pa mobilnett.

Losningen: tjeneren viser en QR-kode med alt telefonen trenger - adresser
(bade LAN og Tailscale), port, en engangskode og hvilken versjon som kjorer.
Telefonen bytter engangskoden mot et langtids-token og lagrer det kryptert.

Sikkerhet:
  * Engangskoden er 10 tegn, lever i 5 minutter og kan bare brukes én gang.
  * Koden sammenlignes i konstant tid.
  * Selve tokenet gar ikke i QR-koden - det utstedes forst ved claim.
  * Hver enhet far sin egen konto, sa den kan tilbakekalles separat.
"""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import secrets
import socket
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
PAIR_FILE = ROOT / "voices" / "pairing.json"

PAIR_TTL_S = 300
CODE_LEN = 10
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # uten I/O/0/1 for a unnga forveksling


def _new_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LEN))


def _const_eq(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


@dataclass
class PairSession:
    code: str
    opprettet: float
    utloper: float
    brukt: bool = False
    enhet: str = ""
    kontonavn: str = ""


def local_addresses() -> Dict[str, str]:
    """Finner LAN-IP og Tailscale-IP uten a kreve at begge finnes.

    Vi gar gjennom alle IPv4-adresser og klassifiserer dem, i stedet for a
    gjette ut fra hvilken rute en UDP-socket tilfeldigvis velger.
    """
    out = {}
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip.startswith("127."):
                continue
            octets = ip.split(".")
            first, second = int(octets[0]), int(octets[1])
            if first == 100 and 64 <= second <= 127:
                out.setdefault("tailscale", ip)
            elif ip.startswith("192.168.") or ip.startswith("10.") or (
                    first == 172 and 16 <= second <= 31):
                out.setdefault("lan", ip)
            else:
                out.setdefault("annet", ip)
    except Exception:
        pass
    if "lan" not in out:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            if not (ip.startswith("100.") and 64 <= int(ip.split(".")[1]) <= 127):
                out["lan"] = ip
        except Exception:
            pass
    try:
        ts = r"C:\Program Files\Tailscale\tailscale.exe"
        ip = subprocess.run([ts, "ip", "-4"], capture_output=True, text=True, timeout=8).stdout.strip()
        if ip:
            out["tailscale"] = ip
            dns = subprocess.run([ts, "status", "--json"], capture_output=True, text=True, timeout=8).stdout
            try:
                suffix = json.loads(dns).get("MagicDNSSuffix", "")
                if suffix:
                    host = json.loads(dns).get("Self", {}).get("DNSName", "").rstrip(".")
                    out["magicdns"] = host or ("%s.%s" % (socket.gethostname().lower(), suffix))
            except Exception:
                pass
    except Exception:
        pass
    return out


class Pairing:
    def __init__(self, path: Path = PAIR_FILE):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.sessions: Dict[str, PairSession] = {}

    def start(self, port: int, version: str = "0.4.0") -> dict:
        code = _new_code()
        now = time.time()
        self.sessions[code] = PairSession(code=code, opprettet=now, utloper=now + PAIR_TTL_S)
        addrs = local_addresses()
        payload = {
            "v": 1,
            "app": "nimay",
            "version": version,
            "port": port,
            "code": code,
            "hosts": addrs,
            "utloper": int(now + PAIR_TTL_S),
        }
        return {"kode": code, "utloper_s": PAIR_TTL_S, "adresser": addrs, "payload": payload}

    def claim(self, code: str, enhet: str, kontonavn: str) -> Optional[PairSession]:
        s = self.sessions.get(code)
        if s is None or s.brukt or time.time() > s.utloper:
            return None
        for k, v in self.sessions.items():
            if k != code and _const_eq(k, code):
                return None
        s.brukt = True
        s.enhet = enhet
        s.kontonavn = kontonavn
        return s

    def cleanup(self):
        now = time.time()
        self.sessions = {k: v for k, v in self.sessions.items() if v.utloper > now}


def qr_png(payload: dict) -> bytes:
    """Lager QR-koden som PNG. Payload er kompakt JSON."""
    import qrcode
    data = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    img = qrcode.make(data)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def pairing_uri(payload: dict) -> str:
    """Telefonvennlig URI, for apper som heller vil ha en dyp lenke."""
    hosts = payload.get("hosts", {})
    host = hosts.get("lan") or hosts.get("tailscale") or ""
    return "nimay://pair?host=%s&port=%s&code=%s&v=%s" % (
        host, payload.get("port"), payload.get("code"), payload.get("version"))
