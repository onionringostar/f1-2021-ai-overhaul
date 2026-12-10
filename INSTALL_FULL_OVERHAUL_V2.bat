@echo off
rem Installs the v2 refinement: aware racecraft v2 + personalities v2 (safer risk, stronger defending) + variety + natural mistakes.
rem The original game database is backed up first; every install starts again from that backup. Undo with RESTORE_GAME_DATABASE.bat.
rem Close F1 2021 before running this.
tasklist /FI "IMAGENAME eq F1_2021_dx12.exe" | find /I "F1_2021_dx12.exe" >nul
if not errorlevel 1 (
  echo F1 2021 is still running. Close the game, then run this again.
  pause
  exit /b 1
)
python "%~dp0tools\gamedb\personalities.py" "%~dp0mod\gamedb\personality_traits.csv" "%~dp0mod\gamedb\personalities_v2.txt" "F:\Games\F1 2021" --bias risk=-0.2 --bias defend=0.3
python "%~dp0tools\gamedb\gamedb.py" install "F:\Games\F1 2021" "%~dp0mod\gamedb\racecraft_aware_v2.txt" "%~dp0mod\gamedb\personalities_v2.txt" "%~dp0mod\gamedb\variety_v1.txt" "%~dp0mod\gamedb\natural_mistakes_v1.txt"
python "%~dp0tools\gamedb\gamedb.py" status "F:\Games\F1 2021"
pause
