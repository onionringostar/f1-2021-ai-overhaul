@echo off
rem Puts the original game files back: the game database and any track files this project changed. Close F1 2021 first.
cd /d "%~dp0"
if not exist "%~dp0tools\python\python.exe" (
  echo The bundled Python is missing from tools\python. Unzip the whole release zip again, then run this file again.
  pause
  exit /b 1
)
set "PY=%~dp0tools\python\python.exe"
"%PY%" tools\overhaul.py restore
pause
