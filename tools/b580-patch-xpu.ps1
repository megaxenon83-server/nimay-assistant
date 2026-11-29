# Nimay Fase 1 - legg til Intel XPU-stotte i voxcpm (kun i Nimays eget venv pa B580)
$ErrorActionPreference = 'Stop'
$f = 'F:\nimay\envs\voice\Lib\site-packages\voxcpm\model\utils.py'
$bak = $f + '.orig-nimay'
if (-not (Test-Path -LiteralPath $bak)) { Copy-Item -LiteralPath $f -Destination $bak }
$c = Get-Content -LiteralPath $f -Raw

$xpuExplicit = @'
    if explicit.startswith("xpu"):
        if not (hasattr(torch, "xpu") and torch.xpu.is_available()):
            raise ValueError(
                f"Requested device '{device}', but Intel XPU is not available. "
                "Use device='auto' for automatic fallback."
            )
        return explicit
'@

if ($c -notmatch 'explicit.startswith\("xpu"\)') {
    $c = $c.Replace('    if explicit == "cpu":', $xpuExplicit + "`n    if explicit == `"cpu`":")
}

$xpuAuto = @'
    if preferred.startswith("xpu") and hasattr(torch, "xpu") and torch.xpu.is_available():
        return preferred
'@

if ($c -notmatch 'preferred.startswith\("xpu"\)') {
    $c = $c.Replace('    if preferred == "mps" and _has_mps():', $xpuAuto + "`n    if preferred == `"mps`" and _has_mps():")
    $c = $c.Replace("    if torch.cuda.is_available():`n        return `"cuda`"", "    if hasattr(torch, `"xpu`") and torch.xpu.is_available():`n        return `"xpu`"`n    if torch.cuda.is_available():`n        return `"cuda`"")
}

Set-Content -LiteralPath $f -Value $c -Encoding UTF8
Write-Output "[patch] xpu-stotte lagt inn i $f"
Select-String -LiteralPath $f -Pattern 'xpu' | ForEach-Object { $_.LineNumber.ToString() + ': ' + $_.Line.Trim() }
