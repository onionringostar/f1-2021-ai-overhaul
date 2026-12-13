@echo off
rem Puts the original game files back: the game database and any track files this project changed. Close F1 2021 first.
cd /d "%~dp0"
python -c "import sys; sys.exit(0 if sys.version_info[0] >= 3 else 1)" >nul 2>&1
if errorlevel 1 (
  echo Python 3 is not installed. Trying to install it now with winget, which comes with Windows 10 and 11.
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
  echo.
  echo Close this window and double-click this file again.
  echo If Python did not install, get Python 3 from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
  pause
  exit /b 1
)
python tools\overhaul.py restore
pause
