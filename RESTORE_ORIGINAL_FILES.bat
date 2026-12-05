@echo off
rem Copies every backed-up original F1 2021 file back into the game folder.
rem Edit GAME if your game folder is somewhere else.
set GAME=F:\Games\F1 2021
set BK=%~dp0backups
if not exist "%BK%\2021_asset_groups" (echo No backups found - nothing was installed. & pause & exit /b)
xcopy "%BK%\2021_asset_groups" "%GAME%\2021_asset_groups" /E /Y /I
echo Original files restored. Delete backups\installed.json so the installer knows.
pause
