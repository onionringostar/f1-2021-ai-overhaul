@echo off
rem Installs the F1 2021 AI overhaul (the current version; there is only ever one). Close F1 2021 first.
rem The original game database is backed up the first time; every install starts again from that backup.
rem Undo with RESTORE.bat.
cd /d "%~dp0"
if not exist "%~dp0tools\python\python.exe" (
  echo The bundled Python is missing from tools\python. Unzip the whole release zip again, then run this file again.
  pause
  exit /b 1
)
set "PY=%~dp0tools\python\python.exe"
"%PY%" tools\overhaul.py install
pause
