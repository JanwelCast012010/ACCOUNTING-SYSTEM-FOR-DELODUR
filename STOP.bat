@echo off
title DELODUR CORPORATION - Stop Server
color 0C

echo ========================================
echo   DELODUR CORPORATION
echo   STOPPING ACCOUNTING SYSTEM
echo ========================================
echo.

echo Stopping all Python processes...
taskkill /F /IM python.exe >nul 2>&1

if errorlevel 1 (
    echo No Python processes found running.
) else (
    echo ✓ Server stopped successfully!
)

echo.
echo ========================================
echo   Server has been stopped.
echo   Use START.bat to restart the system.
echo ========================================
echo.
pause
