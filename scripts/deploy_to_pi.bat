@echo off
REM Batch script to deploy Misbil Bot to Raspberry Pi via SSH
REM Usage: scripts\deploy_to_pi.bat

setlocal

set PI_HOST=raspberrypi.local
set PI_USER=pi
set PI_PATH=/home/pi/misbil-bot

echo Deploying Misbil Bot to Raspberry Pi...
echo Target: %PI_USER%@%PI_HOST%:%PI_PATH%
echo.

REM Check if SSH is available
where scp >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: scp not found. Install OpenSSH or use WinSCP/FileZilla
    echo.
    echo Option 1: Enable OpenSSH in Windows Settings
    echo Option 2: Use WinSCP (https://winscp.net/)
    echo Option 3: Use Git Bash with scp
    pause
    exit /b 1
)

REM Create directory on Pi
echo Creating directory on Raspberry Pi...
ssh %PI_USER%@%PI_HOST% "mkdir -p %PI_PATH%"
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Could not connect to Raspberry Pi
    echo Check: ssh %PI_USER%@%PI_HOST%
    pause
    exit /b 1
)

REM Transfer files
echo.
echo Transferring files (this may take a few minutes)...
echo.

REM Use scp to copy files (excluding large/unnecessary files)
scp -r ^
    misbil_bot ^
    config ^
    docs ^
    scripts ^
    README.md ^
    requirements.txt ^
    .gitignore ^
    %PI_USER%@%PI_HOST%:%PI_PATH%/

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ✓ Files transferred successfully!
    echo.
    echo Next steps on Raspberry Pi:
    echo   ssh %PI_USER%@%PI_HOST%
    echo   cd %PI_PATH%
    echo   chmod +x scripts/setup_on_pi.sh
    echo   ./scripts/setup_on_pi.sh
    echo.
) else (
    echo.
    echo ✗ Transfer failed. Check SSH connection.
    echo.
)

pause

