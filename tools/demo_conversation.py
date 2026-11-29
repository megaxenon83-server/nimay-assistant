"""Nimay Fase 1 - lokal samtaledemonstrasjon (hybridarkitektur).

Kjeden er: (valgfri) tale -> nb-whisper -> lokal LLM (Ollama) -> norsk TTS -> lyd.
Den maaler hver fase og skriver en latensrapport. Den demonstrerer ogsaa avbrytelse:
en «barge-in» simuleres ved at avspillingen stoppes midt i assistentens svar.

Dette er en DEMO for forskning og godkjenning - ikke produktappen.

Eksempler:
  python tools/demo_conversation.py --text "Hei! Kan du lage en handleliste for tacokveld?"
  python tools/demo_conversation.py --text "..." --tts voxcpm --barge-in 2.5
  python tools/demo_conversation.py --wav samples/piper/no01_hverdag.wav
"""
import argparse
import json
import re
import time
from pathlib import Path

import numpy as np
import requests
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent

SYSTEM = (
    "Du er Nimay, en norsk, varm og levende personlig assistent for en familie. "
    "Du snakker naturlig norsk bokmål, korte setninger, uten markdown og uten "
    "punktlister med mindre det er helt nodvendig - svaret ditt skal kunne leses hoyt. "
    "Du kan tulle litt, men ikke konstant. Du er konkret og praktisk. "
    "Hvis du ikke vet noe, sier du det."
)


def ollama_chat(model, messages, host="http://127.0.0.1:11434", timeout=180):
    """Strommer tokens fra Ollama og returnerer (tekst, tid_til_forste_token, total_tid)."""
    t0 = time.perf_counter()
    ttft = None
    parts = []
    with requests.post(host + "/api/chat",
                       json={"model": model, "messages": messages, "stream": True,
                             "options": {"num_ctx": 4096, "temperature": 0.7}},
                       stream=True, timeout=timeout) as r:
        r.raise_for_status()
        for line in r.iter_lines(decode_unicode=True):
            if not line:
                continue
            chunk = json.loads(line)
            piece = chunk.get("message", {}).get("content", "")
            if piece:
                if ttft is None:
                    ttft = time.perf_counter() - t0
                parts.append(piece)
            if chunk.get("done"):
                break
    return "".join(parts), ttft or 0.0, time.perf_counter() - t0


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p for p in parts if p.strip()]


class PiperTTS:
    name = "piper"

    def __init__(self):
        from huggingface_hub import hf_hub_download
        from piper import PiperVoice
        folder = "no/no_NO/talesyntese/medium"
        name = "no_NO-talesyntese-medium"
        onnx = hf_hub_download("rhasspy/piper-voices", f"{folder}/{name}.onnx")
        hf_hub_download("rhasspy/piper-voices", f"{folder}/{name}.onnx.json")
        self.voice = PiperVoice.load(onnx)
        self.sr = self.voice.config.sample_rate

    def synth(self, text):
        import wave
        import tempfile
        import os
        fd, path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        with wave.open(path, "wb") as wf:
            self.voice.synthesize_wav(text, wf)
        data, sr = sf.read(path)
        os.unlink(path)
        return np.asarray(data, dtype=np.float32).squeeze(), sr


