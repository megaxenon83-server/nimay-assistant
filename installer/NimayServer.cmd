@echo off
rem Nimay Server - start tjeneren og vis paringskoden.
rem Forste gang: kjor setup-nimay.ps1 forst.
setlocal
set ROOT=%~dp0
set NIMAY_HOME=%ROOT%
set HF_HOME=%ROOT%models
set PYTHONIOENCODING=utf-8
set PY=%ROOT%envs\voice\Scripts\python.exe

if not exist "%PY%" (
  echo Python-miljoet mangler. Kjor setup-nimay.ps1 forst.
  pause
  exit /b 1
)

echo.
echo  Nimay starter ... forste gang tar det 15-20 sekunder a laste modellen.
echo  Lukk dette vinduet for a stoppe tjeneren.
echo.

"%PY%" -m nimay.voice_server --port 8088 --preload --pair-on-start
pause
