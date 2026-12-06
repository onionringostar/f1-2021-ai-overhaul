@echo off
cd /d "%~dp0"
python tools\collect_data.py --status
pause
