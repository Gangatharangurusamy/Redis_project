@echo off
echo =======================================
echo   AI Content Moderation System
echo =======================================
echo.

echo Checking system requirements...
echo.

REM Check if Docker is running (for Redis Stack)
docker ps >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo ✅ Docker is running - checking Redis Stack...
    docker ps | findstr redis-stack >nul
    if %ERRORLEVEL% EQU 0 (
        echo ✅ Redis Stack is running
    ) else (
        echo ⚠️  Starting Redis Stack...
        docker run -d --name redis-stack -p 6379:6379 -p 8001:8001 redis/redis-stack:latest
        timeout /t 5 /nobreak >nul
    )
) else (
    echo ⚠️  Docker not running - will use simplified mode
)

echo.
echo Starting backend server...
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
