"""Engangsskript: reparerer voice_server.py etter en mislykket strenginnsetting."""
from pathlib import Path

p = Path(r"C:\Prosjekter\nimay-assistant\nimay\voice_server.py")
lines = p.read_text(encoding="utf-8").splitlines()

start = next(i for i, l in enumerate(lines) if l.lstrip().startswith("'    # ---------- QR-paring"))
end = next(i for i, l in enumerate(lines) if l.lstrip().startswith("'    @app.get(\"/api/me\")"))

block = '''    # ---------- QR-paring ----------
    @app.post("/api/pair/start")
    def pair_start(s=Depends(session)):
        if not auth.can_manage_accounts(s):
            raise HTTPException(403, "bare eier kan pare nye enheter")
        p = pair.start(port=port, version="0.5.0")
        return {"kode": p["kode"], "utloper_s": p["utloper_s"], "adresser": p["adresser"],
                "payload": p["payload"], "uri": pairing_uri(p["payload"]),
                "qr_png_base64": b64encode(qr_png(p["payload"])).decode("ascii")}

    @app.get("/api/pair/qr/{code}.png")
    def pair_qr(code: str):
        p = pair.sessions.get(code)
        if p is None:
            raise HTTPException(404, "ukjent paringskode")
        return Response(content=qr_png({"v": 1, "app": "nimay", "version": "0.5.0",
                                        "port": port, "code": code,
                                        "hosts": local_addresses(), "utloper": int(p.utloper)}),
                        media_type="image/png")

    @app.post("/api/pair/claim")
    def pair_claim(body: PairClaimIn):
        """Telefonen bytter engangskoden mot et token. Ingen PIN over nettverket."""
        s = pair.claim(body.code.strip().upper(), body.enhet, "enhet")
        if s is None:
            raise HTTPException(400, "ugyldig, brukt eller utlopt kode")
        navn = "enhet_" + (body.enhet or "telefon").strip().lower().replace(" ", "_")[:24]
        if navn in auth.accounts:
            navn = navn + "_" + secrets.token_hex(2)
        auth.add_account(navn, secrets.token_hex(8), "member")
        tok = secrets.token_urlsafe(32)
        auth.sessions[_hash(tok)] = Session(token_hash=_hash(tok), navn=navn, rolle="member",
                                            opprettet=time.time(),
                                            utloper=time.time() + 400 * 24 * 3600)
        auth.save()
        return {"token": tok, "navn": navn, "rolle": "member", "enhet": body.enhet}

    @app.get("/api/me")'''.splitlines()

new = lines[:start] + block + lines[end + 1:]
p.write_text("\n".join(new) + "\n", encoding="utf-8")
print("reparert: fjernet", end - start, "linjer, satte inn", len(block))
