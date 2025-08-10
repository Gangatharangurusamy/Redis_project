@echo off
REM AI Content Moderation System - Windows Startup Script

echo 🛡️ Starting AI Content Moderation System...

REM Check if Docker is running
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker is not installed or not running. Please install Docker first.
    pause
    exit /b 1
)

REM Check if Docker Compose is available  
docker-compose --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker Compose is not installed. Please install Docker Compose first.
    pause
    exit /b 1
)

echo 📦 Starting Redis Stack...
docker-compose up -d redis-stack

echo ⏳ Waiting for Redis to be ready...
timeout /t 10 /nobreak >nul

echo 🔧 Building backend...
docker-compose build backend

echo 🎨 Building frontend...
docker-compose build frontend

echo 🚀 Starting all services...
docker-compose up -d

echo ✅ System is starting up!
echo.
echo 📊 Access points:
echo    - Dashboard: http://localhost:8501
echo    - API Docs: http://localhost:8000/docs
echo    - Redis Insight: http://localhost:8001
echo.
echo 📋 To view logs:
echo    docker-compose logs -f
echo.
echo 🛑 To stop the system:
echo    docker-compose down
echo.
pause
