"""Tester at hjernen ikke lyver om verktoybruk.

Kjores lokalt mot B580s Ollama, uten a restarte tjenesten.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, r"C:\Prosjekter\nimay-assistant")

from nimay.brain import Brain, ser_ut_som_handling  # noqa: E402
from nimay.family import Family  # noqa: E402

tmp = Path(tempfile.mkdtemp()) / "family.json"
fam = Family(tmp)
b = Brain(base_url="http://192.168.50.3:11434/v1", model="qwen3.5:4b", family=fam)

print("=== monster ===")
for t in ["Legg kaffe pa handlelisten", "Hva star pa handlelisten?", "Husk at jeg liker te"]:
    print("  %-35s -> %s" % (t, ser_ut_som_handling(t)))

print("\n=== 1. handling som SKAL gi verktoykall ===")
r = b.svar("Legg kaffe pa handlelisten")
print("  svar:", r["svar"][:90])
print("  verktoy:", r["verktoy"])
print("  handleliste:", fam.handleliste())

print("\n=== 2. spoersmal som IKKE skal gi verktoykall ===")
r = b.svar("Hva er hovedstaden i Norge?")
print("  svar:", r["svar"][:90])
print("  verktoy:", r["verktoy"])

print("\n=== 3. spoersmal om listen ===")
r = b.svar("Hva star pa handlelisten?")
print("  svar:", r["svar"][:90])
print("  verktoy:", r["verktoy"])
