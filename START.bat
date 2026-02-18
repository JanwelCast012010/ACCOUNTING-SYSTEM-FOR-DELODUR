@echo off
title DELODUR CORPORATION Accounting System
color 0A

echo ========================================
echo   DELODUR CORPORATION
echo   ACCOUNTING SYSTEM
echo ========================================
echo.
echo   Production-Ready Accounting Software
echo   MySQL Database • Professional UI
echo.
echo   Access URLs:
echo   - Local:   http://localhost:5001
echo   - Network: http://192.168.1.99:5001
echo.
echo   Features:
echo   ✓ Chart of Accounts Management
echo   ✓ Journal Entry Creation (Check Voucher Format)
echo   ✓ Subsidiary Ledger Tracking
echo   ✓ Financial Reports & Trial Balance
echo   ✓ Professional Voucher Printing
echo   ✓ MySQL Database Storage
echo   ✓ Import/Export Excel Files
echo.
echo ========================================
echo.

REM Check and install dependencies if needed
echo [1/3] Checking Python dependencies...
python -c "import pymysql, sqlalchemy, flask, pandas, openpyxl; print('✓ All dependencies ready')" 2>nul
if errorlevel 1 (
    echo Installing required packages...
    pip install -r requirements_mysql.txt
    echo ✓ Dependencies installed
)

echo [2/3] Checking MySQL database connection...
python -c "from models_mysql import get_mysql_engine; engine = get_mysql_engine(); print('✓ MySQL connection ready')" 2>nul
if errorlevel 1 (
    echo.
    echo ⚠️  MySQL Connection Issue:
    echo    Make sure MySQL is running and database 'delodur_accounting' exists
    echo    Run database_setup.sql in MySQL Workbench if needed
    echo.
    echo    Continuing anyway - system will create database if possible...
    echo.
)

echo [3/3] Starting DELODUR Accounting System...
echo.
echo ========================================
echo   🚀 SERVER STARTING...
echo   Open browser to: http://192.168.1.99:5001
echo   Press Ctrl+C to stop
echo ========================================
echo.

REM Start the accounting system
python app_mysql.py

echo.
echo ========================================
echo   Server stopped.
echo   Thank you for using DELODUR CORPORATION
echo   Accounting System
echo ========================================
pause
