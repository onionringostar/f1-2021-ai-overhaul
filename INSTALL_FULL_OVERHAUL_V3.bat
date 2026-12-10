@echo off
rem Installs the v3 overhaul: aware racecraft v2 + personalities v3 (v2 traits plus real-form ratings for Tsunoda,
rem Mick Schumacher and Mazepin) + variety + natural mistakes + organic v3 (bigger in-race pace swings, more line
rem variety into corners, a few more corner-exit slides at high grip; F1 2020's shipped values as the guide).
rem Nothing is scripted or tied to a lap number. The original game database is backed up first; every install starts
rem again from that backup. Undo with RESTORE_GAME_DATABASE.bat. v1 and v2 installers still work and stay as they are.
rem Close F1 2021 before running this.
tasklist /FI "IMAGENAME eq F1_2021_dx12.exe" | find /I "F1_2021_dx12.exe" >nul
if not errorlevel 1 (
  echo F1 2021 is still running. Close the game, then run this again.
  pause
  exit /b 1
)
python "%~dp0tools\gamedb\personalities.py" "%~dp0mod\gamedb\personality_traits.csv" "%~dp0mod\gamedb\personalities_v3.txt" "F:\Games\F1 2021" --bias risk=-0.2 --bias defend=0.3 --base "%~dp0mod\gamedb\driver_base_ratings_v3.csv"
if errorlevel 1 goto failed
if exist "%~dp0backups\gamedb\gamedatabases.bin.original" (
  python "%~dp0tools\gamedb\check_overhaul.py" "%~dp0backups\gamedb\gamedatabases.bin.original" "%~dp0mod\gamedb\racecraft_aware_v2.txt" "%~dp0mod\gamedb\personalities_v3.txt" "%~dp0mod\gamedb\variety_v1.txt" "%~dp0mod\gamedb\natural_mistakes_v1.txt" "%~dp0mod\gamedb\organic_v3.txt"
  if errorlevel 1 goto failed
)
python "%~dp0tools\gamedb\gamedb.py" install "F:\Games\F1 2021" "%~dp0mod\gamedb\racecraft_aware_v2.txt" "%~dp0mod\gamedb\personalities_v3.txt" "%~dp0mod\gamedb\variety_v1.txt" "%~dp0mod\gamedb\natural_mistakes_v1.txt" "%~dp0mod\gamedb\organic_v3.txt"
if errorlevel 1 goto failed
python "%~dp0tools\gamedb\gamedb.py" status "F:\Games\F1 2021"
pause
exit /b 0
:failed
echo Something went wrong; the game database was NOT changed. Copy the text above into the chat.
pause
exit /b 1
