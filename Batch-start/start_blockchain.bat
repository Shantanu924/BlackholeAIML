@echo off
setlocal

set "ROOT=%~dp0.."
pushd "%ROOT%\core\relay-chain\cmd\relay"
if errorlevel 1 (
    echo Could not find the blockchain service directory.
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

set "HTTP_PORT=8080"
set "P2P_PORT=3000"
set "NODE_ID=local-node-1"
set "DOCKER_MODE=false"

echo Starting the local blockchain relay node...
echo API: http://localhost:8080
echo P2P port: %P2P_PORT%
echo Press Ctrl+C to stop.
echo.

go run main.go
set "EXIT_CODE=%ERRORLEVEL%"
popd
pause
exit /b %EXIT_CODE%
