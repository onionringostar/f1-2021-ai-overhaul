@echo off
rem Puts the original game files back: the game database and any track files this project changed. Close F1 2021 first.
cd /d "%~dp0"
python tools\overhaul.py restore
pause
