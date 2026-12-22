@echo off
rem Puts the original F1 2020 files back: the game database and the track files this mod changed. Close F1 2020 first.
cd /d "%~dp0"
set "TOOLS=%~dp0tools"
if not exist "%TOOLS%\overhaul.py" set "TOOLS=%~dp0..\tools"
if not exist "%TOOLS%\python\python.exe" (
  echo The bundled Python is missing from tools\python. Unzip the whole release zip again, then run this file again.
  pause
  exit /b 1
)
set "F1_MOD_GAME=2020"
"%TOOLS%\python\python.exe" "%TOOLS%\overhaul.py" restore
pause
