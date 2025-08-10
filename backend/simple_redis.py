"""
In-memory Redis alternative for development (no Docker required)
"""
import asyncio
import json
import time
import random
from typing import Dict, List, Any, Optional
from datetime import datetime
from collections import defaultdict, deque

class InMemoryRedis:
    def __init__(self):
        self.data = {}
        self.streams = defaultdict(deque)
        self.pubsub_channels = defaultdict(list)
        self.sorted_sets = defaultdict(dict)
        self.timeseries = defaultdict(list)
        print("✅ Using in-memory Redis alternative (no Docker required)")
    
    def set(self, key: str, value: str):
        self.data[key] = value
        return True
    
    def get(self, key: str):
        return self.data.get(key)
    
    def hset(self, key: str, mapping: Dict):
        if key not in self.data:
            self.data[key] = {}
        self.data[key].update(mapping)
        return True
    
    def hgetall(self, key: str):
        return self.data.get(key, {})
    
    def expire(self, key: str, seconds: int):
        # Simple implementation - not actually expiring for demo
        return True
    
    def delete(self, *keys):
        for key in keys:
            self.data.pop(key, None)
        return len(keys)
    
    def ping(self):
        return True
    
    def info(self):
        return {
            "redis_version": "7.0.0-memory",
            "used_memory_human": f"{len(str(self.data))} bytes",
            "connected_clients": 1,
            "total_commands_processed": 100
        }
    
    # JSON operations
    def json(self):
        return self
    
    def set(self, key: str, path: str, data: Any):
        if path == "$" or path == ".":
            self.data[key] = data
        return True
    
    def get(self, key: str, path: str = "."):
        return self.data.get(key)
    
    # Sorted sets for reputation
    def zadd(self, key: str, mapping: Dict):
        if key not in self.sorted_sets:
            self.sorted_sets[key] = {}
        self.sorted_sets[key].update(mapping)
        return len(mapping)
    
    def zincrby(self, key: str, amount: float, member: str):
        if key not in self.sorted_sets:
            self.sorted_sets[key] = {}
        current = self.sorted_sets[key].get(member, 0)
        new_score = current + amount
        self.sorted_sets[key][member] = new_score
        return new_score
    
    def zscore(self, key: str, member: str):
        return self.sorted_sets.get(key, {}).get(member)
    
    def zrevrange(self, key: str, start: int, end: int, withscores: bool = False):
        if key not in self.sorted_sets:
            return []
        
        items = list(self.sorted_sets[key].items())
        items.sort(key=lambda x: x[1], reverse=True)
        
        if end == -1:
            end = len(items)
        else:
            end = end + 1
            
        result = items[start:end]
        
        if withscores:
            return result
        else:
            return [item[0] for item in result]
    
    # Lists for violations
    def lpush(self, key: str, value: str):
        if key not in self.data:
            self.data[key] = []
        self.data[key].insert(0, value)
        return len(self.data[key])
    
    def lrange(self, key: str, start: int, end: int):
        if key not in self.data:
            return []
        return self.data[key][start:end+1 if end != -1 else None]
    
    def ltrim(self, key: str, start: int, end: int):
        if key in self.data:
            self.data[key] = self.data[key][start:end+1]
        return True
    
    # Streams (simplified)
    def xadd(self, stream: str, data: Dict, maxlen: int = None):
        message_id = f"{int(time.time() * 1000)}-0"
        message = {"id": message_id, "data": data}
        self.streams[stream].append(message)
        
        if maxlen and len(self.streams[stream]) > maxlen:
            self.streams[stream].popleft()
        
        return message_id
    
    def xgroup_create(self, stream: str, group: str, id: str = "0", mkstream: bool = False):
        # Simplified - just return success
        return True
    
    def xreadgroup(self, group: str, consumer: str, streams: Dict, count: int = 1, block: int = None):
        # Simplified - return some messages from streams
        result = []
        for stream_name, _ in streams.items():
            if stream_name in self.streams and self.streams[stream_name]:
                messages = []
                for i in range(min(count, len(self.streams[stream_name]))):
                    msg = self.streams[stream_name].popleft()
                    messages.append((msg["id"], msg["data"]))
                
                if messages:
                    result.append((stream_name, messages))
        
        return result
    
    def xinfo_stream(self, stream: str):
        return {
            "length": len(self.streams.get(stream, [])),
            "last-generated-id": f"{int(time.time() * 1000)}-0",
            "groups": []
        }
    
    def xack(self, stream: str, group: str, message_id: str):
        return 1
    
    # Pub/Sub
    def publish(self, channel: str, message: str):
        # Store for demo purposes
        if channel not in self.pubsub_channels:
            self.pubsub_channels[channel] = []
        self.pubsub_channels[channel].append({
            "timestamp": datetime.utcnow().isoformat(),
            "message": message
        })
        return 1
    
    def pubsub(self):
        return MockPubSub()
    
    # TimeSeries (simplified)
    def execute_command(self, *args):
        command = args[0] if args else ""
        
        if command == "TS.CREATE":
            metric_name = args[1]
            self.timeseries[metric_name] = []
            return True
        
        elif command == "TS.ADD":
            metric_name = args[1]
            timestamp = args[2]
            value = args[3]
            self.timeseries[metric_name].append((timestamp, value))
            return True
        
        elif command == "TS.RANGE":
            metric_name = args[1]
            from_time = args[2]
            to_time = args[3]
            return self.timeseries.get(metric_name, [])
        
        elif command.startswith("FT."):
            # Vector search operations - simplified
            return ["OK"]
        
        return True
    
    def keys(self, pattern: str):
        """Get keys matching pattern"""
        if pattern == "*":
            return list(self.data.keys())
        
        # Simple pattern matching
        import fnmatch
        return [key for key in self.data.keys() if fnmatch.fnmatch(key, pattern)]


