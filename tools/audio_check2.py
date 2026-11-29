"""Sjekk lydmaskinvaren, versjon 2: riktige samplingsrater og strommer."""
import time

import numpy as np
import sounddevice as sd

IN_SR = 16000


def rms(x):
    x = np.nan_to_num(np.asarray(x, dtype=np.float64))
    return float(np.sqrt(np.mean(x ** 2) + 1e-12))


def main():
    ind = sd.default.device[0]
    outd = sd.default.device[1]
    di = sd.query_devices(ind)
    do = sd.query_devices(outd)
    print("input %d: %s  default_sr=%s" % (ind, di["name"], di["default_samplerate"]))
    print("output %d: %s default_sr=%s" % (outd, do["name"], do["default_samplerate"]))

    out_sr = int(do["default_samplerate"])
    chunks = []

    def cb(indata, frames, t, status):
        chunks.append(indata.copy())

    with sd.InputStream(samplerate=IN_SR, channels=1, dtype="float32", blocksize=512,
                        device=ind, callback=cb):
        time.sleep(1.5)
        base = np.concatenate(chunks) if chunks else np.zeros(1, np.float32)
        chunks.clear()
        t = np.linspace(0, 1.0, out_sr, endpoint=False)
        tone = (0.3 * np.sin(2 * np.pi * 1000 * t)).astype(np.float32)
        sd.play(tone, samplerate=out_sr, device=outd, blocking=False)
        time.sleep(2.0)
        during = np.concatenate(chunks) if chunks else np.zeros(1, np.float32)

    print("romstoy rms=%.5f" % rms(base))
    print("under tone rms=%.5f peak=%.5f" % (rms(during), float(np.nanmax(np.abs(during)))))
    ratio = rms(during) / max(rms(base), 1e-9)
    print("forhold=%.1fx" % ratio)
    print("KONKLUSJON:", "ekko hores - akustisk sloyfe mulig" if ratio > 4 and rms(during) > 0.003
          else "ingen ekko - hoyttaler og mikrofon er ikke akustisk koblet")


if __name__ == "__main__":
    main()
