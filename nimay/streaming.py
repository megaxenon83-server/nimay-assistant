"""Nimay - strommende talesyntese for sanntid og API.

Forskjellen fra `synthesize()`:
  * `synthesize()` venter til hele teksten er ferdig og returnerer én array.
  * `stream_synthesize()` gir lydbiter mens de genereres, slik at avspilling (og
    Android) kan starte forste setning for andre er ferdig.

Hver bit er merket med om den er forste bit i en setning, slik at avspilleren
kan sette inn en naturlig pause uten a legge pause midt i et ord.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Iterator, Optional

import numpy as np

from .tts import (Engine, SegmentResult, estimate_audio_seconds, split_sentences,
                  token_budget, _looks_bad)


@dataclass
class AudioChunk:
    audio: np.ndarray
    sample_rate: int
    sentence_id: int
    is_first_in_sentence: bool
    is_last_in_sentence: bool
    generated_at: float
    engine: str


def stream_synthesize(engine: Engine, text: str, *, segment_timeout: float = 25.0,
                      max_retries: int = 1, fallback: Optional[Engine] = None,
                      gap_ms: int = 60) -> Iterator[AudioChunk]:
    """Gir lydbiter fortlopende, setning for setning."""
    segments = split_sentences(text)
    for sid, seg in enumerate(segments):
        budget = token_budget(seg)
        expected = estimate_audio_seconds(seg)
        produced = False

        for attempt in range(max_retries + 1):
            seed = 1000 + attempt * 17
            state = {"first": True, "last_ts": 0.0, "total": 0.0}
            stop = threading.Event()
            box: dict = {}

            def pump():
                try:
                    for chunk in engine._raw_stream(seg, budget, seed):
                        if stop.is_set():
                            return
                        arr = np.asarray(chunk, dtype=np.float32).squeeze()
                        if not arr.size:
                            continue
                        box.setdefault("chunks", []).append(arr)
                        state["total"] += len(arr)
                except Exception as exc:  # noqa: BLE001
                    box["error"] = exc

            th = threading.Thread(target=pump, daemon=True)
            th.start()

            # gi bitene videre mens de kommer
            sent = 0
            t0 = time.perf_counter()
            while th.is_alive() or len(box.get("chunks", [])) > sent:
                chunks = box.get("chunks", [])
                while sent < len(chunks):
                    arr = chunks[sent]
                    yield AudioChunk(audio=arr, sample_rate=engine.sample_rate, sentence_id=sid,
                                     is_first_in_sentence=(sent == 0),
                                     is_last_in_sentence=False,
                                     generated_at=time.perf_counter(), engine=engine.name)
                    sent += 1
                if time.perf_counter() - t0 > segment_timeout:
                    stop.set()
                    break
                time.sleep(0.005)
            produced = sent > 0
            audio_all = np.concatenate(box.get("chunks", [])) if box.get("chunks") else np.zeros(1, np.float32)
            ok, _reason = _looks_bad(audio_all, engine.sample_rate, expected)
            if produced and ok:
                yield AudioChunk(audio=np.zeros(int(gap_ms / 1000 * engine.sample_rate), dtype=np.float32),
                                 sample_rate=engine.sample_rate, sentence_id=sid,
                                 is_first_in_sentence=False, is_last_in_sentence=True,
                                 generated_at=time.perf_counter(), engine=engine.name)
                break
            if fallback is not None and attempt == max_retries:
                arr = fallback._raw(seg, 0, None)
                if len(arr):
                    yield AudioChunk(audio=np.asarray(arr, dtype=np.float32).squeeze(),
                                     sample_rate=fallback.sample_rate, sentence_id=sid,
                                     is_first_in_sentence=True, is_last_in_sentence=True,
                                     generated_at=time.perf_counter(), engine=fallback.name)
                break
