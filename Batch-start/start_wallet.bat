@echo off
setlocal

set "ROOT=%~dp0.."
pushd "%ROOT%\services\wallet"
if errorlevel 1 (
    echo Could not find the wallet service directory.
    pause
    exit /b 1
)

where go >nul 2>&1
if errorlevel 1 (
    echo Go is not installed or is not available on PATH.
    pause
    popd
    exit /b 1
)

set "BLOCKCHAIN_API_URL=http://localhost:8080"
set "BRIDGE_API_URL=http://localhost:8084"
set "DOCKER_MODE=false"

echo Starting the local wallet web service...
echo URL: http://localhost:9000
echo Press Ctrl+C to stop.
echo.

go run main.go -web -port 9000
set "EXIT_CODE=%ERRORLEVEL%"
popd
pause
exit /b %EXIT_CODE%
