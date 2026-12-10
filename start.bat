@echo off
REM JARVIS masaustu uygulamasini baslatir
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m jarvis app
) else (
  python -m jarvis app
)
