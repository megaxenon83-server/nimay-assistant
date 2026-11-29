"""Nimay - stemmeprofiler: ti innebygde norske stemmer + lagrede brukerstemmer.

En stemmeprofil er en naturlig-språk-beskrivelse som VoxCPM2 bruker som
voice-design. Beskrivelsen er selve identiteten: samme beskrivelse gir samme
stemme hver gang, uavhengig av omstart (gitt samme seed og modell).

Hver profil har:
  id, navn, beskrivelse (engelsk prompt til modellen), norsk beskrivelse,
  kjonn, alder, personlighet, eier (familiemedlem), seed, cfg, timesteps.
"""
from __future__ import annotations

import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
VOICE_DIR = ROOT / "voices"
DEMO_DIR = ROOT / "samples" / "voices"
PROFILE_FILE = VOICE_DIR / "profiles.json"


@dataclass
class VoiceProfile:
    id: str
    navn: str
    beskrivelse: str          # engelsk prompt til VoxCPM2
    norsk: str                # norsk menneskelesbar beskrivelse
    kjonn: str
    alder: str
    personlighet: str
    seed: int = 1000
    cfg: float = 2.0
    timesteps: int = 10
    eier: str = "felles"
    innebygd: bool = False
    opprettet: float = field(default_factory=time.time)


# Ti innebygde stemmer: fem kvinner, fem menn, ulik alder/tone/personlighet.
BUILTIN: List[VoiceProfile] = [
    VoiceProfile(
        id="kvinne_varm", navn="Ingrid – varm og rolig",
        beskrivelse="(A warm Norwegian woman in her thirties, friendly and calm, gentle voice, speaking natural Norwegian bokm\u00e5l)",
        norsk="Varm, rolig kvinne i 30-\u00e5rene. Trygg og omsorgsfull.",
        kjonn="kvinne", alder="30-\u00e5rene", personlighet="rolig, omsorgsfull", seed=1000, innebygd=True),
    VoiceProfile(
        id="kvinne_lekende", navn="Mia – ung og lekende",
        beskrivelse="(A young Norwegian woman in her twenties, playful and quick, smiling voice, light and energetic, speaking natural Norwegian)",
        norsk="Ung, rask og leken kvinne. Mye energi og smil i stemmen.",
        kjonn="kvinne", alder="20-\u00e5rene", personlighet="lekende, energisk", seed=1007, innebygd=True),
    VoiceProfile(
        id="kvinne_voksen", navn="Anne – voksen og presis",
        beskrivelse="(A composed Norwegian woman in her forties, clear and precise diction, professional but friendly, speaking natural Norwegian bokm\u00e5l)",
        norsk="Voksen, presis kvinne i 40-\u00e5rene. Tydelig og profesjonell.",
        kjonn="kvinne", alder="40-\u00e5rene", personlighet="presis, profesjonell", seed=1013, innebygd=True),
    VoiceProfile(
        id="kvinne_ung", navn="Sofie – ten\u00e5ring",
        beskrivelse="(A Norwegian teenage girl, fifteen years old, casual and quick, slightly bored but friendly, speaking natural Norwegian)",
        norsk="Ten\u00e5ringsjente, uformell og rask. Litt uinteressert, men vennlig.",
        kjonn="kvinne", alder="ten\u00e5ring", personlighet="uformell, kjapp", seed=1019, innebygd=True),
    VoiceProfile(
        id="kvinne_eldre", navn="Liv – bestemor",
        beskrivelse="(An elderly Norwegian woman in her seventies, warm grandmotherly voice, slower pace, gentle and kind, speaking natural Norwegian bokm\u00e5l)",
        norsk="Eldre kvinne, varm bestemorsstemme. Rolig tempo, mild og snill.",
        kjonn="kvinne", alder="70-\u00e5rene", personlighet="varm, mild", seed=1021, innebygd=True),
    VoiceProfile(
        id="mann_dyp", navn="Lars – dyp og trygg",
        beskrivelse="(A Norwegian man in his forties, deep warm voice, relaxed and confident, speaking natural Norwegian bokm\u00e5l)",
        norsk="Mann i 40-\u00e5rene med dyp, varm stemme. Rolig og trygg.",
        kjonn="mann", alder="40-\u00e5rene", personlighet="trygg, rolig", seed=1031, innebygd=True),
    VoiceProfile(
        id="mann_torr", navn="Henrik – t\u00f8rr humor",
        beskrivelse="(A Norwegian man in his thirties, dry humour, understated and slightly ironic, speaking natural Norwegian)",
        norsk="Mann i 30-\u00e5rene med t\u00f8rr humor og lavm\u00e6lt ironi.",
        kjonn="mann", alder="30-\u00e5rene", personlighet="t\u00f8rr, ironisk", seed=1037, innebygd=True),
    VoiceProfile(
        id="mann_ung", navn="Jonas – ung og entusiastisk",
        beskrivelse="(A young Norwegian man in his early twenties, enthusiastic and quick, bright voice, speaking natural Norwegian)",
        norsk="Ung mann, entusiastisk og rask. Lys og ivrig stemme.",
        kjonn="mann", alder="20-\u00e5rene", personlighet="entusiastisk, ivrig", seed=1043, innebygd=True),
    VoiceProfile(
        id="mann_eldre", navn="Knut – erfaren og rolig",
        beskrivelse="(An elderly Norwegian man in his seventies, deep calm voice, measured pace, wise and kind, speaking natural Norwegian bokm\u00e5l)",
        norsk="Eldre mann, dyp og rolig. Rolig tempo, erfaren og vennlig.",
        kjonn="mann", alder="70-\u00e5rene", personlighet="rolig, erfaren", seed=1049, innebygd=True),
    VoiceProfile(
        id="mann_stor", navn="Even – lys og sosial",
        beskrivelse="(A Norwegian man in his fifties, light social voice, talkative and friendly, slight smile in the voice, speaking natural Norwegian)",
        norsk="Mann i 50-\u00e5rene, lys og sosial. Pratsom og vennlig.",
        kjonn="mann", alder="50-\u00e5rene", personlighet="sosial, pratsom", seed=1053, innebygd=True),
]


