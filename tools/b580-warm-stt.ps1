# Laster ned nb-whisper pa B580 slik at forste samtale ikke venter pa det
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$log = 'F:\nimay\bench\stt.log'
$env:PYTHONIOENCODING = 'utf-8'
$env:HF_HOME = 'F:\nimay\hf'

"start $(Get-Date -Format o)" | Out-File -FilePath $log -Encoding UTF8 -Append

$code = @'
import time
from faster_whisper import WhisperModel
t0 = time.time()
m = WhisperModel("NbAiLab/nb-whisper-small", device="cpu", compute_type="int8")
print("modell klar paa %.1f s" % (time.time() - t0))
seg, info = m.transcribe(r"F:\nimay\app\samples\budget\p11_kort.wav", language="no", beam_size=1)
print("tekst:", " ".join(s.text.strip() for s in seg))
print("lyd:", info.duration)
'@
$tmp = 'F:\nimay\bench\stt_warm.py'
Set-Content -Path $tmp -Value $code -Encoding UTF8
Set-Location 'F:\nimay\app'
& $py $tmp 2>&1 | Out-File -FilePath $log -Encoding UTF8 -Append
"ferdig $(Get-Date -Format o)" | Out-File -FilePath $log -Encoding UTF8 -Append
