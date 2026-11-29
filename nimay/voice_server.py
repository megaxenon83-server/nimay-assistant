"""Nimay Voice Studio - lokal stemmetjener (fase 2).

Nytt i denne versjonen:
  * Autentisering med PIN -> token, og isolasjon per familiemedlem.
  * Strommende talesyntese: /api/speak/stream gir PCM-biter mens de genereres,
    slik at Android kan spille av umiddelbart i stedet for a vente pa en WAV.
  * Stemmeprofiler lagres med referanselyd, beskrivelse, seed og modellversjon.
  * /api/voices/{id}/verify sammenligner en ny generering mot referansen og
    maler om stemmeidentiteten er beholdt (etter omstart eller modellbytte).

Kjor: python -m nimay.voice_server --port 8088 --preload
"""
from __future__ import annotations

import argparse
import secrets
import io
import json
import time
from pathlib import Path
from typing import Optional

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT / "samples" / "voices"
VOICE_DIR = ROOT / "voices"
MODEL_VERSION = "openbmb/VoxCPM2@7936080b-bf16"

from .auth import Auth  # noqa: E402
from base64 import b64encode  # noqa: E402

from .auth import Session, _hash  # noqa: E402
from .brain import Brain, BrainError  # noqa: E402
from .family import Family  # noqa: E402
from .pairing import Pairing, local_addresses, pairing_uri, qr_png  # noqa: E402
from .stt import Stt, SttError  # noqa: E402
from .schemas import AccountIn, ChatIn, HandlelisteIn, LoginIn, PairClaimIn, PreviewIn, SpeakIn, VoiceIn  # noqa: E402
from .tts import VoxCPMEngine, split_sentences, token_budget  # noqa: E402
from .voices import VoiceProfile, VoiceStore  # noqa: E402


class TtsService:
    def __init__(self, device: Optional[str] = None):
        t0 = time.perf_counter()
        self.engine = VoxCPMEngine(device)
        self.sr = self.engine.sample_rate
        self.load_s = time.perf_counter() - t0
        self.calls = 0
        self.last_call = 0.0
        self.total_audio_s = 0.0
        self.total_gen_s = 0.0
        self.engine._raw("Hei.", 24, 1000)

    def iter_pcm(self, text: str, profile: VoiceProfile, gap_ms: int = 60):
        """Gir int16 PCM-biter fortlopende mens de genereres."""
        import torch
        segments = split_sentences(text)
        t_start = time.perf_counter()
        first = None
        for i, seg in enumerate(segments):
            budget = token_budget(seg)
            torch.manual_seed(profile.seed)
            for chunk in self.engine._raw_stream(profile.beskrivelse + " " + seg, budget, profile.seed):
                arr = np.asarray(chunk, dtype=np.float32).squeeze()
                if not arr.size:
                    continue
                if first is None:
                    first = time.perf_counter()
                self.total_audio_s += len(arr) / self.sr
                yield (arr * 32767.0).astype("<i2").tobytes()
            gap = np.zeros(int(gap_ms / 1000 * self.sr), dtype=np.float32)
            self.total_audio_s += len(gap) / self.sr
            yield (gap * 32767.0).astype("<i2").tobytes()
        self.total_gen_s += time.perf_counter() - t_start
        self.calls += 1
        self.last_call = time.time()

    def speak(self, text: str, profile: VoiceProfile) -> tuple[np.ndarray, dict]:
        import torch
        t0 = time.perf_counter()
        parts, meta = [], []
        for seg in split_sentences(text)[:40]:
            budget = token_budget(seg)
            torch.manual_seed(profile.seed)
            t = time.perf_counter()
            wav = self.engine._raw(profile.beskrivelse + " " + seg, budget, profile.seed)
            dt = time.perf_counter() - t
            wav = np.asarray(wav, dtype=np.float32).squeeze()
            if len(wav):
                parts.append(wav)
                parts.append(np.zeros(int(0.06 * self.sr), dtype=np.float32))
            meta.append({"tekst": seg[:60], "gen_s": round(dt, 2), "audio_s": round(len(wav) / self.sr, 2)})
        audio = np.concatenate(parts[:-1]) if parts else np.zeros(1, dtype=np.float32)
        total = time.perf_counter() - t0
        self.calls += 1
        self.last_call = time.time()
        return audio, {"gen_s": round(total, 2), "audio_s": round(len(audio) / self.sr, 2),
                       "rtf": round(total / max(len(audio) / self.sr, 1e-6), 3), "segmenter": meta}


