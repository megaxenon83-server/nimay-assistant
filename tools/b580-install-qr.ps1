# Installerer QR-pakken i B580-miljoet
$ErrorActionPreference = 'Continue'
$py = 'F:\nimay\envs\voice\Scripts\python.exe'
& $py -m pip install --disable-pip-version-check --no-input qrcode
& $py -c "import qrcode, PIL; print('qrcode ok')"
