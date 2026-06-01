@echo off
echo ============================================================
echo    2PC PRESUMED ABORT - AUTO RUN DEMO
echo ============================================================
echo.

REM Find Python installation
set PYTHON_PATH=
for /f "delims=" %%i in ('where python 2^>nul') do set PYTHON_PATH=%%i
if "%PYTHON_PATH%"=="" (
    set PYTHON_PATH=C:\Users\FPTSHOP\AppData\Local\Programs\Python\Python313\python.exe
)

echo Using Python: %PYTHON_PATH%
echo.

REM Start Order Site
echo [1/4] Starting Order Site (8001)...
start "Order Site" /min cmd /c "cd /d %CD% && \"%PYTHON_PATH%\" -m src.sites.order_site"

REM Wait
timeout /t 2 /nobreak >nul

REM Start Inventory Site
echo [2/4] Starting Inventory Site (8002)...
start "Inventory Site" /min cmd /c "cd /d %CD% && \"%PYTHON_PATH%\" -m src.sites.inventory_site"

REM Wait
timeout /t 2 /nobreak >nul

REM Start Payment Site
echo [3/4] Starting Payment Site (8003)...
start "Payment Site" /min cmd /c "cd /d %CD% && \"%PYTHON_PATH%\" -m src.sites.payment_site"

REM Wait
timeout /t 2 /nobreak >nul

REM Start Coordinator
echo [4/4] Starting Coordinator (9000)...
start "Coordinator" /min cmd /c "cd /d %CD% && \"%PYTHON_PATH%\" -m src.coordinator.coordinator"

REM Wait for services to start
echo.
echo Waiting for services to be ready...
timeout /t 5 /nobreak >nul

REM Start Web Dashboard
echo.
echo ============================================================
echo    Starting Web Dashboard...
echo ============================================================
echo.
start http://localhost:5000
"%PYTHON_PATH%" web_dashboard.py

pause
