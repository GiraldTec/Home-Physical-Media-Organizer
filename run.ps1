# Create the virtual environment on first run, then start the local server.
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Host "Creating virtual environment in .venv ..."
    python -m venv .venv
    & $python -m pip install --upgrade pip
}

& $python -m pip install --disable-pip-version-check -r requirements.txt

Write-Host "Starting on http://127.0.0.1:8000 (Ctrl+C to stop)"
& $python -m backend.app --host 127.0.0.1 --port 8000 @args
