# Genererer en release-signeringsnokkel for Nimay-appen.
# Nokkelen ligger UTENFOR repoet: %USERPROFILE%\.nimay\
# Mister du denne filen, kan du aldri oppdatere appen for installerte brukere.
$ErrorActionPreference = 'Stop'
$keytool = 'C:\Prosjekter\nimay-assistant\.tools\jdk\jdk-21.0.13.1+2\bin\keytool.exe'
$dir = Join-Path $env:USERPROFILE '.nimay'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$ks = Join-Path $dir 'nimay-release.jks'
$props = Join-Path $dir 'keystore.properties'

if (-not (Test-Path $keytool)) { throw "keytool mangler: $keytool" }

if (Test-Path $ks) {
    Write-Output "Keystore finnes allerede: $ks"
} else {
    # Bare bokstaver og tall - unngar problemer med anforselstegn i shell
    $chars = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789'
    $pw = -join (1..28 | ForEach-Object { $chars[(Get-Random -Maximum $chars.Length)] })
    $args = @(
        '-genkeypair', '-v',
        '-keystore', $ks,
        '-alias', 'nimay',
        '-keyalg', 'RSA',
        '-keysize', '4096',
        '-validity', '10000',
        '-storepass', $pw,
        '-keypass', $pw,
        '-dname', 'CN=Nimay, OU=Nimay, O=Nimay, L=Oslo, ST=Oslo, C=NO'
    )
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $out = & $keytool @args 2>&1
    $ErrorActionPreference = $prev
    if ($LASTEXITCODE -ne 0) {
        $out | ForEach-Object { Write-Output $_ }
        throw "keytool feilet med kode $LASTEXITCODE"
    }
    $content = "storeFile=nimay-release.jks`nstorePassword=$pw`nkeyAlias=nimay`nkeyPassword=$pw`n"
    [IO.File]::WriteAllText($props, $content, (New-Object Text.UTF8Encoding($false)))
    Write-Output "Keystore laget: $ks"
    Write-Output "Passord lagret i: $props"
}

# stram inn rettigheter
icacls $ks /inheritance:r /grant:r "$($env:USERNAME):F" | Out-Null
icacls $props /inheritance:r /grant:r "$($env:USERNAME):F" | Out-Null

$p = Get-Content $props -Raw
$pw = ([regex]::Match($p, 'storePassword=([^\r\n]+)')).Groups[1].Value
$list = & $keytool -list -v -keystore $ks -storepass $pw 2>&1
$list | Select-String -Pattern 'Alias name|Valid from|SHA256:|Owner:' | ForEach-Object { $_.Line.Trim() }
