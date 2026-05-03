param(
    [string]$Python = "python",
    [string]$VenvPath = ".venv-harness",
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

if ($Force -and (Test-Path $VenvPath)) {
    Remove-Item -LiteralPath $VenvPath -Recurse -Force
}

if (-not (Test-Path $VenvPath)) {
    & $Python -m venv $VenvPath
}

$VenvRoot = (Resolve-Path $VenvPath).Path
$VenvPython = Join-Path $VenvRoot "Scripts\python.exe"
$VenvScripts = Join-Path $VenvRoot "Scripts"

& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -e ".[test]"

$env:VIRTUAL_ENV = $VenvRoot
$env:PATH = "$VenvScripts;$env:PATH"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()

Write-Host "Harness environment ready."
Write-Host "VIRTUAL_ENV=$env:VIRTUAL_ENV"
Write-Host "python=$(& python -c 'import sys; print(sys.executable)')"
Write-Host "Next: python scripts/preflight.py; python scripts/verify.py"