class VoiceStore:
    """Lagrer brukerstemmer på disk slik at de overlever omstart."""

    def __init__(self, path: Path = PROFILE_FILE):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.profiles: Dict[str, VoiceProfile] = {p.id: p for p in BUILTIN}
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                for item in data.get("profiles", []):
                    p = VoiceProfile(**item)
                    if not p.innebygd:
                        self.profiles[p.id] = p
            except Exception:
                pass

    def save(self):
        user = [asdict(p) for p in self.profiles.values() if not p.innebygd]
        self.path.write_text(json.dumps({"profiles": user}, ensure_ascii=False, indent=2), encoding="utf-8")

    def list(self) -> List[VoiceProfile]:
        return sorted(self.profiles.values(), key=lambda p: (not p.innebygd, p.navn))

    def get(self, vid: str) -> Optional[VoiceProfile]:
        return self.profiles.get(vid)

    def create(self, navn: str, beskrivelse: str, norsk: str = "", eier: str = "felles",
               kjonn: str = "", alder: str = "", personlighet: str = "", seed: int = 2000,
               cfg: float = 2.0, timesteps: int = 10) -> VoiceProfile:
        vid = "egen_" + uuid.uuid4().hex[:8]
        p = VoiceProfile(id=vid, navn=navn, beskrivelse=beskrivelse, norsk=norsk,
                         kjonn=kjonn, alder=alder, personlighet=personlighet,
                         seed=seed, cfg=cfg, timesteps=timesteps, eier=eier, innebygd=False)
        self.profiles[vid] = p
        self.save()
        return p

    def delete(self, vid: str) -> bool:
        p = self.profiles.get(vid)
        if p is None or p.innebygd:
            return False
        del self.profiles[vid]
        self.save()
        return True

    def update(self, vid: str, **kw) -> Optional[VoiceProfile]:
        p = self.profiles.get(vid)
        if p is None:
            return None
        for k, v in kw.items():
            if hasattr(p, k) and k not in ("id", "innebygd"):
                setattr(p, k, v)
        self.save()
        return p
