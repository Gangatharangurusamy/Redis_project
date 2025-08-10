"""
Simple backend without AI models for quick testing
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional
import uuid
import time
from datetime import datetime
import random

# Simple data storage
content_store = {}
user_reputation = {}

app = FastAPI(
    title="AI Content Moderation System (Simple Mode)",
    description="Basic content moderation without AI models",
    version="1.0.0-simple"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ContentSubmission(BaseModel):
    text: str
    user_id: str
    content_type: str = "text"
    source: str = "api"

# Simple moderation rules
def simple_moderate(text: str) -> Dict[str, Any]:
    """Simple rule-based moderation"""
    text_lower = text.lower()
    
    # Toxic keywords
    toxic_keywords = ["hate", "stupid", "idiot", "kill", "die", "horrible"]
    toxicity_score = sum(1 for word in toxic_keywords if word in text_lower) / 10
    
    # Spam keywords  
    spam_keywords = ["free money", "click here", "buy now", "limited time"]
    spam_score = sum(1 for phrase in spam_keywords if phrase in text_lower) / 4
    
    # Overall decision
    if toxicity_score > 0.3 or spam_score > 0.5:
        decision = "flagged"
    elif len(text) > 1000 or text.count('!') > 5:
        decision = "flagged" 
    else:
        decision = "approved"
    
    return {
        "decision": decision,
        "toxicity_score": toxicity_score,
        "spam_score": spam_score,
        "confidence": max(toxicity_score, spam_score)
    }

@app.get("/")
async def root():
    return {
        "message": "AI Content Moderation System - Simple Mode",
        "version": "1.0.0-simple",
        "mode": "Simple (No AI/Redis)",
        "features": ["Basic rule-based moderation", "In-memory storage"]
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "mode": "simple", 
        "redis_connected": False,
        "ai_models_loaded": 0,
        "content_count": len(content_store)
    }

@app.post("/api/content/submit")
async def submit_content(content: ContentSubmission):
    """Submit content for simple moderation"""
    content_id = str(uuid.uuid4())
    
    # Simple moderation
    start_time = time.time()
    moderation_result = simple_moderate(content.text)
    processing_time = time.time() - start_time
    
    # Store content
    content_data = {
        "id": content_id,
        "text": content.text,
        "user_id": content.user_id,
        "content_type": content.content_type,
        "submitted_at": datetime.utcnow().isoformat(),
        "processed_at": datetime.utcnow().isoformat(),
        "status": moderation_result["decision"],
        "moderation_result": moderation_result,
        "processing_time": processing_time
    }
    
    content_store[content_id] = content_data
    
    # Update user reputation
    if content.user_id not in user_reputation:
        user_reputation[content.user_id] = 1000
    
    if moderation_result["decision"] == "approved":
        user_reputation[content.user_id] += random.randint(10, 30)
    else:
        user_reputation[content.user_id] -= random.randint(20, 50)
    
    return {
        "content_id": content_id,
        "status": moderation_result["decision"],
        "processing_time": processing_time,
        "message": "Content processed in simple mode"
    }

@app.get("/api/content/{content_id}/status")
async def get_content_status(content_id: str):
    """Get content status"""
    if content_id not in content_store:
        raise HTTPException(status_code=404, detail="Content not found")
    
    return content_store[content_id]

@app.get("/api/user/{user_id}/reputation")
async def get_user_reputation(user_id: str):
    """Get user reputation"""
    score = user_reputation.get(user_id, 1000)
    return {
        "user_id": user_id,
        "current_score": score,
        "violations": []  # Simplified
    }

@app.get("/api/analytics/dashboard")
async def get_dashboard_data():
    """Get dashboard data"""
    total_content = len(content_store)
    approved = sum(1 for c in content_store.values() if c["status"] == "approved")
    flagged = sum(1 for c in content_store.values() if c["status"] == "flagged")
    
    return {
        "processing_stats": {
            "total_processed": total_content,
            "queue_length": 0
        },
        "metrics": {
            "content_processed": total_content,
            "decision_approved": approved,
            "decision_flagged": flagged,
            "decision_blocked": 0
        },
        "leaderboard": [
            {"user_id": user_id, "score": score} 
            for user_id, score in sorted(user_reputation.items(), 
                                       key=lambda x: x[1], reverse=True)[:10]
        ],
        "system_health": {
            "connected": True,
            "mode": "simple"
        }
    }

@app.post("/api/demo/generate")
async def generate_demo_content(demo_request: Dict[str, Any]):
    """Generate demo content"""
    scenario = demo_request.get("scenario", "mixed_content")
    params = demo_request.get("parameters", {})
    
    demo_texts = {
        "clean": ["Great weather today!", "Love this new restaurant!"],
        "toxic": ["You're all stupid idiots!", "I hate everyone here!"],
        "spam": ["FREE MONEY CLICK HERE!", "Buy now limited time!"],
    }
    
    count = params.get("count", 10) if scenario != "spam_attack" else params.get("size", 20)
    
    generated = []
    for i in range(count):
        if scenario == "spam_attack":
            text = random.choice(demo_texts["spam"]) + f" #{i}"
        else:
            category = random.choice(["clean", "toxic", "spam"])
            text = random.choice(demo_texts[category]) + f" #{i}"
        
        # Submit content
        content_id = str(uuid.uuid4())
        moderation_result = simple_moderate(text)
        
        content_data = {
            "id": content_id,
            "text": text,
            "user_id": f"demo_user_{i % 5}",
            "status": moderation_result["decision"],
            "submitted_at": datetime.utcnow().isoformat()
        }
        
        content_store[content_id] = content_data
        generated.append(content_id)
    
    return {
        "success": True,
        "data": {
            "scenario": scenario,
            "content_generated": len(generated),
            "submitted_for_processing": len(generated)
        }
    }

@app.post("/api/demo/reset")
async def reset_demo_data():
    """Reset demo data"""
    global content_store, user_reputation
    content_store.clear()
    user_reputation.clear()
    
    return {
        "success": True,
        "message": "Demo data reset completed"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
