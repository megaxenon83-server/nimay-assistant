"""Nimay Fase 1 - objektiv forstaelighetsmaaling for TTS (nb-whisper via transformers).

Transkriberer genererte WAV-filer og regner WER/CER mot kildeteksten. Dette maler om
modellen faktisk sier de norske ordene - ikke om stemmen er behagelig.

Bruk:
  python tools/asr_wer.py --samples samples/voxcpm2
"""
import argparse
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"[^\wÃ¦Ã¸Ã¥\s]", " ", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip()


def levenshtein(a, b):
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", required=True)
    ap.add_argument("--corpus", default=str(ROOT / "demo" / "corpus-no.json"))
    ap.add_argument("--model", default="NbAiLab/nb-whisper-large")
    ap.add_argument("--device", default="cuda")
    args = ap.parse_args()

    import torch
    from transformers import pipeline

    corpus = {i["id"]: i for i in json.loads(Path(args.corpus).read_text(encoding="utf-8"))["setninger"]}
    sample_dir = Path(args.samples)

    t0 = time.perf_counter()
    asr = pipeline("automatic-speech-recognition", model=args.model,
                   device=0 if (args.device == "cuda" and torch.cuda.is_available()) else -1,
                   torch_dtype=torch.float16 if args.device == "cuda" else torch.float32)
    load_s = time.perf_counter() - t0

    rows = []
    for wav in sorted(sample_dir.glob("*.wav")):
        sid = wav.stem
        if sid not in corpus:
            continue
        t = time.perf_counter()
        import soundfile as sf
        import torchaudio
        data, sr_in = sf.read(str(wav), dtype="float32")
        if data.ndim > 1:
            data = data.mean(axis=1)
        if sr_in != 16000:
            data = torchaudio.functional.resample(torch.from_numpy(data), sr_in, 16000).numpy()
        out = asr({"array": data, "sampling_rate": 16000},
                  generate_kwargs={"language": "no", "task": "transcribe"})
        text = out["text"].strip()
        dt = time.perf_counter() - t
        ref = normalize(corpus[sid]["tekst"])
        hyp = normalize(text)
        w = levenshtein(ref.split(), hyp.split())
        c = levenshtein(ref.replace(" ", ""), hyp.replace(" ", ""))
        rows.append({"id": sid, "ref": corpus[sid]["tekst"], "hyp": text,
                     "wer": round(w / max(1, len(ref.split())), 4),
                     "cer": round(c / max(1, len(ref.replace(" ", ""))), 4),
                     "asr_s": round(dt, 2)})
        print("[%s] WER=%.0f%% CER=%.0f%%  %s" % (sid, 100 * rows[-1]["wer"], 100 * rows[-1]["cer"], text[:100]), flush=True)

    if not rows:
        print("[asr] ingen wav-filer matchet corpus", file=sys.stderr)
        return 1
    n = len(rows)
    summary = {"modell": args.model, "n": n,
               "wer_snitt": round(sum(r["wer"] for r in rows) / n, 4),
               "cer_snitt": round(sum(r["cer"] for r in rows) / n, 4),
               "lastetid_s": round(load_s, 2)}
    (sample_dir / "asr.json").write_text(json.dumps({"oppsummering": summary, "rader": rows},
                                                    ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

