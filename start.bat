@echo off
chcp 65001 >nul
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo [CaseLens] Python not found.
  echo Please install Python 3.10+ from https://www.python.org/downloads/
  echo Important: check "Add Python to PATH" during installation.
  pause
  exit /b 1
)

echo [CaseLens] Starting local web UI, browser will open automatically...
echo [CaseLens] Keep this window open while using it; press Ctrl+C to stop.
echo.
python app.py
pause
