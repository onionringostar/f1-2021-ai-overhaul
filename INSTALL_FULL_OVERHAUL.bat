@echo off
rem Installs aware racecraft + driver personalities + variety (wet skill, race-pace shapes) + natural mistakes together (original is backed up first).
rem Every install starts again from the backed-up original, so this replaces whatever gamedb preset was installed before.
rem Close F1 2021 before running this.
tasklist /FI "IMAGENAME eq F1_2021_dx12.exe" | find /I "F1_2021_dx12.exe" >nul
if not errorlevel 1 (
  echo F1 2021 is still running. Close the game, then run this again.
  pause
  exit /b 1
)
python "%~dp0tools\gamedb\personalities.py" "%~dp0mod\gamedb\personality_traits.csv" "%~dp0mod\gamedb\personalities_v1.txt" "F:\Games\F1 2021"
python "%~dp0tools\gamedb\gamedb.py" install "F:\Games\F1 2021" "%~dp0mod\gamedb\racecraft_aware_v1.txt" "%~dp0mod\gamedb\personalities_v1.txt" "%~dp0mod\gamedb\variety_v1.txt" "%~dp0mod\gamedb\natural_mistakes_v1.txt"
python "%~dp0tools\gamedb\gamedb.py" status "F:\Games\F1 2021"
pause
