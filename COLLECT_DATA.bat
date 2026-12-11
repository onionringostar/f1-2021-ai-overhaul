@echo off
rem AI Difficulty slider test on Bahrain: guides you race by race, installs each setup, runs the race logger and
rem puts the original game files back at the end (or when you stop). Safe to close and run again: it resumes.
rem Results go to collected_difficulty\ .
cd /d "%~dp0"
python tools\collect_data.py
pause
