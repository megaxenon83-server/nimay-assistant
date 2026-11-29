"""Familiens små data: handleliste, påminnelser og ting Nimay skal huske.

Lagres som JSON i <app>/data/family.json slik at det overlever oppdateringer
og omstart. Ingen database, ingen sky - bare en fil brukeren eier.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "family.json"

MAX_MINNER = 200
MAX_PAAMINNELSER = 100


class Family:
    def __init__(self, path: Path | None = None):
        self.path = Path(path or DEFAULT_PATH)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data: Dict[str, Any] = self._load()

    # ---------- lagring ----------

    def _load(self) -> Dict[str, Any]:
        if self.path.exists():
            try:
                d = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(d, dict):
                    return {
                        "handleliste": [x for x in d.get("handleliste", []) if isinstance(x, str)],
                        "ferdige": [x for x in d.get("ferdige", []) if isinstance(x, str)],
                        "paaminnelser": list(d.get("paaminnelser", [])),
                        "minner": list(d.get("minner", [])),
                    }
            except Exception:
                pass
        return {"handleliste": [], "ferdige": [], "paaminnelser": [], "minner": []}

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    # ---------- handleliste ----------

    def legg_til(self, varer: List[str]) -> List[str]:
        nye = []
        for v in varer:
            v = (v or "").strip()
            if not v:
                continue
            if v.lower() in (x.lower() for x in self.data["handleliste"]):
                continue
            self.data["handleliste"].append(v)
            nye.append(v)
        self.save()
        return nye

    def handleliste(self) -> List[str]:
        return list(self.data["handleliste"])

    def fjern_fra_handleliste(self, vare: str) -> bool:
        vare = (vare or "").strip().lower()
        før = len(self.data["handleliste"])
        self.data["handleliste"] = [x for x in self.data["handleliste"] if x.lower() != vare]
        self.save()
        return len(self.data["handleliste"]) < før

    def sett_ferdig(self, vare: str, ferdig: bool = True) -> bool:
        vare = (vare or "").strip()
        if not vare:
            return False
        lav = vare.lower()
        if ferdig:
            treff = [x for x in self.data["handleliste"] if x.lower() == lav]
            if not treff:
                return False
            self.data["handleliste"] = [x for x in self.data["handleliste"] if x.lower() != lav]
            self.data["ferdige"].append(treff[0])
        else:
            treff = [x for x in self.data["ferdige"] if x.lower() == lav]
            if not treff:
                return False
            self.data["ferdige"] = [x for x in self.data["ferdige"] if x.lower() != lav]
            self.data["handleliste"].append(treff[0])
        self.save()
        return True

    def fjern(self, vare: str) -> bool:
        vare = (vare or "").strip().lower()
        før = len(self.data["handleliste"]) + len(self.data["ferdige"])
        self.data["handleliste"] = [x for x in self.data["handleliste"] if x.lower() != vare]
        self.data["ferdige"] = [x for x in self.data["ferdige"] if x.lower() != vare]
        self.save()
        return (len(self.data["handleliste"]) + len(self.data["ferdige"])) < før

    def ferdige(self) -> List[str]:
        return list(self.data.get("ferdige", []))

    def tom_handleliste(self) -> None:
        self.data["handleliste"] = []
        self.data["ferdige"] = []
        self.save()

    # ---------- påminnelser ----------

    def ny_paaminnelse(self, tekst: str, naar: str = "") -> Dict[str, Any]:
        p = {
            "tekst": (tekst or "").strip(),
            "naar": (naar or "").strip(),
            "laget": time.strftime("%Y-%m-%d %H:%M"),
        }
        self.data["paaminnelser"].append(p)
        self.data["paaminnelser"] = self.data["paaminnelser"][-MAX_PAAMINNELSER:]
        self.save()
        return p

    def paaminnelser(self) -> List[Dict[str, Any]]:
        return list(self.data["paaminnelser"])

    # ---------- minne ----------

    def husk(self, tekst: str) -> Dict[str, Any]:
        m = {"tekst": (tekst or "").strip(), "laget": time.strftime("%Y-%m-%d %H:%M")}
        self.data["minner"] = [x for x in self.data["minner"] if x.get("tekst") != m["tekst"]]
        self.data["minner"].append(m)
        self.data["minner"] = self.data["minner"][-MAX_MINNER:]
        self.save()
        return m

    def minner(self, limit: int = 12) -> List[Dict[str, Any]]:
        return list(self.data["minner"])[-limit:]

    def glem(self, tekst: str) -> bool:
        før = len(self.data["minner"])
        self.data["minner"] = [x for x in self.data["minner"]
                               if (tekst or "").lower() not in x.get("tekst", "").lower()]
        self.save()
        return len(self.data["minner"]) < før
