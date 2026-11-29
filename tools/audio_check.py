"""Sjekk lydmaskinvaren: kan vi ta opp, spille av, og horer mikrofonen hoyttaleren?

Brukes for a avgjore om en ekte akustisk samtale er mulig pa denne maskinen.
"""
import sys
import time

import numpy as np
import sounddevice as sd

SR = 16000


def pick(dev_type: str):
    ds = sd.query_devices()
    best = None
    for i, d in enumerate(ds):
        ch = d["max_input_channels"] if dev_type == "input" else d["max_output_channels"]
        if ch > 0 and "VelocityOne" in d["name"]:
            return i
        if ch > 0 and best is None:
            best = i
    return best


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2) + 1e-12))


def main():
    print("default input:", sd.default.device[0], "output:", sd.default.device[1])
    ind = pick("input")
    outd = pick("output")
    print("valgt input:", ind, sd.query_devices(ind)["name"])
    print("valgt output:", outd, sd.query_devices(outd)["name"])

    print("\n--- 1. stillhet / romstoy i 2 s ---")
    rec = sd.rec(int(2.0 * SR), samplerate=SR, channels=1, dtype="float32", device=ind)
    sd.wait()
    print("  rms=%.5f peak=%.5f" % (rms(rec), float(np.max(np.abs(rec)))))

    print("\n--- 2. avspilling av 1 kHz tone i 1 s + samtidig opptak (ekko-test) ---")
    t = np.linspace(0, 1.0, int(SR * 1.0), endpoint=False)
    tone = (0.25 * np.sin(2 * np.pi * 1000 * t)).astype(np.float32)
    rec2 = sd.rec(int(2.0 * SR), samplerate=SR, channels=1, dtype="float32", device=ind)
    time.sleep(0.3)
    sd.play(tone, samplerate=SR, device=outd, blocking=True)
    sd.wait()
    print("  opptatt rms=%.5f peak=%.5f" % (rms(rec2), float(np.max(np.abs(rec2)))))

    seg = rec2[int(0.3 * SR):int(1.3 * SR)]
    print("  under tonen: rms=%.5f (hvis hoyt -> mikrofonen horer hoyttaleren)" % rms(seg))
    pre = rec2[:int(0.25 * SR)]
    print("  for tonen:  rms=%.5f" % rms(pre))
    ratio = rms(seg) / max(rms(pre), 1e-9)
    print("  forhold tone/romstoy: %.1fx" % ratio)
    print("\nKONKLUSJON:", "akustisk sloyfe fungerer" if ratio > 5 and rms(seg) > 0.005
          else "mikrofonen horer ikke hoyttaleren (eller omvendt) - ekte samtale krever en person ved mikrofonen")


if __name__ == "__main__":
    sys.exit(main())
