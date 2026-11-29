"""Nimay - enkel men ekte autentisering og isolasjon for Voice Studio.

Modell: hvert familiemedlem har en konto med navn, PIN og rolle. Ved innlogging
far de et token (tilfeldig, 32 byte) som lagres som SHA-256 pa disk - aldri i
klartekst. Tokenet brukes som `Authorization: Bearer <token>`.

Isolasjon:
  * `admin` (forelder/eier) ser og kan endre alle profiler.
  * `member` ser egne profiler + delte (`eier == "felles"`), og kan bare
    opprette/slette egne.
  * `barn` ser egne + delte, og kan ikke slette andres eller bruke andres stemmer.

Dette er bevisst enkelt: PIN + token, ingen passordhashing med argon2. For en
lokal familietjener pa hjemmenettet er det forholdsmessig - men det er ekte
tilgangskontroll, ikke bare et skjult felt i UI-et.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
AUTH_FILE = ROOT / "voices" / "auth.json"

ROLES = ("admin", "member", "barn")


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _hash_pin(pin: str, salt: str) -> str:
    return hashlib.sha256((salt + pin).encode("utf-8")).hexdigest()


@dataclass
class Account:
    navn: str
    rolle: str = "member"
    salt: str = field(default_factory=lambda: secrets.token_hex(8))
    pin_hash: str = ""
    opprettet: float = field(default_factory=time.time)


@dataclass
class Session:
    token_hash: str
    navn: str
    rolle: str
    opprettet: float
    utloper: float


class Auth:
    def __init__(self, path: Path = AUTH_FILE):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.accounts: Dict[str, Account] = {}
        self.sessions: Dict[str, Session] = {}
        self._load()

    # --- persistens ---
    def _load(self):
        if not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            for navn, a in data.get("accounts", {}).items():
                self.accounts[navn] = Account(**a)
            for th, s in data.get("sessions", {}).items():
                if s.get("utloper", 0) > time.time():
                    self.sessions[th] = Session(**s)
        except Exception:
            pass

    def save(self):
        self.path.write_text(json.dumps({
            "accounts": {n: {"navn": a.navn, "rolle": a.rolle, "salt": a.salt,
                             "pin_hash": a.pin_hash, "opprettet": a.opprettet}
                         for n, a in self.accounts.items()},
            "sessions": {th: {"token_hash": s.token_hash, "navn": s.navn, "rolle": s.rolle,
                              "opprettet": s.opprettet, "utloper": s.utloper}
                         for th, s in self.sessions.items()},
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- kontoer ---
    def add_account(self, navn: str, pin: str, rolle: str = "member") -> Account:
        if rolle not in ROLES:
            raise ValueError("ukjent rolle")
        a = Account(navn=navn, rolle=rolle, pin_hash="")
        a.pin_hash = _hash_pin(pin, a.salt)
        self.accounts[navn] = a
        self.save()
        return a

    def ensure_bootstrap(self) -> Optional[str]:
        """Forste oppstart: lag en eier-konto og returner PIN en gang."""
        if self.accounts:
            return None
        pin = "%04d" % secrets.randbelow(10000)
        self.add_account("eier", pin, "admin")
        return pin

    # --- sesjoner ---
    def login(self, navn: str, pin: str, ttl_hours: int = 12 * 30) -> Optional[str]:
        a = self.accounts.get(navn)
        if a is None or _hash_pin(pin, a.salt) != a.pin_hash:
            return None
        token = secrets.token_urlsafe(32)
        now = time.time()
        self.sessions[_hash(token)] = Session(token_hash=_hash(token), navn=navn, rolle=a.rolle,
                                              opprettet=now, utloper=now + ttl_hours * 3600)
        self.save()
        return token

    def who(self, token: Optional[str]) -> Optional[Session]:
        if not token:
            return None
        s = self.sessions.get(_hash(token))
        if s is None or s.utloper < time.time():
            return None
        return s

    # --- isolasjon ---
    @staticmethod
    def can_see(session: Session, eier: str) -> bool:
        if session.rolle == "admin":
            return True
        return eier in (session.navn, "felles")

    @staticmethod
    def can_modify(session: Session, eier: str) -> bool:
        if session.rolle == "admin":
            return True
        if session.rolle == "barn":
            return eier == session.navn
        return eier == session.navn

    @staticmethod
    def can_manage_accounts(session: Session) -> bool:
        return session.rolle == "admin"
