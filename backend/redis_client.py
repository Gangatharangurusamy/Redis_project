import redis
import json
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import numpy as np
from .config import REDIS_URL, PROCESSING_CONFIG, SPAM_CONFIG

class RedisClient:
    def __init__(self):
        self.redis = redis.from_url(REDIS_URL, decode_responses=True)
        self.redis_binary = redis.from_url(REDIS_URL, decode_responses=False)
        self.initialize_indexes()
    
    def initialize_indexes(self):
        """Initialize Redis Search indexes for vector similarity"""
        try:
            # Create vector index for content similarity
            self.redis.execute_command(
                "FT.CREATE", "content_vectors",
                "ON", "HASH",
                "PREFIX", "1", "vector:",
                "SCHEMA",
                "embedding", "VECTOR", "FLAT", "6",
                "TYPE", "FLOAT32",
                "DIM", str(SPAM_CONFIG["vector_dimension"]),
                "DISTANCE_METRIC", "COSINE",
                "user_id", "TEXT",
                "timestamp", "NUMERIC",
                "content_hash", "TEXT"
            )
        except redis.ResponseError as e:
            if "Index already exists" not in str(e):
                print(f"Error creating vector index: {e}")
    
    # Content Storage Methods
    async def store_content(self, content_id: str, content_data: Dict[str, Any]) -> bool:
        """Store content in RedisJSON"""
        try:
            content_data["timestamp"] = datetime.utcnow().isoformat()
            self.redis.json().set(f"content:{content_id}", "$", content_data)
            return True
        except Exception as e:
            print(f"Error storing content: {e}")
            return False
    
    async def get_content(self, content_id: str) -> Optional[Dict[str, Any]]:
        """Get content from RedisJSON"""
        try:
            return self.redis.json().get(f"content:{content_id}")
        except Exception as e:
            print(f"Error getting content: {e}")
            return None
    
    # AI Results Caching
    async def cache_ai_result(self, content_hash: str, model_name: str, result: Dict[str, Any], ttl: int = 86400):
        """Cache AI model results"""
        try:
            cache_key = f"ai_cache:{content_hash}:{model_name}"
            self.redis.hset(cache_key, mapping=result)
            self.redis.expire(cache_key, ttl)
            return True
        except Exception as e:
            print(f"Error caching AI result: {e}")
            return False
    
    async def get_cached_ai_result(self, content_hash: str, model_name: str) -> Optional[Dict[str, Any]]:
        """Get cached AI results"""
        try:
            cache_key = f"ai_cache:{content_hash}:{model_name}"
            result = self.redis.hgetall(cache_key)
            return result if result else None
        except Exception as e:
            print(f"Error getting cached result: {e}")
            return None
    
    # Redis Streams for Processing
    async def add_to_moderation_stream(self, content_id: str, content_data: Dict[str, Any]) -> str:
        """Add content to moderation stream"""
        try:
            stream_data = {
                "content_id": content_id,
                "content_type": content_data.get("type", "text"),
                "user_id": content_data.get("user_id", "unknown"),
                "priority": content_data.get("priority", "normal")
            }
            
            message_id = self.redis.xadd(
                "moderation_stream", 
                stream_data,
                maxlen=PROCESSING_CONFIG["stream_max_len"]
            )
            return message_id
        except Exception as e:
            print(f"Error adding to stream: {e}")
            return None
    
    async def read_from_moderation_stream(self, consumer_name: str, count: int = 10) -> List[Dict]:
        """Read from moderation stream"""
        try:
            # Create consumer group if it doesn't exist
            try:
                self.redis.xgroup_create(
                    "moderation_stream", 
                    PROCESSING_CONFIG["consumer_group"], 
                    id="0", 
                    mkstream=True
                )
            except redis.ResponseError:
                pass  # Group already exists
            
            # Read messages
            messages = self.redis.xreadgroup(
                PROCESSING_CONFIG["consumer_group"],
                consumer_name,
                {"moderation_stream": ">"},
                count=count,
                block=1000
            )
            
            return messages
        except Exception as e:
            print(f"Error reading from stream: {e}")
            return []
    
    # User Reputation Management
    async def update_user_reputation(self, user_id: str, points: int) -> int:
        """Update user reputation score"""
        try:
            new_score = self.redis.zincrby("user_reputation", points, user_id)
            
            # Store reputation history
            timestamp = datetime.utcnow().isoformat()
            self.redis.lpush(f"user_violations:{user_id}", json.dumps({
                "timestamp": timestamp,
                "points_change": points,
                "new_score": new_score
            }))
            
            # Keep only recent violations (last 100)
            self.redis.ltrim(f"user_violations:{user_id}", 0, 99)
            
            return int(new_score)
        except Exception as e:
            print(f"Error updating reputation: {e}")
            return 0
    
    async def get_user_reputation(self, user_id: str) -> Dict[str, Any]:
        """Get user reputation and history"""
        try:
            score = self.redis.zscore("user_reputation", user_id) or 1000
            violations = self.redis.lrange(f"user_violations:{user_id}", 0, -1)
            
            return {
                "user_id": user_id,
                "current_score": int(score),
                "violations": [json.loads(v) for v in violations]
            }
        except Exception as e:
            print(f"Error getting reputation: {e}")
            return {"user_id": user_id, "current_score": 1000, "violations": []}
    
    async def get_reputation_leaderboard(self, top_n: int = 100) -> List[Dict]:
        """Get top users by reputation"""
        try:
            leaders = self.redis.zrevrange("user_reputation", 0, top_n-1, withscores=True)
            return [{"user_id": user, "score": int(score)} for user, score in leaders]
        except Exception as e:
            print(f"Error getting leaderboard: {e}")
            return []
    
    # Vector Similarity for Spam Detection
    async def store_content_vector(self, content_id: str, user_id: str, embedding: np.ndarray, content_hash: str):
        """Store content embedding for similarity search"""
        try:
            vector_key = f"vector:{content_id}"
            
            # Convert numpy array to bytes
            embedding_bytes = embedding.astype(np.float32).tobytes()
            
            # Store in Redis hash
            self.redis_binary.hset(vector_key, mapping={
                b"embedding": embedding_bytes,
                b"user_id": user_id.encode(),
                b"timestamp": str(datetime.utcnow().timestamp()).encode(),
                b"content_hash": content_hash.encode()
            })
            
            return True
        except Exception as e:
            print(f"Error storing vector: {e}")
            return False
    
    async def find_similar_content(self, embedding: np.ndarray, threshold: float = 0.85, limit: int = 10) -> List[Dict]:
        """Find similar content using vector search"""
        try:
            # Convert embedding to query format
            embedding_bytes = embedding.astype(np.float32).tobytes()
            
            # Perform vector search
            query = f"*=>[KNN {limit} @embedding $vec_param AS similarity]"
            result = self.redis.execute_command(
                "FT.SEARCH", "content_vectors", query,
                "PARAMS", "2", "vec_param", embedding_bytes,
                "SORTBY", "similarity", "ASC",
                "DIALECT", "2"
            )
            
            # Parse results
            similar_items = []
            if len(result) > 1:
                for i in range(1, len(result), 2):
                    doc_id = result[i]
                    fields = result[i + 1]
                    
                    # Extract fields
                    field_dict = {}
                    for j in range(0, len(fields), 2):
                        field_dict[fields[j]] = fields[j + 1]
                    
                    similarity_score = float(field_dict.get("similarity", 1.0))
                    if similarity_score <= (1.0 - threshold):  # Cosine distance to similarity
                        similar_items.append({
                            "content_id": doc_id.replace("vector:", ""),
                            "user_id": field_dict.get("user_id", ""),
                            "similarity": 1.0 - similarity_score,
                            "timestamp": float(field_dict.get("timestamp", 0))
                        })
            
            return similar_items
        except Exception as e:
            print(f"Error finding similar content: {e}")
            return []
    
    # Analytics and Metrics (Redis TimeSeries)
    async def record_metric(self, metric_name: str, value: float, timestamp: Optional[int] = None):
        """Record a metric value in TimeSeries"""
        try:
            if timestamp is None:
                timestamp = int(datetime.utcnow().timestamp() * 1000)
            
            # Create TimeSeries if it doesn't exist
            try:
                self.redis.execute_command("TS.CREATE", metric_name, "RETENTION", 604800000)  # 7 days
            except redis.ResponseError:
                pass  # Already exists
            
            # Add data point
            self.redis.execute_command("TS.ADD", metric_name, timestamp, value)
            return True
        except Exception as e:
            print(f"Error recording metric: {e}")
            return False
    
    async def get_metric_range(self, metric_name: str, from_time: int, to_time: int) -> List[tuple]:
        """Get metric values for a time range"""
        try:
            result = self.redis.execute_command("TS.RANGE", metric_name, from_time, to_time)
            return [(int(ts), float(value)) for ts, value in result]
        except Exception as e:
            print(f"Error getting metric range: {e}")
            return []
    
    # Real-time Dashboard Updates (Pub/Sub)
    async def publish_dashboard_update(self, update_data: Dict[str, Any]):
        """Publish update to dashboard subscribers"""
        try:
            self.redis.publish("dashboard_updates", json.dumps(update_data))
            return True
        except Exception as e:
            print(f"Error publishing update: {e}")
            return False
    
    async def subscribe_dashboard_updates(self):
        """Subscribe to dashboard updates"""
        try:
            pubsub = self.redis.pubsub()
            pubsub.subscribe("dashboard_updates")
            return pubsub
        except Exception as e:
            print(f"Error subscribing to updates: {e}")
            return None
    
    # Health Check and Stats
    async def health_check(self) -> Dict[str, Any]:
        """Check Redis connection and get basic stats"""
        try:
            info = self.redis.info()
            return {
                "connected": True,
                "redis_version": info.get("redis_version"),
                "used_memory": info.get("used_memory_human"),
                "connected_clients": info.get("connected_clients"),
                "total_commands_processed": info.get("total_commands_processed")
            }
        except Exception as e:
            return {"connected": False, "error": str(e)}
