"""
Quick startup script to check Redis and start the backend
"""
import subprocess
import sys
import time
import os

def check_redis():
    """Check if Redis is running"""
    try:
        import redis
        r = redis.Redis(host='localhost', port=6379, decode_responses=True)
        r.ping()
        print("✅ Redis is running")
        return True
    except Exception as e:
        print(f"❌ Redis not running: {e}")
        return False

def start_redis_docker():
    """Start Redis Stack using Docker"""
    print("🐳 Starting Redis Stack...")
    try:
        # Check if redis-stack container already exists
        result = subprocess.run(['docker', 'ps', '-a', '--filter', 'name=redis-stack'], 
                              capture_output=True, text=True, check=False)
        
        if 'redis-stack' in result.stdout:
            # Container exists, start it
            subprocess.run(['docker', 'start', 'redis-stack'], check=True)
            print("✅ Started existing Redis Stack container")
        else:
            # Create new container
            subprocess.run([
                'docker', 'run', '-d', '--name', 'redis-stack',
                '-p', '6379:6379', '-p', '8001:8001',
                'redis/redis-stack:latest'
            ], check=True)
            print("✅ Created and started new Redis Stack container")
        
        time.sleep(5)  # Wait for Redis to start
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to start Redis: {e}")
        return False

def main():
    print("🚀 AI Content Moderation System - Startup Check")
    print("=" * 50)
    
    # Check Redis
    if not check_redis():
        print("🔧 Attempting to start Redis Stack...")
        if start_redis_docker():
            # Wait and check again
            time.sleep(3)
            if not check_redis():
                print("❌ Redis still not available. Please check Docker.")
                sys.exit(1)
        else:
            print("❌ Could not start Redis. Please start manually:")
            print("   docker run -d --name redis-stack -p 6379:6379 -p 8001:8001 redis/redis-stack:latest")
            sys.exit(1)
    
    print("\n✅ System ready! You can now run:")
    print("   uvicorn backend.main:app --reload")
    print("\n🔍 Access points after starting:")
    print("   - API: http://localhost:8000")
    print("   - API Docs: http://localhost:8000/docs")
    print("   - Redis Insight: http://localhost:8001")

if __name__ == "__main__":
    main()
