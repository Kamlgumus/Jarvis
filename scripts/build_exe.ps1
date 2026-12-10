# Windows'ta tek dosya Jarvis.exe uretir.
param(
  [switch]$WithVoice
)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if (-not (Test-Path ".venv")) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
if ($WithVoice) { .\.venv\Scripts\python.exe -m pip install -r requirements-stt.txt }

Write-Host "PyInstaller calisiyor..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean desktop\jarvis.spec

$exe = "dist\Jarvis.exe"
if (Test-Path $exe) {
  Write-Host "Hazir: $((Resolve-Path $exe).Path)" -ForegroundColor Green
} else {
  Write-Host "Hata: exe olusmadi." -ForegroundColor Red
  exit 1
}
