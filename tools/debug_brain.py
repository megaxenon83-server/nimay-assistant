"""Instrumenterer hjernen: viser hver foresporsel og hva modellen svarer."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, r"C:\Prosjekter\nimay-assistant")
import nimay.brain as B  # noqa: E402
from nimay.family import Family  # noqa: E402

ekte_post = B._post


class FakeResp:
    def __init__(self, raw):
        self.raw = raw

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.raw

    def __iter__(self):
        return iter(self.raw.splitlines(keepends=True))


def spy(url, payload, timeout, stream=False):
    print("  -> tool_choice=%s, meldinger=%d" % (payload.get("tool_choice"), len(payload["messages"])))
    r = ekte_post(url, payload, timeout, stream)
    raw = r.read()
    try:
        d = json.loads(raw.decode("utf-8"))
        mld = (d.get("choices") or [{}])[0].get("message") or {}
        print("  <- kall=%s innhold=%r" % (mld.get("tool_calls"), (mld.get("content") or "")[:60]))
    except Exception as exc:  # noqa: BLE001
        print("  <- uleselig svar:", exc, raw[:120])
    return FakeResp(raw)


B._post = spy

fam = Family(Path(tempfile.mkdtemp()) / "family.json")
brain = B.Brain(base_url="http://192.168.50.3:11434/v1", model="qwen3.5:4b", family=fam)

print("=== Legg kaffe pa handlelisten ===")
r = brain.svar("Legg kaffe pa handlelisten")
print("svar:", r["svar"][:80])
print("verktoy:", r["verktoy"])
print("liste:", fam.handleliste())
