@echo off
rem Puts back every value changed in this game session (restarting the game does the same).
python "%~dp0tools\racecraft\f1_racecraft.py" restore
pause
