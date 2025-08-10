# 🛡️ AI Content Moderation System

A real-time content moderation platform using Redis + AI that processes text/image content, maintains user reputation scores, and provides coordinated attack detection.

## 🚀 Features

- **Multi-Model AI**: Toxicity detection, NSFW filtering, spam detection
- **Real-time Processing**: Redis Streams for high-throughput content processing
- **User Reputation**: Dynamic scoring system with moderation adjustments
- **Pattern Detection**: Vector similarity for coordinated attack detection
- **Live Dashboard**: Streamlit interface with real-time analytics
- **Admin Interface**: Human review and override capabilities

## 🏗️ Architecture

- **Backend**: FastAPI with Redis Stack integration
- **AI Models**: Pre-trained Hugging Face Transformers
- **Frontend**: Streamlit dashboard with Plotly charts
- **Database**: Redis with Search, TimeSeries, JSON, Streams modules

## 📦 Redis Features Used

- **RedisJSON**: Content and user profile storage
- **RedisSearch**: Vector similarity for spam detection
- **RedisTimeSeries**: Real-time analytics and metrics
- **Redis Streams**: Content processing pipeline
- **Pub/Sub**: Live dashboard updates
- **Sorted Sets**: User reputation leaderboards
- **Hashes**: AI model results caching

## 🚀 Quick Start

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Start Redis Stack**:
   ```bash
   docker-compose up -d
   ```

3. **Run Backend**:
   ```bash
   cd backend
   python main.py
   ```

4. **Run Frontend**:
   ```bash
   cd frontend
   streamlit run dashboard.py
   ```

5. **Access Application**:
   - Dashboard: http://localhost:8501
   - API Docs: http://localhost:8000/docs
   - Redis Insight: http://localhost:8001

## 🎮 Demo Scenarios

1. **Individual Moderation**: Submit various content types and see AI decisions
2. **Coordinated Attacks**: Simulate spam rings and see pattern detection
3. **User Reputation**: Watch reputation scores affect moderation decisions
4. **Performance Testing**: Load test with 1000+ items and see Redis performance

## 🔧 Configuration

- AI model thresholds in `backend/config.py`
- Redis connection settings in `backend/redis_client.py`
- Dashboard layout in `frontend/dashboard.py`

## 📊 Performance Targets

- **Throughput**: 100+ items/second
- **Response Time**: <500ms average
- **Cache Hit Rate**: 60%+ after warmup
- **Queue Delay**: <2 seconds

## 🛠️ Development

- Backend API: FastAPI with automatic OpenAPI docs
- Frontend: Streamlit with real-time WebSocket updates
- Testing: Demo data and scenarios included
- Monitoring: Built-in performance metrics and health checks
