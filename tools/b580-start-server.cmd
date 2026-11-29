@echo off
rem Starter Nimay-tjeneren pa B580. Logges til F:\nimay\app\server.log
setlocal
set HF_HOME=F:\nimay\hf
set HF_HUB_DISABLE_SYMLINKS_WARNING=1
set PYTHONPATH=F:\nimay\app
set PYTHONIOENCODING=utf-8
cd /d F:\nimay\app
echo [nimay] %DATE% %TIME% starter>> F:\nimay\app\server.log
"F:\nimay\envs\voice\Scripts\python.exe" -m nimay.voice_server --port 8088 --device xpu --preload --pair-on-start >> F:\nimay\app\server.log 2>&1
echo [nimay] %DATE% %TIME% avsluttet rc=%ERRORLEVEL%>> F:\nimay\app\server.log
