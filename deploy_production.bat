echo off
REM DELODUR CORPORATION Accounting System - Production Deployment Script
REM This script deploys the system in production mode

echo ========================================
echo DELODUR CORPORATION ACCOUNTING SYSTEM
echo Production Deployment Script
echo ========================================

REM Check if Docker is installed
docker --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker is not installed or not in PATH
    echo Please install Docker Desktop first
    pause
    exit /b 1
)

REM Check if docker-compose is available
docker-compose --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: docker-compose is not available
    echo Please install docker-compose
    pause
    exit /b 1
)

REM Create .env file if it doesn't exist
if not exist .env (
    echo Creating .env file from template...
    copy env.example .env
    echo.
    echo IMPORTANT: Please edit .env file with your production settings!
    echo - Change SECRET_KEY
    echo - Set strong passwords
    echo - Configure database settings
    echo.
    pause
)

REM Create necessary directories
echo Creating directories...
if not exist uploads mkdir uploads
if not exist backups mkdir backups
if not exist logs mkdir logs
if not exist ssl mkdir ssl

REM Generate self-signed SSL certificate if not exists
if not exist ssl\cert.pem (
    echo Generating self-signed SSL certificate...
    docker run --rm -v %cd%\ssl:/ssl alpine/openssl req -x509 -newkey rsa:4096 -keyout /ssl/key.pem -out /ssl/cert.pem -days 365 -nodes -subj "/C=PH/ST=Philippines/L=Manila/O=DELODUR CORPORATION/CN=localhost"
)

REM Build and start services
echo Building and starting services...
docker-compose up --build -d

REM Wait for services to start
echo Waiting for services to start...
timeout /t 30 /nobreak

REM Check service status
echo Checking service status...
docker-compose ps

REM Initialize database
echo Initializing database...
docker-compose exec delodur-app python models_production.py

REM Show access information
echo.
echo ========================================
echo DEPLOYMENT COMPLETED!
echo ========================================
echo.
echo Access your accounting system at:
echo - HTTP:  http://localhost
echo - HTTPS: https://localhost
echo.
echo Default admin credentials:
echo - Username: admin
echo - Password: DelodurAdmin2024!
echo.
echo IMPORTANT SECURITY NOTES:
echo 1. Change the default admin password immediately
echo 2. Update .env file with strong passwords
echo 3. Configure proper SSL certificates for production
echo 4. Set up firewall rules
echo 5. Enable regular backups
echo.
echo To stop the system: docker-compose down
echo To view logs: docker-compose logs -f
echo To backup: docker-compose exec delodur-app python backup_system.py backup
echo.
pause
