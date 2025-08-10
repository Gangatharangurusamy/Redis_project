import asyncio
import json
from typing import Dict, Any, List
from datetime import datetime
import uuid
from .redis_client import RedisClient
from .ai_models import AIModelManager
from .config import PROCESSING_CONFIG, REPUTATION_CONFIG

class ContentProcessor:
    def __init__(self, redis_client=None, ai_manager=None):
        self.redis_client = redis_client or RedisClient()
        self.ai_manager = ai_manager or AIModelManager()
        self.is_running = False
    
    async def submit_content(self, content_data: Dict[str, Any]) -> Dict[str, Any]:
        """Submit content for moderation"""
        try:
            # Generate unique content ID
            content_id = str(uuid.uuid4())
            
            # Add timestamp and ID to content data
            content_data["id"] = content_id
            content_data["submitted_at"] = datetime.utcnow().isoformat()
            content_data["status"] = "pending"
            
            # Store content in Redis
            await self.redis_client.store_content(content_id, content_data)
            
            # Add to processing stream
            message_id = await self.redis_client.add_to_moderation_stream(content_id, content_data)
            
            # Record submission metric
            await self.redis_client.record_metric("content_submitted", 1)
            
            # Publish dashboard update
            await self.redis_client.publish_dashboard_update({
                "type": "content_submitted",
                "content_id": content_id,
                "user_id": content_data.get("user_id"),
                "timestamp": datetime.utcnow().isoformat()
            })
            
            return {
                "content_id": content_id,
                "message_id": message_id,
                "status": "submitted",
                "estimated_processing_time": "2-5 seconds"
            }
            
        except Exception as e:
            print(f"Error submitting content: {e}")
            return {"error": str(e), "status": "failed"}
    
    async def process_content(self, content_id: str) -> Dict[str, Any]:
        """Process a single piece of content through AI pipeline"""
        try:
            start_time = datetime.utcnow()
            
            # Get content data
            content_data = await self.redis_client.get_content(content_id)
            if not content_data:
                return {"error": "Content not found", "content_id": content_id}
            
            user_id = content_data.get("user_id", "unknown")
            content_type = content_data.get("type", "text")
            content_text = content_data.get("text", "")
            
            # Get user reputation
            user_rep_data = await self.redis_client.get_user_reputation(user_id)
            user_reputation = user_rep_data["current_score"]
            
            # Initialize AI analysis results
            ai_results = {}
            
            # Text analysis
            if content_text:
                # Toxicity detection
                toxicity_result = await self.ai_manager.analyze_toxicity(content_text)
                ai_results["toxicity"] = toxicity_result
                
                # Spam detection
                spam_result = await self.ai_manager.check_spam_similarity(content_text, user_id)
                ai_results["spam"] = spam_result
                
                # Store content embedding for future similarity checks
                if not spam_result.get("error"):
                    embedding = await self.ai_manager.generate_embedding(content_text)
                    content_hash = self.ai_manager.generate_content_hash(content_text)
                    await self.redis_client.store_content_vector(
                        content_id, user_id, embedding, content_hash
                    )
            
            # Image analysis
            if content_type == "image" and "image_path" in content_data:
                nsfw_result = await self.ai_manager.detect_nsfw(content_data["image_path"])
                ai_results["nsfw"] = nsfw_result
            
            # Combine AI scores for final decision
            final_decision = await self.ai_manager.combine_ai_scores(ai_results, user_reputation)
            
            # Update content with results
            content_data["ai_results"] = ai_results
            content_data["final_decision"] = final_decision
            content_data["processed_at"] = datetime.utcnow().isoformat()
            content_data["status"] = final_decision["decision"]
            
            # Calculate processing time
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            content_data["processing_time"] = processing_time
            
            # Store updated content
            await self.redis_client.store_content(content_id, content_data)
            
            # Update user reputation based on decision
            await self.update_user_reputation_from_decision(user_id, final_decision)
            
            # Record metrics
            await self.redis_client.record_metric("content_processed", 1)
            await self.redis_client.record_metric("processing_time", processing_time * 1000)  # milliseconds
            await self.redis_client.record_metric(f"decision_{final_decision['decision']}", 1)
            
            # Publish dashboard update
            await self.redis_client.publish_dashboard_update({
                "type": "content_processed",
                "content_id": content_id,
                "user_id": user_id,
                "decision": final_decision["decision"],
                "confidence": final_decision["confidence"],
                "processing_time": processing_time,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            return {
                "content_id": content_id,
                "status": final_decision["decision"],
                "confidence": final_decision["confidence"],
                "processing_time": processing_time,
                "ai_results": ai_results
            }
            
        except Exception as e:
            print(f"Error processing content {content_id}: {e}")
            
            # Update content with error status
            try:
                content_data = await self.redis_client.get_content(content_id) or {}
                content_data["status"] = "error"
                content_data["error"] = str(e)
                content_data["processed_at"] = datetime.utcnow().isoformat()
                await self.redis_client.store_content(content_id, content_data)
            except:
                pass
            
            return {"content_id": content_id, "status": "error", "error": str(e)}
    
    async def update_user_reputation_from_decision(self, user_id: str, decision: Dict[str, Any]):
        """Update user reputation based on moderation decision"""
        try:
            decision_type = decision["decision"]
            confidence = decision["confidence"]
            
            points_change = 0
            
            if decision_type == "approved":
                # Positive points for approved content
                base_points = REPUTATION_CONFIG["content_approved"]["min"]
                max_points = REPUTATION_CONFIG["content_approved"]["max"]
                points_change = int(base_points + (max_points - base_points) * confidence)
            
            elif decision_type in ["flagged", "blocked"]:
                # Negative points for flagged/blocked content
                base_penalty = REPUTATION_CONFIG["content_flagged"]["min"]
                max_penalty = REPUTATION_CONFIG["content_flagged"]["max"]
                points_change = int(base_penalty + (max_penalty - base_penalty) * confidence)
            
            if points_change != 0:
                new_score = await self.redis_client.update_user_reputation(user_id, points_change)
                
                # Publish reputation update
                await self.redis_client.publish_dashboard_update({
                    "type": "reputation_updated",
                    "user_id": user_id,
                    "points_change": points_change,
                    "new_score": new_score,
                    "timestamp": datetime.utcnow().isoformat()
                })
                
                return new_score
            
        except Exception as e:
            print(f"Error updating user reputation: {e}")
            return None
    
    async def start_consumer(self, consumer_name: str = None):
        """Start processing content from Redis Stream"""
        if consumer_name is None:
            consumer_name = f"consumer_{uuid.uuid4().hex[:8]}"
        
        print(f"Starting content consumer: {consumer_name}")
        self.is_running = True
        
        try:
            while self.is_running:
                # Read messages from stream
                messages = await self.redis_client.read_from_moderation_stream(
                    consumer_name, PROCESSING_CONFIG["batch_size"]
                )
                
                if messages:
                    for stream_name, stream_messages in messages:
                        for message_id, fields in stream_messages:
                            try:
                                content_id = fields.get("content_id")
                                if content_id:
                                    # Process the content
                                    result = await self.process_content(content_id)
                                    print(f"Processed content {content_id}: {result.get('status')}")
                                    
                                    # Acknowledge message
                                    self.redis_client.redis.xack(
                                        "moderation_stream",
                                        PROCESSING_CONFIG["consumer_group"],
                                        message_id
                                    )
                                
                            except Exception as e:
                                print(f"Error processing message {message_id}: {e}")
                else:
                    # No messages, brief pause
                    await asyncio.sleep(0.1)
                    
        except Exception as e:
            print(f"Consumer {consumer_name} error: {e}")
        finally:
            print(f"Consumer {consumer_name} stopped")
    
    def stop_consumer(self):
        """Stop the content consumer"""
        self.is_running = False
    
    async def get_content_status(self, content_id: str) -> Dict[str, Any]:
        """Get the current status of a content item"""
        try:
            content_data = await self.redis_client.get_content(content_id)
            if not content_data:
                return {"error": "Content not found", "content_id": content_id}
            
            return {
                "content_id": content_id,
                "status": content_data.get("status", "unknown"),
                "submitted_at": content_data.get("submitted_at"),
                "processed_at": content_data.get("processed_at"),
                "final_decision": content_data.get("final_decision"),
                "processing_time": content_data.get("processing_time")
            }
            
        except Exception as e:
            return {"error": str(e), "content_id": content_id}
    
    async def get_processing_stats(self) -> Dict[str, Any]:
        """Get current processing statistics"""
        try:
            # Get stream info
            stream_info = self.redis_client.redis.xinfo_stream("moderation_stream")
            
            # Get recent metrics
            current_time = int(datetime.utcnow().timestamp() * 1000)
            one_hour_ago = current_time - (60 * 60 * 1000)
            
            processed_count = await self.redis_client.get_metric_range(
                "content_processed", one_hour_ago, current_time
            )
            
            return {
                "stream_length": stream_info.get("length", 0),
                "last_message_id": stream_info.get("last-generated-id"),
                "processed_last_hour": len(processed_count),
                "consumers_active": len(stream_info.get("groups", [])),
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            print(f"Error getting processing stats: {e}")
            return {"error": str(e)}
