@echo off
setlocal

set "ROOT=%~dp0.."
pushd "%ROOT%\vajra-intelligence"
if errorlevel 1 (
    echo Could not find the VAJRA Intelligence directory.
    pause
    exit /b 1
)

where python >nul 2>&1
if errorlevel 1 (
    echo Python is not installed or is not available on PATH.
    pause
    popd
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating the VAJRA Intelligence Python environment...
    python -m venv .venv
    if errorlevel 1 (
        echo Failed to create .venv.
        pause
        popd
        exit /b 1
    )
)

".venv\Scripts\python.exe" -c "import uvicorn" >nul 2>&1
if errorlevel 1 (
    echo Installing VAJRA Intelligence dependencies...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Failed to install VAJRA Intelligence dependencies.
        pause
        popd
        exit /b 1
    )
)

if not exist ".env" (
    copy /Y ".env.example" ".env" >nul
)

set "BLOCKCHAIN_API_URL=http://localhost:8080"
set "WALLET_API_URL=http://localhost:9000"
set "BRIDGE_API_URL=http://localhost:8084"
set "ADMIN_API_URL="
set "HOST=127.0.0.1"
set "PORT=8100"
set "CORS_ORIGINS=http://localhost:5173,http://localhost:4173"

echo Starting the VAJRA Intelligence API...
echo API: http://localhost:8100
echo Docs: http://localhost:8100/docs
echo Press Ctrl+C to stop.
echo.

".venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8100
set "EXIT_CODE=%ERRORLEVEL%"
popd
pause
exit /b %EXIT_CODE%
