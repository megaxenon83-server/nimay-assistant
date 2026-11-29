"""Nimay stemmetjener som ekte Windows-tjeneste.

Hvorfor tjeneste og ikke oppstartsoppgave:
  * starter for alle brukere, uten innlogging
  * starter automatisk etter krasj (se `sc failure`)
  * overlever at brukeren logger av
  * samme oppførsel på alle maskiner

Tjenesten kjorer `python -m nimay.voice_server` i en barneprosess. Da kan vi
starte paa nytt uten a restarte tjenesten, og vi slipper a kjore uvicorn inne i
SCM-prosessen.

Installer (som administrator, fra mappen med denne filen):
    python nimay_service.py install
    python nimay_service.py start
    python nimay_service.py stop
    python nimay_service.py remove
"""
from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

try:
    import servicemanager
    import win32event
    import win32service
    import win32serviceutil
except ImportError:  # lar filen importeres uten pywin32 (f.eks. i CI)
    servicemanager = None
    win32event = None
    win32service = None
    win32serviceutil = None

SERVICE_NAME = "NimayServer"
SERVICE_DISPLAY = "Nimay Server"
SERVICE_DESC = "Lokal norsk AI-assistent: stemmetjener paa port 8088."

ROOT = Path(__file__).resolve().parent.parent
APP_DIR = Path(os.environ.get("NIMAY_APP_DIR", r"F:\nimay\app"))
PYTHON = Path(os.environ.get("NIMAY_PYTHON", r"F:\nimay\envs\voice\Scripts\python.exe"))
HF_HOME = Path(os.environ.get("NIMAY_HF_HOME", r"F:\nimay\hf"))
LOG = APP_DIR / "service.log"


def log(msg: str) -> None:
    line = "[%s] %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg)
    try:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except Exception:
        pass


def child_env() -> dict:
    env = dict(os.environ)
    env["HF_HOME"] = str(HF_HOME)
    env["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    env["PYTHONPATH"] = str(APP_DIR)
    env["PYTHONIOENCODING"] = "utf-8"
    return env


class NimayService(win32serviceutil.ServiceFramework if win32serviceutil else object):
    _svc_name_ = SERVICE_NAME
    _svc_display_name_ = SERVICE_DISPLAY
    _svc_description_ = SERVICE_DESC

    def __init__(self, args):
        super().__init__(args)
        self.stop_event = win32event.CreateEvent(None, 0, 0, None)
        self.proc: subprocess.Popen | None = None
        self._stop = threading.Event()

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        self._stop.set()
        win32event.SetEvent(self.stop_event)
        if self.proc and self.proc.poll() is None:
            log("stopper barneprosess %s" % self.proc.pid)
            try:
                self.proc.terminate()
                self.proc.wait(timeout=20)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass

    def SvcDoRun(self):
        try:
            servicemanager.LogInfoMsg("%s starter" % SERVICE_NAME)
        except Exception:
            pass
        log("tjenesten starter, app=%s python=%s" % (APP_DIR, PYTHON))
        while not self._stop.is_set():
            try:
                self.proc = subprocess.Popen(
                    [str(PYTHON), "-m", "nimay.voice_server",
                     "--port", "8088", "--preload"],
                    cwd=str(APP_DIR), env=child_env(),
                    stdout=open(APP_DIR / "server.out.log", "a", encoding="utf-8"),
                    stderr=subprocess.STDOUT,
                )
                log("startet tjener pid %s" % self.proc.pid)
            except Exception as exc:  # noqa: BLE001
                log("kunne ikke starte tjener: %s" % exc)
                time.sleep(10)
                continue

            # vent til prosessen dor eller tjenesten stoppes
            while not self._stop.is_set() and self.proc.poll() is None:
                time.sleep(2)

            if self._stop.is_set():
                break
            log("tjeneren stoppet (kode %s) - starter igjen om 5 s" % self.proc.returncode)
            time.sleep(5)

        log("tjenesten er stoppet")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        # kjort av SCM
        if win32serviceutil is None:
            raise SystemExit("pywin32 mangler")
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(NimayService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        win32serviceutil.HandleCommandLine(NimayService)
