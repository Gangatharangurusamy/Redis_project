"""
Flexible startup script with multiple options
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

def check_docker():
    """Check if Docker is available"""
    try:
        result = subprocess.run(['docker', '--version'], 
                              capture_output=True, text=True, check=True)
        print(f"✅ Docker available: {result.stdout.strip()}")
        return True
    except:
        print("❌ Docker not available")
        return False

def install_redis_windows():
    """Instructions for installing Redis on Windows"""
    print("\n📦 Redis Installation Options:")
    print("1. Download Redis for Windows:")
    print("   https://github.com/tporadowski/redis/releases")
    print("   Extract and run redis-server.exe")
    print("\n2. Use Windows Subsystem for Linux (WSL):")
    print("   wsl --install")
    print("   sudo apt install redis-server")
    print("   redis-server")
    print("\n3. Use Chocolatey:")
    print("   choco install redis-64")

def start_backend_simple():
    """Start backend in simple mode without AI models"""
    print("🚀 Starting backend in SIMPLE mode...")
    print("   - No AI models (faster startup)")
    print("   - In-memory storage (no Redis required)")
    print("   - Basic moderation only")
    
    os.environ["SIMPLE_MODE"] = "true"
    
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "backend.main:app", "--reload", "--port", "8000"
        ])
    except KeyboardInterrupt:
        print("\n✅ Backend stopped")

def start_backend_full():
    """Start backend in full mode with Redis and AI"""
    print("🚀 Starting backend in FULL mode...")
    print("   - All AI models loaded")
    print("   - Redis required")
    print("   - Full feature set")
    
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "backend.main:app", "--reload", "--port", "8000"
        ])
    except KeyboardInterrupt:
        print("\n✅ Backend stopped")

def main():
    print("🛡️ AI Content Moderation System - Flexible Startup")
    print("=" * 60)
    
    # Check system components
    docker_available = check_docker()
    redis_running = check_redis()
    
    print(f"\n📊 System Status:")
    print(f"   Docker: {'✅' if docker_available else '❌'}")
    print(f"   Redis:  {'✅' if redis_running else '❌'}")
    
    # Startup options
    print(f"\n🎯 Startup Options:")
    
    if redis_running:
        print("1. 🚀 Full Mode - All features with Redis and AI")
        print("2. ⚡ Simple Mode - Basic features without AI models")
        choice = input("\nChoose mode (1/2): ").strip()
        
        if choice == "1":
            start_backend_full()
        else:
            start_backend_simple()
    
    elif docker_available:
        print("1. 🐳 Start Redis with Docker and run Full Mode")
        print("2. ⚡ Run Simple Mode without Redis")
        print("3. 📖 Show Redis installation instructions")
        choice = input("\nChoose option (1/2/3): ").strip()
        
        if choice == "1":
            print("🐳 Docker is downloading Redis Stack...")
            print("⏳ This may take a few minutes on first run...")
            print("💡 Future starts will be instant!")
            print("\n🔄 To check progress, the download is happening in your other terminal.")
            print("📱 Come back here when you see 'Started new Redis Stack container'")
            input("Press ENTER when Redis Stack download is complete...")
            
            # Check if Redis is now running
            time.sleep(2)
            if check_redis():
                start_backend_full()
            else:
                print("❌ Redis still not ready. Try again in a moment.")
        
        elif choice == "2":
            start_backend_simple()
        
        else:
            install_redis_windows()
    
    else:
        print("1. ⚡ Run Simple Mode (No Docker/Redis needed)")
        print("2. 📖 Show installation instructions")
        choice = input("\nChoose option (1/2): ").strip()
        
        if choice == "1":
            start_backend_simple()
        else:
            install_redis_windows()

if __name__ == "__main__":
    main()
