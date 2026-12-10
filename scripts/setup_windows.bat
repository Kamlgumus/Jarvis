@echo off
REM ============================================================
REM  JARVIS - Windows kurulum sihirbazi
REM  Cift tikla, gerisini Jarvis halleder.
REM ============================================================
setlocal
cd /d "%~dp0.."
title JARVIS Kurulum

echo.
echo  ============================================
echo    J.A.R.V.I.S  -  KURULUM
echo  ============================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo  [HATA] Python bulunamadi.
  echo  https://www.python.org/downloads/ adresinden Python 3.11 kur,
  echo  kurulumda "Add Python to PATH" kutusunu ISARETLE.
  pause
  exit /b 1
)

if not exist ".venv" (
  echo  [1/3] Sanal ortam olusturuluyor...
  python -m venv .venv
) else (
  echo  [1/3] Sanal ortam zaten var.
)

echo  [2/3] Paketler kuruluyor (birkac dakika surebilir)...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements-desktop.txt
pip install -r requirements-stt.txt

echo  [3/3] Kurulum tamamlandi!
echo.
echo  ------------------------------------------------------------
echo   Baslatmak icin:  .venv\Scripts\python -m jarvis app
echo   Ya da:           start.bat
echo  ------------------------------------------------------------
echo.
pause
