@echo off
setlocal

set "ROOT=%~dp0.."
pushd "%ROOT%\vajra-intelligence\dashboard"
if errorlevel 1 (
    echo Could not find the VAJRA dashboard directory.
    pause
    exit /b 1
)

where node >nul 2>&1
if errorlevel 1 (
    echo Node.js is not installed or is not available on PATH.
    pause
    popd
    exit /b 1
)

where npm >nul 2>&1
if errorlevel 1 (
    echo npm is not installed or is not available on PATH.
    pause
    popd
    exit /b 1
)

if not exist "node_modules" (
    echo Installing dashboard dependencies...
    call npm install
    if errorlevel 1 (
        echo Failed to install dashboard dependencies.
        pause
        popd
        exit /b 1
    )
)

echo Starting the VAJRA Intel dashboard...
echo URL: http://localhost:5173/dashboard/
echo Press Ctrl+C to stop.
echo.

call npm run dev -- --host 127.0.0.1
set "EXIT_CODE=%ERRORLEVEL%"
popd
pause
exit /b %EXIT_CODE%
