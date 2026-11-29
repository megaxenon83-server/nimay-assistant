"""Nimay - ekko-kansellering og double-talk-deteksjon for full-dupleks samtale.

Problemet: nar assistenten snakker, fanger mikrofonen opp assistentens egen stemme.
Uten kansellering vil VAD-en tro at brukeren avbryter hele tiden - eller omvendt,
vi demper mikrofonen og mister ekte avbrytelser.

Losningen er tre lag:
  1. NLMS-adaptiv filter som modellerer ekkoet fra hoyttaleren til mikrofonen.
  2. Restenergi-basert double-talk-detektor: nar residualen er mye sterkere enn
     det forventede ekkoet, er det brukeren som snakker.
  3. Spektral stoydemper (enkel) som senker romstoy uten a ta tale.

Alt er ren numpy, sa det kan kjore pa CPU uten avhengigheter - ogsa pa telefon.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np


class EchoCanceller:
    """NLMS-adaptiv ekko-kansellerer.

    filter_ms: hvor langt ekko-hale vi modellerer (romklang + forsinkelse).
    mu: steglengde (0.1-0.5). Hoyere = raskere tilpasning, mer ustabilt.
    """

    def __init__(self, sample_rate: int = 16000, filter_ms: float = 128.0,
                 mu: float = 0.25, eps: float = 1e-6):
        self.sr = sample_rate
        self.taps = max(64, int(sample_rate * filter_ms / 1000.0))
        self.w = np.zeros(self.taps, dtype=np.float32)
        self.mu = mu
        self.eps = eps
        self.ref_hist = np.zeros(max(0, self.taps - 1), dtype=np.float64)
        self.block = 256
        self.erle_ema_db: Optional[float] = None
        self.frames = 0

    def process(self, mic: np.ndarray, ref: np.ndarray) -> tuple[np.ndarray, float]:
        """Returnerer (renset mikrofonsignal, momentan ERLE i dB).

        Blokk-NLMS: vi bygger en matrise X der rad i er de siste `taps`
        referansesamplene foran sample i, og oppdaterer vektene med
        minste-kvadrats-losningen for hele blokken. Det gir samme resultat som
        sample-for-sample NLMS, men i ett numpy-kall.
        """
        mic = np.asarray(mic, dtype=np.float32)
        ref = np.asarray(ref, dtype=np.float32)
        n = min(len(mic), len(ref))
        if n == 0:
            return mic, 0.0
        out = np.empty(n, dtype=np.float32)
        erle_sum, erle_n = 0.0, 0
        for start in range(0, n, self.block):
            end = min(start + self.block, n)
            m = mic[start:end].astype(np.float64)
            r = ref[start:end].astype(np.float64)
            ext = np.concatenate([self.ref_hist, r])
            k = end - start
            if len(ext) < self.taps + k - 1:
                ext = np.concatenate([np.zeros(self.taps + k - 1 - len(ext)), ext])
            view = np.lib.stride_tricks.sliding_window_view(ext, self.taps)
            X = np.ascontiguousarray(view[:k][:, ::-1])
            y = X @ self.w
            e = m - y
            out[start:end] = e.astype(np.float32)
            self.last_y = y
            energy = float(np.sum(X * X)) / k + self.eps
            self.w += (self.mu / energy) * (X.T @ e)
            np.clip(self.w, -10.0, 10.0, out=self.w)
            self.ref_hist = ext[-(self.taps - 1):] if self.taps > 1 else np.zeros(0)
            mic_e = float(np.dot(m, m)) + 1e-9
            err_e = float(np.dot(e, e)) + 1e-9
            if mic_e > 1e-7:
                erle_sum += 10 * np.log10(mic_e / err_e)
                erle_n += 1
            self.frames += 1
        erle = erle_sum / erle_n if erle_n else 0.0
        if self.erle_ema_db is None:
            self.erle_ema_db = erle
        else:
            self.erle_ema_db = 0.9 * self.erle_ema_db + 0.1 * erle
        return out, erle

@dataclass
class DoubleTalkState:
    speaking: bool
    residual_db: float
    echo_db: float
    threshold_db: float


class DoubleTalkDetector:
    """Avgjor om residualen er brukerens stemme eller restekko.

    Relativ regel: sammenlign residualenergien med den estimerte ekkoenergien
    (filterets egen utgang). Nar residualen er mer enn `margin_db` over ekkoet,
    er det double-talk. Det er robustere enn a sammenligne mot et absolutt gulv,
    fordi det skalerer med hvor hoyt assistenten spiller.
    """

    def __init__(self, margin_db: float = 6.0, hangover_frames: int = 8,
                 echo_gate_db: float = -60.0, floor_db: float = -50.0):
        self.margin_db = margin_db
        self.hangover = hangover_frames
        self.echo_gate_db = echo_gate_db
        self.floor_db = floor_db
        self._count = 0

    def update(self, residual: np.ndarray, echo_estimate: np.ndarray) -> DoubleTalkState:
        res_db = 10 * np.log10(float(np.mean(np.asarray(residual, dtype=np.float64) ** 2)) + 1e-12)
        echo_db = 10 * np.log10(float(np.mean(np.asarray(echo_estimate, dtype=np.float64) ** 2)) + 1e-12)
        if echo_db > self.echo_gate_db:
            thr = echo_db + self.margin_db
        else:
            thr = self.floor_db
        if res_db > thr:
            self._count = self.hangover
        else:
            self._count = max(0, self._count - 1)
        return DoubleTalkState(self._count > 0, round(res_db, 1), round(echo_db, 1), round(thr, 1))

class NoiseSuppressor:
    """Streaming spektral stoydemper med estimert stoygulv (min-statistikk).

    Holder en intern buffer sa den kan kalles med vilkarlig blokkstorrelse uten
    a miste lyd mellom kall.
    """

    def __init__(self, n_fft: int = 512, hop: int = 256, over_subtraction: float = 1.2,
                 floor_gain: float = 0.2):
        self.n_fft = n_fft
        self.hop = hop
        self.window = np.hanning(n_fft).astype(np.float32)
        self.noise = np.ones(n_fft // 2 + 1, dtype=np.float32) * 1e-6
        self.os = over_subtraction
        self.floor = floor_gain
        self._inbuf = np.zeros(0, dtype=np.float32)
        self._outbuf = np.zeros(0, dtype=np.float32)

    def process(self, x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=np.float32)
        self._inbuf = np.concatenate([self._inbuf, x])
        produced = []
        while len(self._inbuf) >= self.n_fft:
            frame = self._inbuf[:self.n_fft]
            spec = np.fft.rfft(frame * self.window)
            mag = np.abs(spec) + 1e-9
            self.noise = np.minimum(self.noise * 1.003 + 1e-9, np.maximum(mag, 1e-9))
            gain = np.maximum(self.floor, 1.0 - self.os * self.noise / mag)
            cleaned = np.fft.irfft(spec * gain, n=self.n_fft).astype(np.float32)
            produced.append(cleaned * self.window)
            self._inbuf = self._inbuf[self.hop:]
        if not produced:
            return np.zeros(len(x), dtype=np.float32)
        full = np.concatenate([
            self._outbuf, np.zeros(self.n_fft, dtype=np.float32)]) if len(self._outbuf) else np.zeros(0, dtype=np.float32)
        # enkel overlapp-add: legg til i en akkumulator med riktig offset
        total_len = len(self._outbuf) + self.n_fft + (len(produced) - 1) * self.hop
        acc = np.zeros(total_len, dtype=np.float32)
        if len(self._outbuf):
            acc[:len(self._outbuf)] += self._outbuf
        for i, blk in enumerate(produced):
            off = len(self._outbuf) + i * self.hop
            acc[off:off + self.n_fft] += blk
        out = acc[:len(x)].copy()
        self._outbuf = acc[len(x):]
        return out

def simulate_echo(far_end: np.ndarray, sample_rate: int = 16000, delay_ms: float = 40.0,
                  gain: float = 0.35, rt60_ms: float = 120.0) -> np.ndarray:
    """Lager et syntetisk romekko for testing uten fysisk hoyttaler."""
    rng = np.random.default_rng(7)
    n_delay = int(sample_rate * delay_ms / 1000)
    n_tail = int(sample_rate * rt60_ms / 1000)
    rir = np.zeros(n_delay + n_tail, dtype=np.float32)
    rir[n_delay] = 1.0
    if n_tail > 1:
        rir[n_delay + 1:] = rng.normal(0, 0.12, n_tail - 1).astype(np.float32) * np.exp(
            -np.arange(n_tail - 1) / (0.35 * n_tail))
    echo = np.convolve(far_end, rir, mode="full")[: len(far_end)]
    peak = np.max(np.abs(echo)) + 1e-9
    return (gain * echo / peak).astype(np.float32)

class EchoSuppressor:
    """Kalibrert ekko-demping (ikke adaptiv kansellering).

    Vi vet noyaktig hva vi spiller av. Da kan vi kalibrere ekko-banen én gang
    (gain fra hoyttaler til mikrofon) og bruke den til a avgjore om mikrofonen
    horer assistenten eller brukeren. Enkelt, stabilt og forutsigbart - men det
    fjerner ikke ekkoet, det demper det, og det krever at kalibreringen er gyldig
    for rommet og volumet.

    Bruk:
        sup = EchoSuppressor()
        sup.calibrate(far_end, mic)          # én gang, nar bare assistenten snakker
        for hver blokk:
            clean, state = sup.process(mic_block, far_block)
    """

    def __init__(self, margin_db: float = 7.0, suppress_db: float = 30.0,
                 absolute_floor_db: float = -52.0):
        self.margin_db = margin_db
        self.suppress_db = suppress_db
        self.floor_db = absolute_floor_db
        self.gain = None
        self.far_env = 0.0
        self.hangover = 0
        self.hangover_frames = 6

    def calibrate(self, far: np.ndarray, mic: np.ndarray) -> float:
        f = float(np.sqrt(np.mean(np.asarray(far, dtype=np.float64) ** 2)) + 1e-12)
        m = float(np.sqrt(np.mean(np.asarray(mic, dtype=np.float64) ** 2)) + 1e-12)
        self.gain = m / f
        return self.gain

    def process(self, mic: np.ndarray, far: np.ndarray):
        mic = np.asarray(mic, dtype=np.float32)
        far = np.asarray(far, dtype=np.float32)
        n = min(len(mic), len(far))
        if n == 0:
            return mic, {"speaking": False, "residual_db": -120.0, "threshold_db": -120.0}
        m_db = 10 * np.log10(float(np.mean(mic[:n].astype(np.float64) ** 2)) + 1e-12)
        f_rms = float(np.sqrt(np.mean(far[:n].astype(np.float64) ** 2)) + 1e-12)
        # ekko-halen henger igjen etter at assistenten har sluttet a snakke:
        # bruk en langsomt avtagende konvolutt i stedet for momentanverdi
        self.far_env = max(f_rms, self.far_env * 0.93)
        echo_db = 20 * np.log10(max(self.gain or 0.0, 1e-9) * self.far_env + 1e-12)
        thr = max(echo_db + self.margin_db, self.floor_db)
        if m_db > thr:
            self.hangover = self.hangover_frames
            speaking = True
        else:
            self.hangover = max(0, self.hangover - 1)
            speaking = self.hangover > 0
        # demp ekkoet nar vi ikke har tale
        clean = mic if speaking else (mic * (10 ** (-self.suppress_db / 20.0)))
        return clean.astype(np.float32), {"speaking": speaking, "residual_db": round(m_db, 1),
                                          "threshold_db": round(thr, 1)}