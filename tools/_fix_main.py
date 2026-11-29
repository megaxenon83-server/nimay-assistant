"""Engangsskript: skriver main() i voice_server.py paa nytt, uten lose anforselstegn."""
from pathlib import Path

p = Path(r"C:\Prosjekter\nimay-assistant\nimay\voice_server.py")
lines = p.read_text(encoding="utf-8").splitlines()
start = next(i for i, l in enumerate(lines) if l.startswith("def main():"))

block = '''def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8088)
    ap.add_argument("--device", default=None)
    ap.add_argument("--preload", action="store_true")
    ap.add_argument("--pair-on-start", action="store_true",
                    help="vis paringskode og QR ved oppstart")
    args = ap.parse_args()

    import uvicorn
    store = VoiceStore()
    auth = Auth()
    pin = auth.ensure_bootstrap()
    if pin:
        print("[voice-server] FORSTE OPPSTART - eier-PIN: %s (lagres ikke i klartekst)" % pin,
              flush=True)
    tts = TtsService(args.device) if args.preload else None
    pair = Pairing()
    app = create_app(store, auth, tts, args.device, pair, args.port)
    print("[voice-server] %d stemmer, modell %s, modellversjon %s"
          % (len(store.list()), "lastet" if tts else "lastes ved forste kall", MODEL_VERSION),
          flush=True)

    if args.pair_on_start:
        info = pair.start(port=args.port, version="0.5.0")
        png = qr_png(info["payload"])
        out = VOICE_DIR / "pair.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(png)
        addrs = info["adresser"]
        print("", flush=True)
        print("  ==============================================", flush=True)
        print("   PARINGSKODE: %s" % info["kode"], flush=True)
        print("   gyldig i %d minutter" % (info["utloper_s"] // 60), flush=True)
        print("   QR-bilde:    %s" % out, flush=True)
        print("   LAN:         %s" % addrs.get("lan"), flush=True)
        print("   Tailscale:   %s" % addrs.get("tailscale"), flush=True)
        print("   MagicDNS:    %s" % addrs.get("magicdns"), flush=True)
        print("  ==============================================", flush=True)
        print("", flush=True)
        try:
            import os
            os.startfile(str(out))
        except Exception:
            pass

    uvicorn.run(app, host="0.0.0.0", port=args.port, log_level="warning")
'''.splitlines()

p.write_text("\n".join(lines[:start] + block) + "\n", encoding="utf-8")
print("main() skrevet paa nytt")
