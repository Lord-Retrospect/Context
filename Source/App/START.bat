@echo off
setlocal
cd /d "%~dp0"
title Context 0.8.4 OSINT
start "" /b powershell.exe -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 2; Start-Process 'http://127.0.0.1:8787'"
where py >nul 2>&1
if %errorlevel%==0 (
    py -3 server.py
) else (
    python server.py
)
echo.
echo Context has stopped. Close this window when finished.
pause