def _wav_bytes(audio: np.ndarray, sr: int) -> bytes:
    import soundfile as sf
    buf = io.BytesIO()
    sf.write(buf, audio, sr, format="WAV")
    return buf.getvalue()


def _mfcc_vector(path: Path) -> np.ndarray:
    import librosa
    x, sr = librosa.load(str(path), sr=16000, mono=True)
    m = librosa.feature.mfcc(y=x, sr=sr, n_mfcc=20)
    v = np.concatenate([m.mean(axis=1), m.std(axis=1)])
    return v / (np.linalg.norm(v) + 1e-9)


def _logg_tur(rad: dict) -> None:
    """Skriver en linje per samtale til data/turns.jsonl (roteres ved 2 MB)."""
    try:
        import datetime
        mappe = ROOT / "data"
        mappe.mkdir(parents=True, exist_ok=True)
        sti = mappe / "turns.jsonl"
        if sti.exists() and sti.stat().st_size > 2 * 1024 * 1024:
            (mappe / "turns.1.jsonl").write_bytes(sti.read_bytes())
            sti.unlink()
        rad = dict(rad)
        rad["tid"] = datetime.datetime.now().isoformat(timespec="seconds")
        with open(sti, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rad, ensure_ascii=False) + "\n")
    except Exception:
        pass


