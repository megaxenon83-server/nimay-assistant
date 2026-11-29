# Laster ned nb-whisper-small for norsk talegjenkjenning (CPU, int8).
# Kjores i bakgrunnen; logger til F:\nimay\bench\stt-download.log
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
$log = 'F:\nimay\bench\stt-download.log'

"start $(Get-Date -Format o)" | Out-File -FilePath $log -Encoding UTF8 -Append

$code = @'
import time
from faster_whisper import WhisperModel
start = time.time()
m = WhisperModel("NbAiLab/nb-whisper-small", device="cpu", compute_type="int8")
print("lastet paa %.1f s" % (time.time() - start))
segs, info = m.transcribe("demo/velkomst.wav" if __import__("os").path.exists("demo/velkomst.wav") else "samples/piper/no_01.wav", language="no", beam_size=1)
print("tekst:", " ".join(s.text.strip() for s in segs))
'@
$tmp = 'F:\nimay\bench\stt_dl.py'
Set-Content -Path $tmp -Value $code -Encoding UTF8
Set-Location 'F:\nimay\app'
& $py $tmp 2>&1 | Out-File -FilePath $log -Encoding UTF8 -Append
"ferdig $(Get-Date -Format o)" | Out-File -FilePath $log -Encoding UTF8 -Append
