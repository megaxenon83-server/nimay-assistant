$ProgressPreference = 'SilentlyContinue'
Write-Output "=== download logg (siste 25) ==="
Get-Content 'F:\nimay\tools\b580-dl-models.log' -Tail 25 -ErrorAction SilentlyContinue
Write-Output ""
Write-Output "=== modeller i F:\nimay\models ==="
Get-ChildItem 'F:\nimay\models' -Recurse -Filter '*.gguf' -ErrorAction SilentlyContinue | ForEach-Object {
    Write-Output ("{0,-46} {1,7:N2} GB   {2}" -f $_.Name, ($_.Length/1GB), $_.Directory.Name)
}
Write-Output ""
Write-Output "=== paagaende hf-prosesser ==="
Get-Process | Where-Object { $_.ProcessName -match 'hf|python' } | Select-Object ProcessName, Id | Format-Table -AutoSize | Out-String
Write-Output "=== ledig disk F: ==="
Get-PSDrive F | Select-Object @{n='FreeGB';e={[math]::Round($_.Free/1GB,1)}} | Format-List | Out-String
