@echo off
rem AI Difficulty slider test on Bahrain: guides you race by race, installs each setup, runs the race logger and
rem puts the original game files back at the end (or when you stop). Safe to close and run again: it resumes.
rem Results go to collected_difficulty\ .
cd /d "%~dp0"
if not exist "%~dp0tools\python\python.exe" (
  echo The bundled Python is missing from tools\python. Unzip the whole release zip again, then run this file again.
  pause
  exit /b 1
)
set "PY=%~dp0tools\python\python.exe"
"%PY%" tools\collect_data.py
pause
