@echo off
setlocal
cd /d "%~dp0"

where docker >nul 2>&1
if errorlevel 1 (
  echo Docker was not found. Install Docker Desktop and start it, then run this again.
  goto done
)

docker info >nul 2>&1
if errorlevel 1 (
  echo Docker Desktop is not running. Start it, wait until it says Running, then run this again.
  goto done
)

echo Starting the lead qualifier. The first run builds the app and pulls the model.
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\windows\start.ps1"
if errorlevel 1 (
  echo Start failed. Read the messages above.
  goto done
)

echo.
echo The form is http://localhost:8096
echo The database and the model stay when you stop.
echo To stop it, run stopLeadQualifier.cmd

:done
echo.
pause
endlocal
