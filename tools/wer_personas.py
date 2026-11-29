"""WER for personlighetsprovene: sier stemmene faktisk replikkene riktig?"""
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINES = {
    "samtale": "Hei! S\u00e5 hyggelig at du ringer. Jeg sitter her med en kopp kaffe og lurer p\u00e5 hva dagen bringer.",
    "humor": "Du skal rydde hele garasjen i dag? Lykke til. Jeg gir deg tre kvarter f\u00f8r du st\u00e5r der med en skrutrekker og lurer p\u00e5 hvorfor du begynte.",
    "latter": "Haha, nei, det der hadde jeg virkelig ikke forventet! Du er helt umulig noen ganger.",
    "empati": "Du, jeg s\u00e5 at du ikke fikk sovet i natt. Det er helt greit \u00e5 ta det litt med ro i dag. Du trenger ikke gj\u00f8re alt samtidig.",
    "teknisk": "Jeg kj\u00f8rte en benchmark med llama.cpp over Vulkan og fikk atten tokens per sekund. Men KV-cachen spiste opp skjermkortminnet.",
}


def norm(s):
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"[^\wæøå\s]", " ", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip()


def lev(a, b):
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
    import soundfile as sf
    import torch
    import torchaudio
    from transformers import pipeline

    base = ROOT / "samples" / "personas"
    asr = pipeline("automatic-speech-recognition", model="NbAiLab/nb-whisper-large",
                   device=0 if torch.cuda.is_available() else -1, torch_dtype=torch.float16)
    rows = []
    for pdir in sorted(p for p in base.iterdir() if p.is_dir()):
        for wav in sorted(pdir.glob("*.wav")):
            tag = wav.stem
            ref = norm(LINES[tag])
            data, sr = sf.read(str(wav), dtype="float32")
            if sr != 16000:
                data = torchaudio.functional.resample(torch.from_numpy(data), sr, 16000).numpy()
            out = asr({"array": data, "sampling_rate": 16000},
                      generate_kwargs={"language": "no", "task": "transcribe"})
            hyp = norm(out["text"])
            w = lev(ref.split(), hyp.split()) / max(1, len(ref.split()))
            rows.append({"persona": pdir.name, "linje": tag, "wer": round(w, 3), "hyp": out["text"]})
            print("%-14s %-8s WER=%3.0f%%  %s" % (pdir.name, tag, 100 * w, out["text"][:90]), flush=True)
    n = len(rows)
    summ = {"n": n, "wer_snitt": round(sum(r["wer"] for r in rows) / n, 3),
            "best": min(rows, key=lambda r: r["wer"])["persona"] + "/" + min(rows, key=lambda r: r["wer"])["linje"],
            "verst": max(rows, key=lambda r: r["wer"])["persona"] + "/" + max(rows, key=lambda r: r["wer"])["linje"]}
    (base / "asr.json").write_text(json.dumps({"oppsummering": summ, "rader": rows}, ensure_ascii=False, indent=2),
                                   encoding="utf-8")
    print(json.dumps(summ, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    sys.exit(main())
