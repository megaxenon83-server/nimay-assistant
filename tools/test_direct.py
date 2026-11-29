"""Tester at 'legg X pa handlelisten' alltid havner i handlelisten."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, r"C:\Prosjekter\nimay-assistant")
from nimay.brain import Brain, direkte_handleliste  # noqa: E402
from nimay.family import Family  # noqa: E402

fam = Family(Path(tempfile.mkdtemp()) / "family.json")

CASES = [
    "Legg kaffe pa handlelisten",
    "legg melk og brød på handlelisten",
    "Sett kjøttdeig, pasta og tomatsaus på handlelisten",
    "Kan du legge sjokolade på handlelisten?",
    "Hva står på handlelisten?",
]

print("=== regel ===")
for t in CASES:
    r = direkte_handleliste(t, fam)
    print("  %-52s -> %s" % (t, r))

print("\nhandleliste na:", fam.handleliste())

print("\n=== gjennom Brain (regel forst) ===")
b = Brain(base_url="http://192.168.50.3:11434/v1", model="qwen3.5:4b", family=fam)
r = b.svar("Legg bananer pa handlelisten")
print("  svar:", r["svar"], "| verktoy:", r["verktoy"])
print("  liste:", fam.handleliste())
