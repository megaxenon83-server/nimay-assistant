"""Pydantic-modeller for Voice Studio-API-et.

De maa ligge paa modulnivaa: FastAPI loser type-annotasjoner via modulens
globals, og klasser definert inne i en funksjon blir ikke funnet.
"""
from typing import Optional

from pydantic import BaseModel


class SpeakIn(BaseModel):
    text: str
    voice_id: str
    timesteps: Optional[int] = None


class PreviewIn(BaseModel):
    text: str
    beskrivelse: str
    seed: int = 2000


class AccountIn(BaseModel):
    navn: str
    pin: str
    rolle: str = "member"


class LoginIn(BaseModel):
    navn: str
    pin: str


class PairClaimIn(BaseModel):
    code: str
    enhet: str = "telefon"


class VoiceIn(BaseModel):
    """En stemmeprofil: navn pluss de personlighetstrekkene som styrer stemmen."""

    navn: str
    beskrivelse: str = ""
    norsk: str = ""
    eier: str = ""
    kjonn: str = ""
    alder: str = ""
    personlighet: str = ""
    seed: int = 2000


class ChatIn(BaseModel):
    tekst: str
    historikk: Optional[list[dict]] = None
    stemme: bool = False
    voice_id: Optional[str] = None


class HandlelisteIn(BaseModel):
    varer: list[str] = []
