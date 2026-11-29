# Prover en enkelt pulling synkront og viser feilmeldingen
$ErrorActionPreference = 'Continue'
$m = 'qwen3.5:4b'
Write-Output "prover $m (maks 90 s)"
$p = Start-Process -FilePath 'ollama' -ArgumentList 'pull', $m -PassThru -WindowStyle Hidden `
    -RedirectStandardOutput 'F:\nimay\bench\one.out' -RedirectStandardError 'F:\nimay\bench\one.err'
if (-not $p.WaitForExit(90000)) {
    Write-Output "bruker fortsatt tid - lar den kjore videre (pid $($p.Id))"
} else {
    Write-Output ("ferdig med kode {0}" -f $p.ExitCode)
}
Write-Output "--- stdout ---"
Get-Content 'F:\nimay\bench\one.out' -Tail 6 -ErrorAction SilentlyContinue
Write-Output "--- stderr ---"
Get-Content 'F:\nimay\bench\one.err' -Tail 6 -ErrorAction SilentlyContinue
