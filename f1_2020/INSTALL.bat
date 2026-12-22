@echo off
rem Installs the F1 2020 AI overhaul. Close F1 2020 first. F1 2021 and its mod are not touched.
rem The original files are backed up the first time; every install starts again from those backups.
rem Undo with RESTORE.bat.
cd /d "%~dp0"
set "TOOLS=%~dp0tools"
if not exist "%TOOLS%\overhaul.py" set "TOOLS=%~dp0..\tools"
if not exist "%TOOLS%\python\python.exe" (
  echo The bundled Python is missing from tools\python. Unzip the whole release zip again, then run this file again.
  pause
  exit /b 1
)
set "F1_MOD_GAME=2020"
"%TOOLS%\python\python.exe" "%TOOLS%\overhaul.py" install
pause
