param([Parameter(Mandatory=$true)][string]$InstallDir)
$ErrorActionPreference = 'Stop'
if (-not [Environment]::Is64BitOperatingSystem) { throw 'CAP needs 64-bit Windows.' }
$python = $null
if (Get-Command py -ErrorAction SilentlyContinue) {
    try {
        $candidate = (& py -3.12 -c "import sys; print(sys.executable)" 2>$null)
        if ($LASTEXITCODE -eq 0 -and $candidate) { $python = $candidate }
    } catch { $python = $null }
}
if (-not $python) {
    $python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    if (-not (Test-Path $python)) {
        $installer = Join-Path $env:TEMP ('CAP-Python-' + [guid]::NewGuid() + '.exe')
        try {
            Invoke-WebRequest -UseBasicParsing 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' -OutFile $installer
            $sig = Get-AuthenticodeSignature $installer
            if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Python Software Foundation') { throw 'Python installer signature verification failed.' }
            $result = Start-Process $installer -ArgumentList '/quiet InstallAllUsers=0 Include_launcher=0 Include_test=0 Include_tcltk=1' -Wait -PassThru
            if ($result.ExitCode -ne 0) { throw "Python setup returned $($result.ExitCode)" }
        } finally { Remove-Item $installer -ErrorAction SilentlyContinue }
    }
}
& $python -m venv (Join-Path $InstallDir 'venv')
if ($LASTEXITCODE -ne 0) { throw 'Could not create the CAP environment.' }
& (Join-Path $InstallDir 'venv\Scripts\python.exe') -m pip install (Join-Path $InstallDir 'source')
if ($LASTEXITCODE -ne 0) { throw 'Could not install voice dependencies.' }

& (Join-Path $InstallDir 'venv\Scripts\python.exe') -m cap.models
if ($LASTEXITCODE -ne 0) { Write-Warning 'Model download incomplete. CAP will retry on launch.' }
exit 0
