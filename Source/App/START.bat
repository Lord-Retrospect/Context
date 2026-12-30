@echo off
setlocal
cd /d "%~dp0"
title Context
set "CONTEXT_PORT=8787"
if exist "%~dp0context-server.exe" (
    set "CONTEXT_APP_DIR=%~dp0app"
    set "CONTEXT_DATA_DIR=%~dp0data"
    if not exist "%~dp0app\index.html" (
        echo Context portable application files are missing from the app folder.
        pause
        exit /b 2
    )
    start "" /b powershell.exe -NoProfile -WindowStyle Hidden -Command "$deadline=(Get-Date).AddSeconds(45); do { try { $h=Invoke-RestMethod 'http://127.0.0.1:8787/api/health' -TimeoutSec 1; if ($h.version -eq '1.2.3.1') { $browser=Start-Process 'http://127.0.0.1:8787' -PassThru; if (!$browser) { exit 2 }; if ($env:CONTEXT_BROWSER_OPEN_MARKER) { Set-Content -Path $env:CONTEXT_BROWSER_OPEN_MARKER -Value 'Start-Process accepted the Context URL' }; exit 0 } } catch {}; Start-Sleep -Milliseconds 500 } while ((Get-Date) -lt $deadline); exit 1"
    "%~dp0context-server.exe"
) else (
    set "CONTEXT_APP_DIR=%~dp0"
    set "CONTEXT_DATA_DIR=%~dp0data"
    start "" /b powershell.exe -NoProfile -WindowStyle Hidden -Command "$deadline=(Get-Date).AddSeconds(45); do { try { $h=Invoke-RestMethod 'http://127.0.0.1:8787/api/health' -TimeoutSec 1; if ($h.version -eq '1.2.3.1') { $browser=Start-Process 'http://127.0.0.1:8787' -PassThru; if (!$browser) { exit 2 }; if ($env:CONTEXT_BROWSER_OPEN_MARKER) { Set-Content -Path $env:CONTEXT_BROWSER_OPEN_MARKER -Value 'Start-Process accepted the Context URL' }; exit 0 } } catch {}; Start-Sleep -Milliseconds 500 } while ((Get-Date) -lt $deadline); exit 1"
    where py >nul 2>&1
    if not errorlevel 1 (
        py -3 server.py
    ) else (
        python server.py
    )
)
echo.
echo Context has stopped. Close this window when finished.
pause
