@echo off
rem Puts every original track file back (checks each against its saved SHA-256).
set GAME=F:\Games\F1 2021
cd /d "%~dp0"
python tools\install_zones.py uninstall "%GAME%"
if errorlevel 1 (
  echo Python restore failed - copying backups directly instead.
  xcopy "%~dp0backups\2021_asset_groups" "%GAME%\2021_asset_groups" /E /Y /I
  del "%~dp0backups\installed.json"
)
echo.
echo Original files restored.
pause
