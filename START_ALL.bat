@echo off
title 2PC - Starting All Services
echo ============================================================
echo    2PC PRESUMED ABORT - STARTING ALL SERVICES
echo ============================================================
echo.
echo Step 1: Stopping old services...
powershell -ExecutionPolicy Bypass -File "%~dp0kill_services.ps1" 2>nul
timeout /t 2 /nobreak >nul
echo.
echo Step 2: Starting all services...
start "2PC-Services" cmd /k "cd /d %~dp0 && python start_all_services.py"
echo.
echo Step 3: Waiting for services to initialize (8 seconds)...
timeout /t 8 /nobreak >nul
echo.
echo Step 4: Starting Web Dashboard...
start "2PC-Dashboard" cmd /k "cd /d %~dp0 && python web_dashboard.py"
echo.
echo ============================================================
echo.
echo    Dashboard will be at: http://localhost:5000
echo    Make sure to access: http://localhost:5000 (NOT 5500!)
echo.
echo    If still loading, press F5 in browser.
echo ============================================================
pause
