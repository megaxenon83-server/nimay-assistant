"""Tester adaptiv buffering mot fast buffer, med realistisk produksjonshastighet.

Vi simulerer TTS som produserer lyd i biter med en gitt RTF, og maler hvor mange
hull avspilleren far. Ingen GPU eller modell trengs - dette er selve
buffer-algoritmen.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nimay.realtime import AdaptivePlayer  # noqa: E402

SR = 24000


def simulate(rtf: float, chunk_s: float = 1.2, total_s: float = 12.0, adaptive: bool = True,
             fixed_ms: float = 250.0, sleep_scale: float = 1.0):
    """Lager en spiller, mater den som TTS ville gjort, og teller hull."""
    player = AdaptivePlayer(sample_rate=SR, start_ms=fixed_ms if not adaptive else 250.0,
                            min_ms=fixed_ms, max_ms=2000.0)
    player.playing = True
    produced = 0.0
    duration = 0.0
    t0 = time.perf_counter()
    while duration < total_s:
        # generer en bit
        n = int(chunk_s * SR)
        chunk = (0.1 * np.sin(2 * np.pi * 220 * np.arange(n) / SR)).astype(np.float32)
        player.push(chunk)
        produced += chunk_s
        duration += chunk_s
        # simuler at genereringen tar rtf * chunk_s
        time.sleep(rtf * chunk_s * sleep_scale)
        if time.perf_counter() - t0 > total_s * 4:
            break
    player.flush()
    # la avspillingen ga tom
    time.sleep(min(2.0, total_s * 0.2))
    result = {"rtf": rtf, "adaptive": adaptive, "underruns": player.underruns,
              "target_ms": round(1000 * player.target_s), "events": player.buffer_events,
              "vegg_s": round(time.perf_counter() - t0, 2)}
    player.close()
    return result


def main():
    rows = []
    for rtf in (0.4, 0.8, 1.2):
        for adaptive in (False, True):
            r = simulate(rtf, adaptive=adaptive, sleep_scale=1.0)
            # demp utskrift
            r["events"] = r["events"][:5]
            rows.append(r)
            print("RTF %.1f %-9s underruns=%3d  malbuffer=%4d ms"
                  % (rtf, "adaptiv" if adaptive else "fast", r["underruns"], r["target_ms"]), flush=True)
    out = ROOT / "demo" / "buffering"
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print("skrev", out / "results.json")


if __name__ == "__main__":
    main()
