"""Lager samples/voices/index.html - statisk side med de ti stemmene (fungerer uten tjener)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "samples" / "voices"


def main():
    data = json.loads((BASE / "results.json").read_text(encoding="utf-8"))
    cards = []
    for v in data:
        rtfs = [l["rtf"] for l in v["linjer"] if l["rtf"]]
        avg = sum(rtfs) / len(rtfs) if rtfs else 0
        cards.append("""
    <div class="voice">
      <h3>{navn}</h3>
      <div class="meta">{kjonn} · {alder} · {personlighet}</div>
      <div class="desc">{beskrivelse}</div>
      <audio controls preload="none" src="{id}/demo.wav"></audio>
      <div class="sub">Tre demoer i én fil · snitt-RTF {rtf:.2f}</div>
      <div class="demoer">
        <a href="{id}/samtale.wav">samtale</a> · <a href="{id}/humor.wav">humor</a> · <a href="{id}/folelse.wav">empati</a>
      </div>
    </div>""".format(navn=v["navn"], kjonn=v["kjonn"], alder=v["alder"], personlighet=v["personlighet"],
                     beskrivelse=v.get("beskrivelse", ""), id=v["id"], rtf=avg))

    html = """<!doctype html><html lang="no"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Nimay - ti norske stemmer</title>
<style>
:root{--bg:#0b0b0d;--card:#141418;--line:#26262c;--txt:#ececf1;--dim:#a0a0ab;--acc:#c9a227}
body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}
header{padding:36px 30px 20px;border-bottom:1px solid var(--line)}
h1{margin:0 0 8px;font-size:25px;letter-spacing:-.02em}
.sub{color:var(--dim);font-size:13px;max-width:760px}
.wrap{padding:22px 30px 70px;display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:14px}
.voice{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px}
.voice h3{margin:0 0 3px;font-size:16px;font-weight:600}
.meta{color:var(--acc);font-size:12px;margin-bottom:8px}
.desc{color:var(--dim);font-size:12px;line-height:1.45;min-height:30px;margin-bottom:10px}
audio{width:100%;height:34px}
.sub{color:var(--dim);font-size:11px;margin-top:6px}
.demoer{font-size:12px;margin-top:6px}
a{color:var(--dim)}
</style></head><body>
<header><h1>Ti norske stemmer</h1>
<div class="sub">Laget med VoxCPM2 voice design. Hver stemme er en beskrivelse, ikke en lydfil – den kan gjenskapes
identisk senere, og tar nesten ingen plass. Lytt og velg hvilke som skal være familiens. RTF ~1,1 betyr at
stemmen genereres omtrent like fort som den snakkes.</div></header>
<div class="wrap">__CARDS__</div>
</body></html>"""
    out = BASE / "index.html"
    out.write_text(html.replace("__CARDS__", "".join(cards)), encoding="utf-8")
    print("skrev", out, "med", len(data), "stemmer")


if __name__ == "__main__":
    main()
