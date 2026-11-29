"""Nimay Fase 1 - lager en lokal sammenligningsside for lydprovene.

Leser samples/<modell>/results.json (+ asr.json) og skriver samples/index.html.
Siden er kun researchverktoy - den ferdige appen skal vaere native Android.

Bruk: python tools/make_compare_page.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
CORPUS = json.loads((ROOT / "demo" / "corpus-no.json").read_text(encoding="utf-8"))

MODELLABEL = {
    "voxcpm2": "VoxCPM2 (Apache-2.0, 2B)",
    "voxcpm2-b580": "VoxCPM2 pa Arc B580",
    "zonos3": "ZONOS3-Mini (Apache-2.0, 100M aktive)",
    "chatterbox": "Chatterbox ML V3 (MIT, 500M)",
    "piper": "Piper talesyntese (MIT, CPU-baseline)",
}


def load_models():
    models = []
    for d in sorted(SAMPLES.iterdir()):
        if not d.is_dir():
            continue
        res = d / "results.json"
        if not res.exists():
            continue
        data = json.loads(res.read_text(encoding="utf-8"))
        asr = None
        if (d / "asr.json").exists():
            asr = json.loads((d / "asr.json").read_text(encoding="utf-8"))
        models.append({"key": d.name, "dir": d, "data": data, "asr": asr})
    return models


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def main():
    models = load_models()
    if not models:
        print("Fant ingen samples/<modell>/results.json - kjor en bench forst.")
        return 1

    rows = []
    for item in CORPUS["setninger"]:
        cells = []
        for m in models:
            wav = m["dir"] / (item["id"] + ".wav")
            if wav.exists():
                rel = wav.relative_to(SAMPLES).as_posix()
                cells.append(
                    '<td class="audio"><audio controls preload="none" src="%s"></audio>'
                    '<span class="meta">%s</span></td>'
                    % (rel, "" if not m["data"].get("setninger") else "")
                )
            else:
                cells.append('<td class="audio missing">–</td>')
        rows.append(
            "<tr><th><span class='sid'>%s</span><br><span class='scen'>%s</span>"
            "<p class='tekst'>%s</p></th>%s</tr>"
            % (esc(item["id"]), esc(item["scenario"]), esc(item["tekst"]), "".join(cells))
        )

    head = "".join("<th>%s</th>" % esc(MODELLABEL.get(m["key"], m["key"])) for m in models)

    summary_rows = []
    for m in models:
        d = m["data"]
        summ = d.get("oppsummering", {})
        asr = (m["asr"] or {}).get("oppsummering", {})
        summary_rows.append(
            "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (
                esc(MODELLABEL.get(m["key"], m["key"])),
                ("%.2f s" % d["lastetid_s"]) if d.get("lastetid_s") else "–",
                ("%.2f" % summ["rtf_median"]) if summ.get("rtf_median") else "–",
                ("%.2f GB" % summ["peak_gb_max"]) if summ.get("peak_gb_max") else "–",
                ("%.2f s" % summ["gen_median_s"]) if summ.get("gen_median_s") else "–",
                ("%.1f %%" % (100 * asr["wer_snitt"])) if asr.get("wer_snitt") is not None else "ikke malt",
            )
        )

    html = """<!doctype html>
<html lang="no"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nimay - stemmesammenligning (Fase 1)</title>
<style>
:root{{--bg:#0b0b0d;--card:#141418;--line:#26262c;--txt:#ececf1;--dim:#a0a0ab;--acc:#c9a227}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--txt);font:15px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}}
header{{padding:40px 32px 24px;border-bottom:1px solid var(--line)}}
h1{{margin:0 0 8px;font-size:26px;font-weight:650;letter-spacing:-.02em}}
.sub{{color:var(--dim);max-width:760px}}
.wrap{{padding:24px 32px 64px;overflow-x:auto}}
table{{border-collapse:collapse;width:100%;min-width:900px}}
th,td{{border-bottom:1px solid var(--line);padding:12px 10px;vertical-align:top;text-align:left}}
thead th{{position:sticky;top:0;background:var(--bg);font-size:13px;color:var(--dim);font-weight:600}}
th{{font-weight:500;width:340px}}
.sid{{font:12px ui-monospace,monospace;color:var(--acc)}}
.scen{{color:var(--dim);font-size:12px}}
.tekst{{margin:8px 0 0;color:var(--txt);font-size:14px}}
.audio audio{{width:260px;display:block}}
.missing{{color:#555}}
.summary td{{font:13px ui-monospace,monospace}}
.note{{margin:24px 32px;padding:16px 18px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--dim);font-size:13px;max-width:900px}}
h2{{margin:32px 32px 8px;font-size:18px}}
</style></head><body>
<header>
<h1>Nimay - norske lydprover, Fase 1</h1>
<div class="sub">Samme 15 norske setninger kjort gjennom hver modell. Lytt og sammenlign.
Kolonnen «WER» er en objektiv forstaaelighetsmaaling: lyden er transkribert med
nb-whisper og sammenlignet ord for ord med kildeteksten. Lav WER = modellen sier ordene riktig.
WER sier ingenting om stemmen er behagelig - det er det orene dine som avgjor.</div>
</header>
<h2>Samletabell</h2>
<div class="wrap"><table class="summary">
<thead><tr><th>Modell</th><th>Kaldslast</th><th>RTF (median)</th><th>Topp VRAM</th><th>Median generering</th><th>WER (nb-whisper)</th></tr></thead>
<tbody>{summary}</tbody></table></div>
<h2>Hver setning</h2>
<div class="wrap"><table>
<thead><tr><th>Setning</th>{head}</tr></thead>
<tbody>{rows}</tbody></table></div>
<div class="note">Forbehold: lydprovene er generert offline (forhaandsgenerert), ikke fra en sanntidssamtale.
Modellene er kjort med standardparametere. Tallene er fra denne maskinen og denne kjoringen, ikke fra utviklerens dokumentasjon.</div>
</body></html>
""".format(summary="".join(summary_rows), head=head, rows="".join(rows))
    out = SAMPLES / "index.html"
    out.write_text(html, encoding="utf-8")
    print("skrev", out, "med", len(models), "modeller")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