def create_app(store: VoiceStore, auth: Auth, tts: Optional[TtsService] = None,
               device: Optional[str] = None, pairing: Optional[Pairing] = None,
               port: int = 8088):
    from fastapi import Body, Depends, FastAPI, Header, HTTPException
    from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse

    app = FastAPI(title="Nimay Voice Studio", version="0.5.0")
    service = tts
    pair = pairing or Pairing()
    fam = Family()
    brain = Brain(family=fam)
    stt = Stt()

    def svc() -> TtsService:
        nonlocal service
        if service is None:
            service = TtsService(device)
        return service

    def session(authorization: Optional[str] = Header(None)):
        token = None
        if authorization and authorization.lower().startswith("bearer "):
            token = authorization[7:].strip()
        s = auth.who(token)
        if s is None:
            raise HTTPException(401, "ugyldig eller utlopt token")
        return s

    # ---------- auth ----------
    @app.post("/api/login")
    def login(body: LoginIn):
        token = auth.login(body.navn, body.pin)
        if token is None:
            raise HTTPException(401, "feil navn eller PIN")
        s = auth.who(token)
        return {"token": token, "navn": s.navn, "rolle": s.rolle}

    @app.post("/api/accounts")
    def create_account(body: AccountIn, s=Depends(session)):
        if not auth.can_manage_accounts(s):
            raise HTTPException(403, "bare eier kan lage kontoer")
        if body.navn in auth.accounts:
            raise HTTPException(400, "kontoen finnes")
        auth.add_account(body.navn, body.pin, body.rolle)
        return {"navn": body.navn, "rolle": body.rolle}

    @app.get("/api/accounts")
    def list_accounts(s=Depends(session)):
        if not auth.can_manage_accounts(s):
            raise HTTPException(403, "bare eier kan se kontoer")
        return [{"navn": a.navn, "rolle": a.rolle} for a in auth.accounts.values()]

    # ---------- QR-paring ----------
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

    @app.get("/api/me")
    def me(s=Depends(session)):
        return {"navn": s.navn, "rolle": s.rolle, "utloper": s.utloper}

    # ---------- helse ----------
    @app.get("/api/health")
    def health():
        info = {"status": "ok", "modell_lastet": service is not None,
                "oppstart_s": round(service.load_s, 1) if service else None,
                "kall": service.calls if service else 0, "sample_rate": service.sr if service else None,
                "modellversjon": MODEL_VERSION,
                "rtf_snitt": (round(service.total_gen_s / service.total_audio_s, 3)
                              if service and service.total_audio_s else None)}
        return info

    # ---------- stemmer ----------
    @app.get("/api/voices")
    def list_voices(s=Depends(session)):
        out = []
        for p in store.list():
            if not auth.can_see(s, p.eier):
                continue
            out.append({"id": p.id, "navn": p.navn, "beskrivelse": p.beskrivelse, "norsk": p.norsk,
                        "kjonn": p.kjonn, "alder": p.alder, "personlighet": p.personlighet,
                        "eier": p.eier, "innebygd": p.innebygd, "seed": p.seed,
                        "modellversjon": getattr(p, "modellversjon", MODEL_VERSION),
                        "demo": "/api/voices/%s/demo" % p.id})
        return JSONResponse(out)

    @app.post("/api/voices")
    def create_voice(v: VoiceIn, s=Depends(session)):
        eier = v.eier or s.navn
        if eier != s.navn and s.rolle != "admin":
            raise HTTPException(403, "kan bare lage profiler til deg selv")
        p = store.create(v.navn, v.beskrivelse, v.norsk, eier, v.kjonn, v.alder, v.personlighet, v.seed)
        p.modellversjon = MODEL_VERSION
        store.save()
        # lag referanselyd for identitetsverifisering senere
        try:
            audio, _ = svc().speak("Hei! Dette er stemmen min. Jeg heter Nimay.", p)
            ref_dir = VOICE_DIR / p.id
            ref_dir.mkdir(parents=True, exist_ok=True)
            import soundfile as sf
            sf.write(ref_dir / "reference.wav", audio, svc().sr)
        except Exception as exc:  # noqa: BLE001
            return {"id": p.id, "navn": p.navn, "advarsel": "referanselyd feilet: %s" % exc}
        return {"id": p.id, "navn": p.navn, "modellversjon": MODEL_VERSION}

    @app.delete("/api/voices/{vid}")
    def delete_voice(vid: str, s=Depends(session)):
        p = store.get(vid)
        if p is None or p.innebygd:
            raise HTTPException(400, "ukjent eller innebygd stemme")
        if not auth.can_modify(s, p.eier):
            raise HTTPException(403, "ikke din profil")
        store.delete(vid)
        return {"deleted": vid}

    # ---------- hjernen ----------
    @app.get("/api/brain")
    def brain_status(s=Depends(session)):
        st = brain.status()
        st["familie"] = {
            "handleliste": fam.handleliste(),
            "ferdige": fam.ferdige(),
            "paaminnelser": fam.paaminnelser()[-10:],
            "minner": [m["tekst"] for m in fam.minner(10)],
        }
        return st

    @app.get("/api/stt")
    def stt_status(s=Depends(session)):
        return stt.status()

    @app.post("/api/stt")
    def stt_transcribe(lyd: bytes = Body(...), s=Depends(session)):
        # Synkron rute: FastAPI kjorer den i en traad, slik at en treg
        # transkribering ikke blokkerer resten av tjeneren.
        if not lyd:
            raise HTTPException(400, "tom lyd")
        try:
            return stt.transcribe(lyd)
        except SttError as exc:
            raise HTTPException(503, str(exc)) from exc

    @app.post("/api/chat")
    def chat(body: ChatIn, s=Depends(session)):
        tekst = (body.tekst or "").strip()
        if not tekst:
            raise HTTPException(400, "tom melding")
        start = time.time()
        try:
            ut = brain.svar(tekst, body.historikk)
        except BrainError as exc:
            _logg_tur({"bruker": tekst, "svar": None, "verktoy": [], "feil": str(exc)})
            raise HTTPException(503, str(exc)) from exc
        _logg_tur({
            "bruker": tekst,
            "svar": ut.get("svar"),
            "verktoy": ut.get("verktoy") or [],
            "llm_ms": int((ut.get("sekunder") or 0) * 1000),
            "totalt_ms": int((time.time() - start) * 1000),
            "feil": None,
        })
        if getattr(brain, "siste_handling", None):
            ut["handling"] = brain.siste_handling
            brain.siste_handling = None
        if body.stemme and body.voice_id:
            p = store.get(body.voice_id)
            if p is not None:
                try:
                    audio, _meta = svc().speak(ut["svar"], p)
                    ut["wav_b64"] = b64encode(_wav_bytes(audio, svc().sr)).decode("ascii")
                except Exception as exc:  # noqa: BLE001
                    ut["stemmefeil"] = str(exc)
        return ut

    @app.post("/api/chat/stream")
    def chat_stream(body: ChatIn, s=Depends(session)):
        tekst = (body.tekst or "").strip()
        if not tekst:
            raise HTTPException(400, "tom melding")

        def gen():
            try:
                for bit in brain.strom(tekst, body.historikk):
                    yield bit
            except BrainError as exc:
                yield "\n[feil] %s" % exc

        return StreamingResponse(gen(), media_type="text/plain; charset=utf-8",
                                 headers={"X-Nimay-Brain": brain.model})

    @app.get("/api/family/state")
    def family_status(s=Depends(session)):
        return {
            "handleliste": fam.handleliste(),
            "ferdige": fam.ferdige(),
            "paaminnelser": fam.paaminnelser(),
            "minner": [m["tekst"] for m in fam.minner(50)],
        }

    @app.post("/api/family/handleliste")
    def handleliste_add(body: HandlelisteIn, s=Depends(session)):
        nye = fam.legg_til(body.varer)
        return {"lagt_til": nye, "handleliste": fam.handleliste()}

    @app.post("/api/family/handleliste/ferdig")
    def handleliste_ferdig(body: dict, s=Depends(session)):
        vare = str(body.get("vare", ""))
        ferdig = bool(body.get("ferdig", True))
        ok = fam.sett_ferdig(vare, ferdig)
        return {"ok": ok, "handleliste": fam.handleliste(), "ferdige": fam.ferdige()}

    @app.delete("/api/family/handleliste/{vare}")
    def handleliste_fjern(vare: str, s=Depends(session)):
        ok = fam.fjern(vare)
        return {"ok": ok, "handleliste": fam.handleliste(), "ferdige": fam.ferdige()}

    @app.delete("/api/family/handleliste")
    def handleliste_clear(s=Depends(session)):
        fam.tom_handleliste()
        return {"handleliste": []}

    _FILLERS = ['Hmm', 'Ja', 'Ja, la meg se', 'La meg tenke', 'Ja, det kan være', 'Mm, akkurat', 'Et øyeblikk', 'Ja, det var lurt']

    @app.post("/api/filler")
    def filler(s=Depends(session)):
        """Returnerer ett kort tenkelyd-klipp i Nimays stemme (cachet paa disk)."""
        import random
        mappe = VOICE_DIR / "fillers"
        mappe.mkdir(parents=True, exist_ok=True)
        profile = store.get("kvinne_varm") or (store.list()[0] if store.list() else None)
        if profile is None:
            raise HTTPException(503, "ingen stemmeprofil")
        tekst = random.choice(_FILLERS)
        slug = "".join(c if c.isalnum() else "_" for c in tekst.lower())[:40]
        sti = mappe / (slug + ".wav")
        if not sti.exists():
            try:
                audio, _meta = svc().speak(tekst, profile)
            except Exception as exc:  # noqa: BLE001
                raise HTTPException(503, "kunne ikke lage tenkelyd: %s" % exc) from exc
            sti.write_bytes(_wav_bytes(audio, svc().sr))
        return Response(content=sti.read_bytes(), media_type="audio/wav",
                        headers={"X-Nimay-Filler": tekst.encode("ascii", "ignore").decode()})

    @app.post("/api/preview")
    def preview(body: PreviewIn, s=Depends(session)):
        p = VoiceProfile(id="preview", navn="Forhåndsvisning", beskrivelse=body.beskrivelse,
                         norsk="", kjonn="", alder="", personlighet="", seed=body.seed)
        audio, meta = svc().speak(body.text, p)
        return Response(content=_wav_bytes(audio, svc().sr), media_type="audio/wav",
                        headers={"X-Nimay-Meta": json.dumps(meta, ensure_ascii=True)})

    @app.post("/api/speak")
    def speak(body: SpeakIn, s=Depends(session)):
        p = store.get(body.voice_id)
        if p is None:
            raise HTTPException(404, "ukjent stemme")
        if not auth.can_see(s, p.eier):
            raise HTTPException(403, "ikke din stemme")
        audio, meta = svc().speak(body.text, p)
        return Response(content=_wav_bytes(audio, svc().sr), media_type="audio/wav",
                        headers={"X-Nimay-Meta": json.dumps(meta, ensure_ascii=True)})

    @app.post("/api/speak/stream")
    def speak_stream(body: SpeakIn, s=Depends(session)):
        """Strommende PCM: 16-bit little-endian mono. Android kan spille mens den mottar."""
        p = store.get(body.voice_id)
        if p is None:
            raise HTTPException(404, "ukjent stemme")
        if not auth.can_see(s, p.eier):
            raise HTTPException(403, "ikke din stemme")
        svc()

        def gen():
            for chunk in svc().iter_pcm(body.text, p):
                yield chunk

        return StreamingResponse(gen(), media_type="audio/L16", headers={
            "X-Sample-Rate": str(svc().sr), "X-Channels": "1", "X-Format": "s16le",
            "X-Modellversjon": MODEL_VERSION,
        })

    @app.get("/api/voices/{vid}/demo")
    def demo(vid: str):
        path = DEMO_DIR / vid / "demo.wav"
        if not path.exists():
            raise HTTPException(404, "ingen demo")
        return Response(content=path.read_bytes(), media_type="audio/wav")

    # ---------- identitet ----------
    @app.post("/api/voices/{vid}/verify")
    def verify(vid: str, s=Depends(session)):
        """Genererer pa nytt og sammenligner med lagret referanse (MFCC-cosinus)."""
        p = store.get(vid)
        if p is None:
            raise HTTPException(404, "ukjent stemme")
        if not auth.can_see(s, p.eier):
            raise HTTPException(403, "ikke din stemme")
        ref = VOICE_DIR / vid / "reference.wav"
        if not ref.exists():
            # innebygde stemmer har ingen lagret referanse - lag den na, sa har vi
            # et fast sammenligningsgrunnlag for framtidige verifiseringer
            import soundfile as sf
            base_audio, _ = svc().speak("Hei! Dette er stemmen min. Jeg heter Nimay.", p)
            ref.parent.mkdir(parents=True, exist_ok=True)
            sf.write(ref, base_audio, svc().sr)
        import soundfile as sf
        audio, _ = svc().speak("Hei! Dette er stemmen min. Jeg heter Nimay.", p)
        tmp = VOICE_DIR / vid / "verify.wav"
        sf.write(tmp, audio, svc().sr)
        a, b = _mfcc_vector(ref), _mfcc_vector(tmp)
        cos = float(np.dot(a, b))
        return {"stemme": vid, "likhet": round(cos, 4),
                "dom": "identisk" if cos > 0.98 else ("nær" if cos > 0.9 else "avvik"),
                "modellversjon": getattr(p, "modellversjon", MODEL_VERSION)}

    @app.get("/api/family")
    def family(s=Depends(session)):
        owners = {}
        for p in store.list():
            if auth.can_see(s, p.eier):
                owners.setdefault(p.eier, []).append(p.id)
        return owners

    # ---------- studio ----------
    @app.get("/", response_class=HTMLResponse)
    def index():
        page = Path(__file__).with_name("studio.html")
        return HTMLResponse(page.read_text(encoding="utf-8"))

    return app


