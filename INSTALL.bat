@echo off
rem Installs the F1 2021 AI overhaul (the current version; there is only ever one). Close F1 2021 first.
rem The original game database is backed up the first time; every install starts again from that backup.
rem Undo with RESTORE.bat.
cd /d "%~dp0"
python tools\overhaul.py install
pause