class MockPubSub:
    def __init__(self):
        self.subscribed_channels = []
    
    def subscribe(self, channel: str):
        self.subscribed_channels.append(channel)
    
    def listen(self):
        # Return mock messages
        return [
            {"type": "subscribe", "channel": "dashboard_updates"},
            {"type": "message", "channel": "dashboard_updates", "data": '{"test": "message"}'}
        ]


class SimpleRedisClient:
    def __init__(self):
        self.redis = InMemoryRedis()
        self.redis_binary = InMemoryRedis()
        print("✅ Simple Redis client initialized")
    
    async def health_check(self) -> Dict[str, Any]:
        """Check Redis connection"""
        try:
            return {
                "connected": True,
                "redis_version": "7.0.0-memory",
                "used_memory": "1MB",
                "connected_clients": 1,
                "total_commands_processed": 100
            }
        except Exception as e:
            return {"connected": False, "error": str(e)}
    
    # Implement all the methods from redis_client.py but simplified
    async def store_content(self, content_id: str, content_data: Dict[str, Any]) -> bool:
        try:
            content_data["timestamp"] = datetime.utcnow().isoformat()
            self.redis.json().set(f"content:{content_id}", "$", content_data)
            return True
        except Exception as e:
            print(f"Error storing content: {e}")
            return False
    
    async def get_content(self, content_id: str) -> Optional[Dict[str, Any]]:
        try:
            return self.redis.json().get(f"content:{content_id}")
        except Exception as e:
            print(f"Error getting content: {e}")
            return None
    
    async def add_to_moderation_stream(self, content_id: str, content_data: Dict[str, Any]) -> str:
        try:
            stream_data = {
                "content_id": content_id,
                "content_type": content_data.get("type", "text"),
                "user_id": content_data.get("user_id", "unknown"),
                "priority": content_data.get("priority", "normal")
            }
            
            message_id = self.redis.xadd("moderation_stream", stream_data, maxlen=10000)
            return message_id
        except Exception as e:
            print(f"Error adding to stream: {e}")
            return None
    
    async def read_from_moderation_stream(self, consumer_name: str, count: int = 10) -> List[Dict]:
        try:
            messages = self.redis.xreadgroup(
                "moderation_consumers",
                consumer_name,
                {"moderation_stream": ">"},
                count=count,
                block=1000
            )
            return messages
        except Exception as e:
            print(f"Error reading from stream: {e}")
            return []
    
    async def update_user_reputation(self, user_id: str, points: int) -> int:
        try:
            new_score = self.redis.zincrby("user_reputation", points, user_id)
            
            # Store history
            timestamp = datetime.utcnow().isoformat()
            self.redis.lpush(f"user_violations:{user_id}", json.dumps({
                "timestamp": timestamp,
                "points_change": points,
                "new_score": new_score
            }))
            
            return int(new_score)
        except Exception as e:
            print(f"Error updating reputation: {e}")
            return 0
    
    async def get_user_reputation(self, user_id: str) -> Dict[str, Any]:
        try:
            score = self.redis.zscore("user_reputation", user_id) or 1000
            violations = self.redis.lrange(f"user_violations:{user_id}", 0, -1)
            
            parsed_violations = []
            for v in violations:
                if v:
                    try:
                        parsed_violations.append(json.loads(v))
                    except (json.JSONDecodeError, TypeError) as e:
                        print(f"Error parsing violation data: {e}")
                        continue
            
            return {
                "user_id": user_id,
                "current_score": int(score),
                "violations": parsed_violations
            }
        except Exception as e:
            print(f"Error getting reputation: {e}")
            return {"user_id": user_id, "current_score": 1000, "violations": []}
    
    async def get_reputation_leaderboard(self, top_n: int = 100) -> List[Dict]:
        try:
            leaders = self.redis.zrevrange("user_reputation", 0, top_n-1, withscores=True)
            return [{"user_id": user, "score": int(score)} for user, score in leaders]
        except Exception as e:
            print(f"Error getting leaderboard: {e}")
            return []
    
    async def record_metric(self, metric_name: str, value: float, timestamp: Optional[int] = None):
        try:
            if timestamp is None:
                timestamp = int(datetime.utcnow().timestamp() * 1000)
            
            self.redis.execute_command("TS.CREATE", metric_name, "RETENTION", 604800000)
            self.redis.execute_command("TS.ADD", metric_name, timestamp, value)
            return True
        except Exception as e:
            print(f"Error recording metric: {e}")
            return False
    
    async def get_metric_range(self, metric_name: str, from_time: int, to_time: int) -> List[tuple]:
        try:
            result = self.redis.execute_command("TS.RANGE", metric_name, from_time, to_time)
            return [(int(ts), float(value)) for ts, value in result]
        except Exception as e:
            print(f"Error getting metric range: {e}")
            return []
    
    async def publish_dashboard_update(self, update_data: Dict[str, Any]):
        try:
            self.redis.publish("dashboard_updates", json.dumps(update_data))
            return True
        except Exception as e:
            print(f"Error publishing update: {e}")
            return False
    
    async def subscribe_dashboard_updates(self):
        try:
            return self.redis.pubsub()
        except Exception as e:
            print(f"Error subscribing to updates: {e}")
            return None

    async def store_content_vector(self, content_id: str, user_id: str, embedding, content_hash: str):
        """Store content embedding for similarity search (simplified implementation)"""
        try:
            vector_key = f"vector:{content_id}"
            
            # For the simplified version, just store metadata without actual vector operations
            self.redis.hset(vector_key, {
                "user_id": user_id,
                "content_hash": content_hash,
                "timestamp": datetime.utcnow().isoformat(),
                "vector_length": len(embedding) if hasattr(embedding, '__len__') else 0
            })
            
            return True
        except Exception as e:
            print(f"Error storing content vector: {e}")
            return False
