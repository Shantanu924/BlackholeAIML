@echo off
setlocal

set "ROOT=%~dp0.."
pushd "%ROOT%\bridge-sdk\main_bridge"
if errorlevel 1 (
    echo Could not find the bridge service directory.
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

if not exist "data" mkdir "data"
if not exist "logs" mkdir "logs"

set "PORT=8084"
set "BLOCKCHAIN_API_URL=http://localhost:8080"
set "WALLET_API_URL=http://localhost:9000"
set "BLACKHOLE_RPC=ws://localhost:8545"
set "DATABASE_PATH=.\data\bridge.db"
set "LOG_LEVEL=info"
set "DOCKER_MODE=false"

echo Starting the local bridge service...
echo URL: http://localhost:8084
echo Press Ctrl+C to stop.
echo.

go run main.go
set "EXIT_CODE=%ERRORLEVEL%"
popd
pause
exit /b %EXIT_CODE%
