$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (!(Test-Path ".venv")) {
    py -3.11 -m venv .venv
}
& ".\.venv\Scripts\Activate.ps1"
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
if (!(Test-Path "backend\.env")) {
    Copy-Item "backend\.env.example" "backend\.env"
}
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
