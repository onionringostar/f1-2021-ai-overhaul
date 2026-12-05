@echo off
rem Puts the original gamedatabases.bin back (undoes racecraft and personality presets).
rem Close F1 2021 before running this.
tasklist /FI "IMAGENAME eq F1_2021_dx12.exe" | find /I "F1_2021_dx12.exe" >nul
if not errorlevel 1 (
  echo F1 2021 is still running. Close the game, then run this again.
  pause
  exit /b 1
)
python "%~dp0tools\gamedb\gamedb.py" restore "F:\Games\F1 2021"
python "%~dp0tools\gamedb\gamedb.py" status "F:\Games\F1 2021"
pause
