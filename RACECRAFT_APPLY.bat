@echo off
rem Applies a racecraft preset to the running game (memory only, nothing on disk changes).
rem Do it in the main menu or garage, BEFORE starting the session you want to test.
set PRESET=%~1
if "%PRESET%"=="" set PRESET=%~dp0mod\gamedb\racecraft_aware_v1.txt
python "%~dp0tools\racecraft\f1_racecraft.py" apply "%PRESET%"
pause
