#!/bin/bash

# AI Content Moderation System - Startup Script

echo "🛡️ Starting AI Content Moderation System..."

# Check if Docker is running
if ! docker --version > /dev/null 2>&1; then
    echo "❌ Docker is not installed or not running. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is available
if ! docker-compose --version > /dev/null 2>&1; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo "📦 Starting Redis Stack..."
docker-compose up -d redis-stack

echo "⏳ Waiting for Redis to be ready..."
sleep 10

echo "🔧 Building backend..."
docker-compose build backend

echo "🎨 Building frontend..."
docker-compose build frontend

echo "🚀 Starting all services..."
docker-compose up -d

echo "✅ System is starting up!"
echo ""
echo "📊 Access points:"
echo "   - Dashboard: http://localhost:8501"
echo "   - API Docs: http://localhost:8000/docs"
echo "   - Redis Insight: http://localhost:8001"
echo ""
echo "📋 To view logs:"
echo "   docker-compose logs -f"
echo ""
echo "🛑 To stop the system:"
echo "   docker-compose down"
