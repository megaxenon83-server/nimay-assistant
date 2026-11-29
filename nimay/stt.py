"""Norsk talegjenkjenning med faster-whisper.

Kjorer pa CPU med int8, slik at skjermkortet er ledig til stemme og sprakmodell.
Modellen lastes forste gang den brukes og blir liggende, sa forste kall er
tregt (nedlasting) og resten raske.
"""
from __future__ import annotations

import os
import time
from typing import Any, Dict, Optional

DEFAULT_MODEL = os.environ.get("NIMAY_STT_MODEL", "NbAiLab/nb-whisper-small")


class SttError(RuntimeError):
    pass


class Stt:
    def __init__(self, modell: Optional[str] = None, device: str = "cpu",
                 compute_type: str = "int8"):
        self.modell = modell or DEFAULT_MODEL
        self.device = device
        self.compute_type = compute_type
        self._modell = None
        self.siste_feil = ""

    def lastet(self) -> bool:
        return self._modell is not None

    def _last(self):
        if self._modell is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:  # noqa: BLE001
                raise SttError("faster-whisper er ikke installert") from exc
            self._modell = WhisperModel(self.modell, device=self.device,
                                        compute_type=self.compute_type)
        return self._modell

    def status(self) -> Dict[str, Any]:
        return {"modell": self.modell, "lastet": self.lastet(),
                "device": self.device, "feil": self.siste_feil}

    def transcribe(self, wav: bytes) -> Dict[str, Any]:
        """Tar inn en WAV-fil og returnerer teksten."""
        if not wav or len(wav) < 44:
            raise SttError("tomt lydklipp")
        import tempfile

        start = time.time()
        sti = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as fh:
                fh.write(wav)
                sti = fh.name
            modell = self._last()
            segmenter, info = modell.transcribe(
                sti, language="no", beam_size=1, vad_filter=True,
                condition_on_previous_text=False,
            )
            tekst = " ".join(s.text.strip() for s in segmenter).strip()
            varighet = float(getattr(info, "duration", 0.0) or 0.0)
            return {
                "tekst": tekst,
                "lyd_s": round(varighet, 2),
                "sekunder": round(time.time() - start, 2),
            }
        except SttError:
            raise
        except Exception as exc:  # noqa: BLE001
            self.siste_feil = str(exc)
            raise SttError("kunne ikke tyde lyden: %s" % exc) from exc
        finally:
            if sti:
                try:
                    os.unlink(sti)
                except OSError:
                    pass