def _port_in_use(port: int) -> bool:
    """Sjekker om noen allerede lytter pa porten, for vi laster en 6 GB modell."""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def _running_nimay(port: int) -> bool:
    try:
        import urllib.request
        with urllib.request.urlopen("http://127.0.0.1:%d/api/health" % port, timeout=2) as r:
            return b'"status":"ok"' in r.read(200)
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8088)
    ap.add_argument("--device", default=None)
    ap.add_argument("--preload", action="store_true")
    ap.add_argument("--pair-on-start", action="store_true",
                    help="vis paringskode og QR ved oppstart")
    args = ap.parse_args()

    # --- forhåndssjekk: ikke start en ekstra tjener som stjeler VRAM ---
    if _port_in_use(args.port):
        if _running_nimay(args.port):
            print("", flush=True)
            print("  Nimay kjorer ALLEREDE pa port %d." % args.port, flush=True)
            print("  Du trenger ikke starte den igjen - apne http://127.0.0.1:%d/api/health" % args.port, flush=True)
            print("  eller bruk 'schtasks /Run /TN \"Nimay Server\"' hvis du vil restarte.", flush=True)
            print("", flush=True)
            raise SystemExit(2)
        print("", flush=True)
        print("  Port %d er opptatt av et annet program." % args.port, flush=True)
        print("  Stopp det, eller velg en annen port med --port.", flush=True)
        print("", flush=True)
        raise SystemExit(2)

    import uvicorn
    store = VoiceStore()
    auth = Auth()
    pin = auth.ensure_bootstrap()
    if pin:
        print("[voice-server] FORSTE OPPSTART - eier-PIN: %s (lagres ikke i klartekst)" % pin,
              flush=True)
    try:
        tts = TtsService(args.device) if args.preload else None
    except RuntimeError as exc:
        msg = str(exc)
        if "OUT_OF_RESOURCES" in msg or "out of memory" in msg.lower():
            print("", flush=True)
            print("  Kunne ikke laste stemmemodellen: ikke nok ledig GPU-minne.", flush=True)
            print("  VoxCPM2 trenger ca. 6,5 GB. Sjekk hva som bruker skjermkortet:", flush=True)
            print("    ollama ps            (losser ingen modeller av seg selv)", flush=True)
            print("    Get-Counter '\\GPU Process Memory(*)\\Dedicated Usage'", flush=True)
            print("  Lukk andre AI-programmer og prov igjen.", flush=True)
            print("", flush=True)
            raise SystemExit(3)
        raise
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


if __name__ == "__main__":
    main()
