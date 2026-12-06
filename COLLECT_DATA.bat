@echo off
rem One double-click data collection: guides you race by race, installs each setup, runs the logger,
rem files everything under collected\ and puts the original game files back at the end (or when you stop).
rem Safe to close and run again, it resumes where it left off.
cd /d "%~dp0"
python tools\collect_data.py
pause
