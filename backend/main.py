from fastapi import FastAPI, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import asyncio
import json
from datetime import datetime
import uvicorn

# Try to import full Redis and AI models, fallback to simple versions
try:
    from .redis_client import RedisClient
    from .ai_models import AIModelManager
    print("✅ Using full Redis Stack and AI models")
    USING_FULL_STACK = True
except (ImportError, Exception) as e:
    print(f"⚠️  Full stack import failed: {e}")
    print("🔄 Falling back to simplified versions...")
    from .simple_redis import SimpleRedisClient as RedisClient
    from .simple_ai_models import SimpleAIModelManager as AIModelManager
    USING_FULL_STACK = False

from .content_processor import ContentProcessor
from .demo_data import DemoDataGenerator

# Pydantic models for API
class ContentSubmission(BaseModel):
    text: str
    user_id: str
    content_type: str = "text"
    source: str = "api"
    image_path: Optional[str] = None

class AdminReview(BaseModel):
    content_id: str
    decision: str  # "approve", "reject", "escalate"
    reviewer_id: str
    notes: Optional[str] = None

class DemoRequest(BaseModel):
    scenario: str  # "spam_attack", "user_behavior", "performance_test"
    parameters: Optional[Dict[str, Any]] = {}

# Initialize FastAPI app
app = FastAPI(
    title="AI Content Moderation System",
    description="Real-time content moderation using Redis + AI",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances - Initialize with error handling
try:
    redis_client = RedisClient()
    ai_manager = AIModelManager()
    print("✅ Redis and AI models initialized successfully")
except Exception as e:
    print(f"⚠️  Redis/AI initialization failed: {e}")
    print("🔄 Falling back to simplified versions...")
    # Re-import simplified versions if the full stack failed during initialization
    from .simple_redis import SimpleRedisClient
    from .simple_ai_models import SimpleAIModelManager
    redis_client = SimpleRedisClient()
    ai_manager = SimpleAIModelManager()
    USING_FULL_STACK = False

content_processor = ContentProcessor(redis_client, ai_manager)
demo_generator = DemoDataGenerator(redis_client)

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                pass

manager = ConnectionManager()

# Background task to start content consumer
@app.on_event("startup")
async def startup_event():
    """Initialize the application on startup"""
    try:
        # Initialize demo users
        await demo_generator.initialize_demo_users()
        
        # Start content processing consumer
        asyncio.create_task(content_processor.start_consumer("api_consumer"))
        
        # Start dashboard update broadcaster
        asyncio.create_task(dashboard_broadcaster())
        
        print("AI Content Moderation System started successfully!")
        
    except Exception as e:
        print(f"Startup error: {e}")

async def dashboard_broadcaster():
    """Broadcast Redis pub/sub updates to WebSocket connections"""
    try:
        pubsub = await redis_client.subscribe_dashboard_updates()
        if pubsub:
            for message in pubsub.listen():
                if message['type'] == 'message':
                    await manager.broadcast(message['data'])
    except Exception as e:
        print(f"Dashboard broadcaster error: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown"""
    content_processor.stop_consumer()
    print("Application shutdown complete")

# API Endpoints

@app.get("/")
async def root():
    """Root endpoint with system information"""
    return {
        "message": "AI Content Moderation System",
        "version": "1.0.0",
        "status": "running",
        "features": [
            "Real-time content processing",
            "Multi-model AI analysis",
            "User reputation system",
            "Coordinated attack detection",
            "Live dashboard updates"
        ]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint with system status"""
    redis_health = await redis_client.health_check()
    return {
        "status": "healthy" if redis_health["connected"] else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "mode": "full_stack" if USING_FULL_STACK else "simplified",
        "redis": redis_health,
        "ai_models_loaded": len(ai_manager.models),
        "message": "Using Redis Stack + Full AI models" if USING_FULL_STACK else "Using in-memory Redis + Simple AI models"
    }

@app.post("/api/content/submit")
async def submit_content(content: ContentSubmission, background_tasks: BackgroundTasks):
    """Submit content for moderation"""
    try:
        content_data = {
            "text": content.text,
            "user_id": content.user_id,
            "type": content.content_type,
            "source": content.source
        }
        
        if content.image_path:
            content_data["image_path"] = content.image_path
        
        result = await content_processor.submit_content(content_data)
        
        return {
            "success": True,
            "data": result,
            "message": "Content submitted for moderation"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/content/{content_id}/status")
async def get_content_status(content_id: str):
    """Get the status of submitted content"""
    try:
        status = await content_processor.get_content_status(content_id)
        
        if "error" in status:
            raise HTTPException(status_code=404, detail=status["error"])
        
        return {
            "success": True,
            "data": status
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/admin/review/{content_id}")
async def admin_review(content_id: str, review: AdminReview):
    """Admin review and override of content decisions"""
    try:
        # Get current content
        content_data = await redis_client.get_content(content_id)
        if not content_data:
            raise HTTPException(status_code=404, detail="Content not found")
        
        # Update with admin decision
        content_data["admin_review"] = {
            "decision": review.decision,
            "reviewer_id": review.reviewer_id,
            "notes": review.notes,
            "timestamp": datetime.utcnow().isoformat()
        }
        content_data["final_status"] = review.decision
        
        # Store updated content
        await redis_client.store_content(content_id, content_data)
        
        # Update user reputation if overriding AI decision
        original_decision = content_data.get("final_decision", {}).get("decision")
        if original_decision != review.decision:
            user_id = content_data.get("user_id")
            if user_id:
                # Adjust reputation based on override
                if review.decision == "approve" and original_decision == "flagged":
                    await redis_client.update_user_reputation(user_id, 30)  # Restore points
                elif review.decision == "reject" and original_decision == "approved":
                    await redis_client.update_user_reputation(user_id, -50)  # Penalty
        
        # Publish dashboard update
        await redis_client.publish_dashboard_update({
            "type": "admin_review",
            "content_id": content_id,
            "decision": review.decision,
            "reviewer_id": review.reviewer_id,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        return {
            "success": True,
            "message": "Admin review completed",
            "data": {
                "content_id": content_id,
                "decision": review.decision,
                "reviewer": review.reviewer_id
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/analytics/dashboard")
async def get_dashboard_data():
    """Get dashboard analytics data"""
    try:
        # Get processing stats
        processing_stats = await content_processor.get_processing_stats()
        
        # Get reputation leaderboard
        leaderboard = await redis_client.get_reputation_leaderboard(10)
        
        # Get recent metrics
        current_time = int(datetime.utcnow().timestamp() * 1000)
        one_hour_ago = current_time - (60 * 60 * 1000)
        
        metrics = {}
        metric_names = ["content_submitted", "content_processed", "decision_approved", "decision_flagged", "decision_blocked"]
        
        for metric_name in metric_names:
            try:
                metric_data = await redis_client.get_metric_range(metric_name, one_hour_ago, current_time)
                metrics[metric_name] = len(metric_data)
            except:
                metrics[metric_name] = 0
        
        # Get Redis health
        redis_health = await redis_client.health_check()
        
        return {
            "success": True,
            "data": {
                "processing_stats": processing_stats,
                "metrics": metrics,
                "leaderboard": leaderboard,
                "system_health": redis_health,
                "timestamp": datetime.utcnow().isoformat()
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/user/{user_id}/reputation")
async def get_user_reputation(user_id: str):
    """Get user reputation and history"""
    try:
        reputation_data = await redis_client.get_user_reputation(user_id)
        
        return {
            "success": True,
            "data": reputation_data
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/analytics/metrics/{metric_name}")
async def get_metric_history(metric_name: str, hours: int = 24):
    """Get historical data for a specific metric"""
    try:
        current_time = int(datetime.utcnow().timestamp() * 1000)
        start_time = current_time - (hours * 60 * 60 * 1000)
        
        metric_data = await redis_client.get_metric_range(metric_name, start_time, current_time)
        
        return {
            "success": True,
            "data": {
                "metric_name": metric_name,
                "time_range_hours": hours,
                "data_points": [{"timestamp": ts, "value": value} for ts, value in metric_data]
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Demo endpoints
@app.post("/api/demo/reset")
async def reset_demo_data():
    """Reset all demo data"""
    try:
        success = await demo_generator.reset_demo_data()
        if success:
            # Reinitialize demo users
            await demo_generator.initialize_demo_users()
        
        return {
            "success": success,
            "message": "Demo data reset completed" if success else "Failed to reset demo data"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/demo/generate")
async def generate_demo_content(demo_request: DemoRequest):
    """Generate demo content for testing scenarios"""
    try:
        scenario = demo_request.scenario
        params = demo_request.parameters or {}
        
        if scenario == "spam_attack":
            attack_size = params.get("size", 20)
            content_items = await demo_generator.simulate_spam_attack(attack_size)
        
        elif scenario == "user_behavior":
            user_id = params.get("user_id", "alice_trusted")
            content_count = params.get("count", 10)
            content_items = await demo_generator.simulate_user_behavior(user_id, content_count)
        
        elif scenario == "performance_test":
            count = params.get("count", 1000)
            content_items = await demo_generator.create_performance_test_data(count)
        
        elif scenario == "mixed_content":
            count = params.get("count", 100)
            content_items = await demo_generator.generate_demo_content(count)
        
        else:
            raise HTTPException(status_code=400, detail=f"Unknown scenario: {scenario}")
        
        # Submit all content for processing
        submitted_content = []
        for content_data in content_items:
            result = await content_processor.submit_content(content_data)
            submitted_content.append(result)
        
        return {
            "success": True,
            "data": {
                "scenario": scenario,
                "content_generated": len(content_items),
                "submitted_for_processing": len(submitted_content)
            },
            "message": f"Generated {len(content_items)} items for scenario: {scenario}"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/demo/stats")
async def get_demo_stats():
    """Get demo data statistics"""
    try:
        stats = await demo_generator.get_demo_stats()
        
        return {
            "success": True,
            "data": stats
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# WebSocket endpoint for real-time updates
@app.websocket("/ws/dashboard")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time dashboard updates"""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and handle incoming messages
            data = await websocket.receive_text()
            # Echo back or handle client messages if needed
            await manager.send_personal_message(f"Echo: {data}", websocket)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
