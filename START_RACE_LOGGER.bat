@echo off
rem Usage: double-click, then type a label such as stock or open when asked.
set /p LABEL=Label for this run (e.g. stock or open): 
python "%~dp0tools\race_logger.py" %LABEL%
pause
