# 🛡️ AI Content Moderation System - Project Structure

```
Redis_project/
├── 📋 README.md                    # Project overview and features
├── 🔧 docker-compose.yml           # Docker orchestration
├── 📦 requirements.txt             # Combined Python dependencies
├── 📖 SETUP.md                     # Detailed setup instructions
├── 🧪 test_system.py               # Automated testing script
├── 🚀 start.sh                     # Linux/Mac startup script
├── 🚀 start.bat                    # Windows startup script
│
├── backend/                        # FastAPI Backend
│   ├── 📋 requirements.txt         # Backend dependencies
│   ├── 🐳 Dockerfile               # Backend container config
│   ├── ⚙️ config.py                # Configuration settings
│   ├── 🔗 redis_client.py          # Redis integration layer
│   ├── 🤖 ai_models.py             # AI model management
│   ├── ⚙️ content_processor.py     # Content processing pipeline
│   ├── 🎭 demo_data.py             # Demo data generation
│   └── 🚀 main.py                  # FastAPI application
│
└── frontend/                       # Streamlit Dashboard
    ├── 📋 requirements.txt         # Frontend dependencies
    ├── 🐳 Dockerfile               # Frontend container config
    └── 🎨 dashboard.py              # Streamlit application
```

## 🎯 Key Components

### 🔧 Backend Architecture
- **FastAPI**: High-performance REST API with automatic docs
- **Redis Stack**: Full Redis with Search, TimeSeries, JSON modules
- **AI Models**: Pre-trained Hugging Face transformers
- **Async Processing**: Redis Streams for scalable content processing

### 🎨 Frontend Features
- **Live Dashboard**: Real-time metrics and analytics
- **Content Review**: Submit and track content moderation
- **User Management**: Reputation scores and violation history
- **Demo Mode**: Interactive scenarios and testing tools

### 🔍 Redis Features Used
- **RedisJSON**: Content and user profile storage
- **RedisSearch**: Vector similarity for spam detection
- **RedisTimeSeries**: Real-time analytics and metrics
- **Redis Streams**: Content processing pipeline
- **Pub/Sub**: Live dashboard updates
- **Sorted Sets**: User reputation leaderboards
- **Hashes**: AI model result caching

### 🤖 AI Pipeline
1. **Content Submission** → Redis Stream
2. **AI Analysis** → Toxicity, NSFW, Spam detection
3. **Vector Storage** → Embedding for similarity search
4. **Decision Making** → Combined AI scores + user reputation
5. **Reputation Update** → Dynamic user scoring
6. **Real-time Updates** → Dashboard notifications

## 📊 Data Flow

```
Content Input → FastAPI → Redis Stream → AI Processing → Decision → Dashboard
     ↓              ↓           ↓             ↓           ↓         ↓
  Validation   Rate Limiting  Queuing    Model Inference  Storage  Updates
```

## 🎮 Demo Scenarios

1. **Individual Content**: Test single items with different characteristics
2. **Spam Attack**: Simulate coordinated attack with 20+ similar messages
3. **User Behavior**: Realistic posting patterns for different user types
4. **Performance Test**: High-volume processing (1000+ items)

## 🚀 Quick Start Commands

```bash
# Start everything
./start.sh          # Linux/Mac
start.bat           # Windows

# Manual Docker
docker-compose up -d

# Test system
python test_system.py

# View logs
docker-compose logs -f

# Stop system
docker-compose down
```

## 📈 Performance Targets
- **Throughput**: 100+ items/second
- **Response Time**: <500ms average
- **Cache Hit Rate**: 60%+ after warmup
- **Queue Processing**: <2 seconds delay