class VoxCPMTTS:
    name = "voxcpm2"

    def __init__(self):
        from voxcpm import VoxCPM
        self.model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)
        self.sr = int(self.model.tts_model.sample_rate)

    def synth(self, text):
        wav = self.model.generate(text=text, cfg_value=2.0, inference_timesteps=10,
                                  max_len=1024, retry_badcase=False)
        return np.asarray(wav, dtype=np.float32).squeeze(), self.sr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", default="Hei! Kan du lage en kort handleliste for tacokveld til fire personer?")
    ap.add_argument("--wav", default="", help="bruk tale som input (STT forst)")
    ap.add_argument("--llm-model", default="gpt-oss:20b")
    ap.add_argument("--tts", default="piper", choices=["piper", "voxcpm"])
    ap.add_argument("--barge-in", type=float, default=0.0,
                    help="simuler avbrytelse etter N sekunder av assistentens svar")
    ap.add_argument("--out", default=str(ROOT / "demo" / "out"))
    ap.add_argument("--asr-model", default="NbAiLab/nb-whisper-large")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    lat = {}

    user_text = args.text
    if args.wav:
        from faster_whisper import WhisperModel
        from huggingface_hub import snapshot_download
        local = ROOT / ".cache" / "faster-whisper" / args.asr_model.replace("/", "__") / "ct2"
        if not (local / "model.bin").exists():
            snapshot_download(args.asr_model, allow_patterns=["ct2/*"], local_dir=str(local.parent))
        t = time.perf_counter()
        asr = WhisperModel(str(local), device="cuda", compute_type="float16")
        segs, _ = asr.transcribe(args.wav, language="no", beam_size=5)
        user_text = " ".join(s.text.strip() for s in segs).strip()
        lat["stt_s"] = round(time.perf_counter() - t, 3)
        print("[STT] %s  (%.2f s)" % (user_text, lat["stt_s"]), flush=True)

    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": user_text}]
    reply, ttft, llm_total = ollama_chat(args.llm_model, messages)
    lat["llm_ttft_s"] = round(ttft, 3)
    lat["llm_total_s"] = round(llm_total, 3)
    print("[LLM] %s" % reply, flush=True)
    print("[LLM] forste token %.2f s, totalt %.2f s" % (ttft, llm_total), flush=True)

    t0 = time.perf_counter()
    tts = PiperTTS() if args.tts == "piper" else VoxCPMTTS()
    lat["tts_load_s"] = round(time.perf_counter() - t0, 3)

    chunks = []
    ttfa = None
    spoken_s = 0.0
    barge_at = args.barge_in if args.barge_in > 0 else None
    interrupted = False
    t_start = time.perf_counter()
    for s in split_sentences(reply):
        if barge_at is not None and spoken_s >= barge_at:
            interrupted = True
            print("[BARGE-IN] bruker avbryter etter %.2f s - generering stopper" % spoken_s, flush=True)
            break
        t = time.perf_counter()
        wav, sr = tts.synth(s)
        if ttfa is None:
            ttfa = time.perf_counter() - t_start
        chunks.append(wav)
        dur = len(wav) / sr
        if barge_at is not None and spoken_s + dur > barge_at:
            # kutt avspillingen midt i setningen
            cut = int((barge_at - spoken_s) * sr)
            chunks[-1] = wav[:cut]
            spoken_s = barge_at
            interrupted = True
            print("[BARGE-IN] avspilling kuttet etter %.2f s" % spoken_s, flush=True)
            break
        spoken_s += dur
        print("  [TTS] %5.2f s lyd pa %5.2f s: %s" % (dur, time.perf_counter() - t, s[:70]), flush=True)

    lat["tts_ttfa_s"] = round(ttfa or 0, 3)
    lat["tts_total_s"] = round(time.perf_counter() - t_start, 3)
    lat["svar_lyd_s"] = round(spoken_s, 2)
    lat["avbrutt"] = interrupted

    audio = np.concatenate(chunks) if chunks else np.zeros(1, dtype=np.float32)
    sr = tts.sr
    wav_path = out / "svar.wav"
    sf.write(wav_path, audio, sr)

    total = (lat.get("stt_s", 0) + lat["llm_ttft_s"] + lat["tts_ttfa_s"])
    lat["tid_til_forste_horbare_svar_s"] = round(total, 3)
    lat["modell_llm"] = args.llm_model
    lat["modell_tts"] = args.tts
    (out / "latens.json").write_text(json.dumps(
        {"bruker": user_text, "svar": reply, "latens": lat}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== LATENS ===", flush=True)
    for k, v in lat.items():
        print("  %-32s %s" % (k, v), flush=True)
    print("lagret:", wav_path, flush=True)


if __name__ == "__main__":
    main()
