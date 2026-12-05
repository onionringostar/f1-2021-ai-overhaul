@echo off
rem Reads (never changes) every AI setting from the running game.
rem Start F1 2021 and go to the main menu or a session first.
python "%~dp0tools\racecraft\f1_racecraft.py" check
python "%~dp0tools\racecraft\f1_racecraft.py" dump
echo.
echo Results are in tools\racecraft\output
pause
