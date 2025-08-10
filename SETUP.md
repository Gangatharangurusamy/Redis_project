# 🛡️ AI Content Moderation System - Setup Guide

## 📋 Prerequisites

- **Docker Desktop**: Download from [docker.com](https://www.docker.com/products/docker-desktop)
- **Git**: For cloning the repository
- **8GB+ RAM**: Recommended for AI models
- **Ports Available**: 6379, 8000, 8001, 8501

## 🚀 Quick Start (Recommended)

### Windows Users:
```cmd
# Clone the repository
git clone <repository-url>
cd Redis_project

# Run the startup script
start.bat
```

### Linux/Mac Users:
```bash
# Clone the repository
git clone <repository-url>
cd Redis_project

# Make script executable and run
chmod +x start.sh
./start.sh
```

## 🔧 Manual Setup

### 1. Start Redis Stack
```bash
docker-compose up -d redis-stack
```

### 2. Install Python Dependencies (if running locally)
```bash
# Backend
cd backend
pip install -r requirements.txt

# Frontend  
cd ../frontend
pip install -r requirements.txt
```

### 3. Start Backend
```bash
cd backend
python main.py
```

### 4. Start Frontend
```bash
cd frontend
streamlit run dashboard.py
```

## 📊 Access Points

Once the system is running, access these URLs:

- **🎨 Main Dashboard**: http://localhost:8501
- **📚 API Documentation**: http://localhost:8000/docs
- **🔍 Redis Insight**: http://localhost:8001

## 🎮 Demo Scenarios

### 1. Individual Content Testing
1. Go to Dashboard → Content Review
2. Submit various content types:
   - Clean: "Beautiful sunset today!"
   - Toxic: "You're all stupid idiots"
   - Spam: "CLICK HERE FOR FREE MONEY!!!"
3. Check results in Live Dashboard

### 2. Spam Attack Simulation
1. Go to Dashboard → Demo Mode → Spam Attack
2. Set attack size to 20
3. Click "Simulate Spam Attack"
4. Watch Live Dashboard for coordinated attack detection

### 3. User Behavior Testing
1. Go to Dashboard → Demo Mode → User Behavior
2. Select different user types (trusted, watched, restricted)
3. Generate content and observe reputation effects

### 4. Performance Testing
1. Go to Dashboard → Demo Mode → Performance Test
2. Generate 1000+ content items
3. Monitor processing speed and queue performance

## 🔍 Verification Steps

### Check Redis Connection
```bash
# Via Docker
docker exec -it redis-moderation redis-cli ping
# Should return: PONG

# Check modules loaded
docker exec -it redis-moderation redis-cli MODULE LIST
# Should show: search, timeseries, json, etc.
```

### Check API Health
```bash
curl http://localhost:8000/health
# Should return: {"status": "healthy", ...}
```

### Verify AI Models
- Backend logs should show: "All AI models loaded successfully!"
- API health endpoint should show: "ai_models_loaded": 3

## 📈 Expected Performance

- **Throughput**: 100+ items/second
- **Response Time**: <500ms average  
- **Cache Hit Rate**: 60%+ after warmup
- **Queue Processing**: <2 seconds delay

## 🎯 Key Features to Test

### ✅ Content Processing Pipeline
- [x] Submit content via API or dashboard
- [x] AI analysis (toxicity, spam, NSFW detection)
- [x] User reputation scoring
- [x] Real-time dashboard updates

### ✅ Redis Integration
- [x] JSON storage for content
- [x] Streams for processing queue
- [x] Vector search for similarity
- [x] TimeSeries for analytics
- [x] Pub/Sub for live updates

### ✅ AI Models
- [x] Toxicity detection with confidence scores
- [x] Spam pattern recognition
- [x] Embedding generation for similarity
- [x] Combined decision making

### ✅ User Reputation System
- [x] Dynamic scoring based on content quality
- [x] Reputation-based moderation thresholds
- [x] Violation history tracking
- [x] Leaderboard functionality

### ✅ Pattern Detection
- [x] Coordinated spam attack detection
- [x] Vector similarity matching
- [x] Character substitution detection
- [x] Temporal pattern analysis

## 🐛 Troubleshooting

### Common Issues

**Docker Issues:**
```bash
# Restart Docker Desktop
# Clear Docker cache
docker system prune -a

# Rebuild containers
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

**Port Conflicts:**
```bash
# Check what's using ports
netstat -tulpn | grep :8000
netstat -tulpn | grep :6379

# Kill processes or change ports in docker-compose.yml
```

**AI Model Loading Issues:**
- Ensure 8GB+ RAM available
- Check internet connection for model downloads
- Models are cached in `/app/model_cache` after first run

**Redis Connection Issues:**
```bash
# Check Redis container
docker logs redis-moderation

# Restart Redis
docker-compose restart redis-stack
```

### Performance Issues

**Slow Processing:**
- Check available RAM (AI models need ~4GB)
- Monitor Docker Desktop resource usage
- Reduce batch sizes in config.py

**High Memory Usage:**
- Restart containers periodically
- Clear Redis cache: `docker exec -it redis-moderation redis-cli FLUSHALL`

## 📝 Logs and Monitoring

### View System Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f redis-stack
```

### Monitor Redis
- Use Redis Insight at http://localhost:8001
- View keys, streams, and performance metrics
- Monitor memory usage and connection counts

### Monitor API Performance
- API docs with testing interface: http://localhost:8000/docs
- Health endpoint: http://localhost:8000/health
- Dashboard analytics show processing metrics

## 🛑 Shutdown

```bash
# Stop all services
docker-compose down

# Remove volumes (clears all data)
docker-compose down -v

# Remove images (for clean reinstall)
docker-compose down --rmi all
```

## 📞 Support

If you encounter issues:

1. Check the troubleshooting section above
2. Review Docker Desktop logs
3. Ensure all prerequisites are met
4. Try a clean restart of all services

## 🎯 Success Criteria Checklist

- [ ] All services start without errors
- [ ] Dashboard loads at http://localhost:8501
- [ ] API documentation accessible at http://localhost:8000/docs
- [ ] Content submission works through dashboard
- [ ] Live dashboard shows real-time updates
- [ ] Demo scenarios execute successfully
- [ ] AI models detect toxicity, spam, and patterns
- [ ] User reputation system functions correctly
- [ ] Performance metrics show acceptable speeds
- [ ] Redis features (Streams, Search, TimeSeries) operational
