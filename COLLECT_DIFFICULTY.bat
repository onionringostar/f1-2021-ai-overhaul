@echo off
rem AI Difficulty slider test: v2 full overhaul at slider 60 / 80 / 100 (2 races each) plus 1 stock race at 80, all on Bahrain.
rem Guides you race by race, installs each setup, runs the logger and restores the original files at the end (or when you stop).
rem Safe to close and run again, it resumes where it left off. Results go to collected_difficulty\ .
cd /d "%~dp0"
python tools\collect_data.py --difficulty
pause
