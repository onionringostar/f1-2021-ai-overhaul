@echo off
rem AI Difficulty slider test on Bahrain: guides you race by race, installs each setup, runs the race logger and
rem puts the original game files back at the end (or when you stop). Safe to close and run again: it resumes.
rem Results go to collected_difficulty\ .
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
python tools\collect_data.py
pause
