@echo off
rem Installs the "balanced" AI zone preset on every track. Originals are backed up to backups\ first.
set GAME=F:\Games\F1 2021
cd /d "%~dp0"
python tools\install_zones.py install "%GAME%" mod\zones_balanced all
echo.
echo Done. Run RESTORE_ORIGINAL_FILES.bat to undo.
pause
