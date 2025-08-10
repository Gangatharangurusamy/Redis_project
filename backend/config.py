import os
from typing import Dict, Any

# Redis Configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
REDIS_DECODE_RESPONSES = True

# AI Model Configuration
AI_MODELS = {
    "toxicity": {
        "model_name": "unitary/toxic-bert",
        "threshold": 0.7,
        "cache_ttl": 86400  # 24 hours
    },
    "nsfw": {
        "model_name": "Falconsai/nsfw_image_detection", 
        "threshold": 0.8,
        "cache_ttl": 86400
    },
    "embeddings": {
        "model_name": "sentence-transformers/all-MiniLM-L6-v2",
        "cache_ttl": 604800  # 7 days
    }
}

# User Reputation Configuration
REPUTATION_CONFIG = {
    "starting_score": 1000,
    "content_approved": {"min": 10, "max": 50},
    "content_flagged": {"min": -20, "max": -100},
    "thresholds": {
        "trusted": 900,
        "normal": 500,
        "watched": 200,
        "restricted": 0
    }
}

# Spam Detection Configuration
SPAM_CONFIG = {
    "similarity_threshold": 0.85,
    "coordinated_attack_threshold": 5,
    "time_window": 3600,  # 1 hour
    "vector_dimension": 384
}

# Processing Configuration
PROCESSING_CONFIG = {
    "max_queue_size": 10000,
    "batch_size": 100,
    "consumer_group": "moderation_consumers",
    "stream_max_len": 100000
}

# Dashboard Configuration
DASHBOARD_CONFIG = {
    "update_interval": 5,  # seconds
    "metrics_retention": 7 * 24 * 3600,  # 7 days
    "leaderboard_size": 100
}

# Demo Data Configuration
DEMO_CONFIG = {
    "users_count": 100,
    "content_count": 1000,
    "spam_attack_size": 20
}
