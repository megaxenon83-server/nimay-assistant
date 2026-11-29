"""Lager samples/personas.html - sammenlign fire stemmepersonligheter side om side."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "samples" / "personas"

LINJER = [
    ("samtale", "Vanlig samtale"),
    ("humor", "Humor"),
    ("latter", "Latter"),
    ("empati", "Empati / rolig"),
    ("teknisk", "Teknisk forklaring"),
]


def main():
    data = json.loads((BASE / "results.json").read_text(encoding="utf-8"))
    asr = {}
    if (BASE / "asr.json").exists():
        for r in json.loads((BASE / "asr.json").read_text(encoding="utf-8"))["rader"]:
            asr[(r["persona"], r["linje"])] = r["wer"]

    personas = data["personas"]
    head = "".join("<th>%s<br><span class='sub'>%s</span></th>" % (p["persona"].replace("_", " "), p["norsk"])
                   for p in personas)
    rows = []
    for tag, label in LINJER:
        cells = []
        for p in personas:
            rel = "%s/%s.wav" % (p["persona"], tag)
            wer = asr.get((p["persona"], tag))
            weren = ("<span class='wer'>WER %d%%</span>" % round(100 * wer)) if wer is not None else ""
            cells.append("<td><audio controls preload='none' src='%s'></audio>%s</td>" % (rel, weren))
        rows.append("<tr><th>%s</th>%s</tr>" % (label, "".join(cells)))

    summary = []
    for p in personas:
        rtfs = [l["rtf"] for l in p["linjer"] if l["rtf"]]
        wers = [asr[(p["persona"], l["tag"])] for l in p["linjer"] if (p["persona"], l["tag"]) in asr]
        summary.append("<tr><td>%s</td><td>%s</td><td>%.2f</td><td>%s</td></tr>" % (
            p["persona"].replace("_", " "), p["norsk"],
            sum(rtfs) / len(rtfs) if rtfs else 0,
            ("%d %%" % round(100 * sum(wers) / len(wers))) if wers else "-"))

    html = """<!doctype html><html lang="no"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Nimay - stemmepersonligheter</title>
<style>
:root{--bg:#0b0b0d;--card:#141418;--line:#26262c;--txt:#ececf1;--dim:#a0a0ab;--acc:#c9a227}
body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}
header{padding:40px 32px 20px;border-bottom:1px solid var(--line)}
h1{margin:0 0 8px;font-size:25px;letter-spacing:-.02em}
.sub{color:var(--dim);font-size:12px;font-weight:400}
.wrap{padding:20px 32px 60px;overflow-x:auto}
table{border-collapse:collapse;min-width:900px;width:100%}
th,td{border-bottom:1px solid var(--line);padding:12px 10px;text-align:left;vertical-align:top}
thead th{position:sticky;top:0;background:var(--bg);color:var(--dim);font-size:13px}
audio{width:230px;display:block}
.wer{display:inline-block;margin-top:4px;font:11px ui-monospace,monospace;color:var(--dim)}
.note{margin:24px 32px;color:var(--dim);font-size:13px;max-width:900px}
</style></head><body>
<header><h1>Fire stemmepersonligheter</h1>
<div class="sub">Alle er laget med VoxCPM2 voice design - samme modell, ulik stemmebeskrivelse.
Samme fem replikker for hver. WER er malt med nb-whisper: hvor stor andel av ordene som ble riktig uttalt.</div></header>
<div class="wrap"><table><thead><tr><th>Replikk</th>__HEAD__</tr></thead><tbody>__ROWS__</tbody></table></div>
<div class="wrap"><table><thead><tr><th>Stemme</th><th>Beskrivelse</th><th>Snitt-RTF</th><th>Snitt-WER</th></tr></thead>
<tbody>__SUMMARY__</tbody></table></div>
<div class="note">Dette er forhandslagde filer, ikke sanntid. Latter-replikken er den viktigste testen:
hor det ut som latter, eller som en robot som leser ordet "haha"?</div>
</body></html>"""
    html = (html.replace("__HEAD__", head)
                .replace("__ROWS__", "".join(rows))
                .replace("__SUMMARY__", "".join(summary)))
    out = BASE / "index.html"
    out.write_text(html, encoding="utf-8")
    print("skrev", out)


if __name__ == "__main__":
    main()
