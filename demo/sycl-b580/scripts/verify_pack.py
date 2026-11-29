# -*- coding: utf-8 -*-
import io
import json
import sys

p = r"F:\nimay\bench\testpack.json"
with io.open(p, encoding="utf-8") as f:
    d = json.load(f)

print("OK json")
print("oppgaver :", len(d["oppgaver"]))
print("minner   :", len(d["hukommelse"]))
print("verktoy  :", len(d["verktoy"]))
sysm = d["system_prompt"]
mem = "\n".join("- " + m for m in d["hukommelse"])
tools = json.dumps(d["verktoy"], ensure_ascii=False)
print("tegn system=%d minne=%d verktoy=%d" % (len(sysm), len(mem), len(tools)))
print("norske tegn i system:", any(c in sysm for c in "æøå"))
print("T1:", d["oppgaver"][0]["prompt"])
print("T2:", d["oppgaver"][1]["prompt"])
print("mem[3]:", d["hukommelse"][3])
