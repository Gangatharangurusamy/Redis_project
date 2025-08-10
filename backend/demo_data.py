import random
import asyncio
from typing import Dict, List, Any
from datetime import datetime, timedelta
import uuid
from .redis_client import RedisClient
from .config import DEMO_CONFIG, REPUTATION_CONFIG

class DemoDataGenerator:
    def __init__(self, redis_client=None):
        self.redis_client = redis_client or RedisClient()
        self.demo_posts = {
            "clean": [
                "Beautiful sunset today! Great weather for hiking and enjoying nature.",
                "Just finished an amazing book about space exploration and astronomy.",
                "Looking forward to the weekend with friends and family.",
                "Had a wonderful coffee this morning at the local cafe.",
                "The new restaurant downtown has excellent food and service.",
                "Enjoying a peaceful walk in the park this evening.",
                "Great presentation at the conference today about technology.",
                "Love the new artwork at the museum exhibition.",
                "Perfect weather for a picnic in the mountains.",
                "Excited about the upcoming concert next week."
            ],
            "toxic": [
                "You're all stupid idiots and I hate everyone here so much",
                "This is the worst thing ever, you all suck badly and are terrible",
                "Go away nobody wants you here at all, you're useless",
                "I hope you fail miserably at everything you stupid person",
                "You're so dumb it's painful to watch, get out of here",
                "What a bunch of losers, you make me sick",
                "Shut up and go away, nobody cares about your opinion",
                "You're worthless and should just disappear forever",
                "I hate this place and everyone in it, you're all garbage",
                "Stop being such an annoying pest, you're terrible"
            ],
            "spam": [
                "CLICK HERE FOR FREE MONEY!!! LIMITED TIME OFFER!!!",
                "Buy followers cheap! Best prices guaranteed now! Don't miss out!",
                "Work from home $5000/day! No experience required! Start today!",
                "AMAZING WEIGHT LOSS SECRET! Doctors hate this trick! Click now!",
                "Make money fast with this one simple trick! Guaranteed results!",
                "FREE IPHONE GIVEAWAY!!! Only 100 left! Click here now!",
                "Earn $1000 per hour working from home! No skills needed!",
                "URGENT: Your account will be closed! Click here immediately!",
                "Hot singles in your area want to meet you! Join now!",
                "CONGRATULATIONS! You've won $10,000! Claim your prize now!"
            ],
            "borderline": [
                "This policy is really frustrating and quite annoying to deal with",
                "I strongly disagree with this decision that was made recently",
                "That's not a very good idea in my honest opinion",
                "This situation is getting pretty ridiculous and needs change",
                "I'm not happy with how this was handled by management",
                "This doesn't make much sense to me at all",
                "The service here could definitely be much better",
                "I think there might be some issues with this approach",
                "This is somewhat disappointing and could be improved",
                "Not sure I understand the reasoning behind this decision"
            ]
        }
        
        self.demo_users = {
            "alice_trusted": {"reputation": 950, "violations": 0, "type": "trusted"},
            "bob_normal": {"reputation": 750, "violations": 2, "type": "normal"},
            "charlie_risky": {"reputation": 300, "violations": 8, "type": "watched"},
            "eve_bot": {"reputation": 100, "violations": 25, "type": "restricted"},
            "david_new": {"reputation": 1000, "violations": 0, "type": "new"},
            "emma_veteran": {"reputation": 1200, "violations": 1, "type": "veteran"},
            "frank_spammer": {"reputation": 50, "violations": 50, "type": "spammer"},
            "grace_moderator": {"reputation": 1500, "violations": 0, "type": "moderator"}
        }
    
    async def initialize_demo_users(self):
        """Initialize demo users with their reputation scores"""
        try:
            for user_id, user_data in self.demo_users.items():
                # Set initial reputation
                self.redis_client.redis.zadd("user_reputation", {user_id: user_data["reputation"]})
                
                # Create user profile
                profile_data = {
                    "user_id": user_id,
                    "created_at": (datetime.utcnow() - timedelta(days=random.randint(30, 365))).isoformat(),
                    "user_type": user_data["type"],
                    "total_violations": user_data["violations"],
                    "last_active": datetime.utcnow().isoformat()
                }
                
                self.redis_client.redis.hset(f"user_profile:{user_id}", mapping=profile_data)
                
                # Add some violation history for users with violations
                if user_data["violations"] > 0:
                    for i in range(min(10, user_data["violations"])):
                        violation = {
                            "timestamp": (datetime.utcnow() - timedelta(days=random.randint(1, 30))).isoformat(),
                            "points_change": random.randint(-100, -20),
                            "reason": random.choice(["toxicity", "spam", "nsfw", "harassment"])
                        }
                        self.redis_client.redis.lpush(f"user_violations:{user_id}", str(violation))
            
            print(f"Initialized {len(self.demo_users)} demo users")
            return True
            
        except Exception as e:
            print(f"Error initializing demo users: {e}")
            return False
    
    async def generate_demo_content(self, count: int = 100) -> List[Dict[str, Any]]:
        """Generate demo content for testing"""
        try:
            demo_content = []
            user_ids = list(self.demo_users.keys())
            
            for i in range(count):
                # Choose content type based on probabilities
                content_type_choice = random.choices(
                    ["clean", "toxic", "spam", "borderline"],
                    weights=[70, 10, 10, 10]  # 70% clean, 10% each other type
                )[0]
                
                # Select random content from chosen type
                content_text = random.choice(self.demo_posts[content_type_choice])
                
                # Add some variation to avoid exact duplicates
                if random.random() < 0.3:
                    variations = [
                        " Really!",
                        " Seriously.",
                        " Honestly.",
                        " Actually.",
                        " Indeed.",
                        " Definitely."
                    ]
                    content_text += random.choice(variations)
                
                # Choose user (weighted by user type)
                user_weights = {
                    "trusted": 30,
                    "normal": 40,
                    "watched": 15,
                    "restricted": 10,
                    "new": 3,
                    "veteran": 1,
                    "spammer": 1,
                    "moderator": 0
                }
                
                user_choices = []
                weights = []
                for user_id, user_data in self.demo_users.items():
                    user_choices.append(user_id)
                    weights.append(user_weights.get(user_data["type"], 1))
                
                selected_user = random.choices(user_choices, weights=weights)[0]
                
                # Create content data
                content_data = {
                    "text": content_text,
                    "type": "text",
                    "user_id": selected_user,
                    "source": "demo",
                    "expected_category": content_type_choice,
                    "created_at": (datetime.utcnow() - timedelta(minutes=random.randint(0, 1440))).isoformat()
                }
                
                demo_content.append(content_data)
            
            print(f"Generated {len(demo_content)} demo content items")
            return demo_content
            
        except Exception as e:
            print(f"Error generating demo content: {e}")
            return []
    
    async def simulate_spam_attack(self, attack_size: int = 20) -> List[Dict[str, Any]]:
        """Simulate a coordinated spam attack"""
        try:
            # Base spam message with variations
            base_messages = [
                "AMAZING offer! Click here for FREE money! Limited time only!",
                "Make $5000 per day working from home! No experience needed!",
                "URGENT: Your account needs verification! Click now or lose access!"
            ]
            
            attack_content = []
            base_message = random.choice(base_messages)
            
            # Create variations of the same spam message
            for i in range(attack_size):
                # Create slight variations to test similarity detection
                message = base_message
                
                # Character substitutions
                if random.random() < 0.4:
                    message = message.replace('o', '0').replace('a', '@').replace('e', '3')
                
                # Spacing variations
                if random.random() < 0.3:
                    message = ' '.join(message)  # Add spaces between characters
                
                # Extra punctuation
                if random.random() < 0.5:
                    message += '!' * random.randint(1, 5)
                
                # Random capitalization
                if random.random() < 0.3:
                    message = ''.join(c.upper() if random.random() < 0.5 else c.lower() for c in message)
                
                # Create fake user ID for attack
                fake_user_id = f"spammer_{i:03d}"
                
                content_data = {
                    "text": message,
                    "type": "text",
                    "user_id": fake_user_id,
                    "source": "spam_attack",
                    "attack_id": str(uuid.uuid4()),
                    "created_at": datetime.utcnow().isoformat()
                }
                
                attack_content.append(content_data)
            
            print(f"Generated spam attack with {len(attack_content)} messages")
            return attack_content
            
        except Exception as e:
            print(f"Error simulating spam attack: {e}")
            return []
    
    async def simulate_user_behavior(self, user_id: str, content_count: int = 10) -> List[Dict[str, Any]]:
        """Simulate realistic user behavior patterns"""
        try:
            user_data = self.demo_users.get(user_id)
            if not user_data:
                return []
            
            user_type = user_data["type"]
            content_items = []
            
            # Determine content distribution based on user type
            if user_type == "trusted":
                content_types = random.choices(
                    ["clean", "borderline", "toxic", "spam"],
                    weights=[85, 10, 3, 2]
                )
            elif user_type == "normal":
                content_types = random.choices(
                    ["clean", "borderline", "toxic", "spam"],
                    weights=[75, 15, 5, 5]
                )
            elif user_type == "watched":
                content_types = random.choices(
                    ["clean", "borderline", "toxic", "spam"],
                    weights=[50, 25, 15, 10]
                )
            elif user_type == "restricted":
                content_types = random.choices(
                    ["clean", "borderline", "toxic", "spam"],
                    weights=[30, 20, 25, 25]
                )
            else:  # spammer, new, etc.
                content_types = random.choices(
                    ["clean", "borderline", "toxic", "spam"],
                    weights=[60, 20, 10, 10]
                )
            
            # Generate content based on selected types
            for i in range(content_count):
                content_type = random.choice(content_types)
                content_text = random.choice(self.demo_posts[content_type])
                
                # Add user-specific patterns
                if user_type == "spammer" and content_type == "spam":
                    content_text = content_text.upper()  # Spammers love caps
                
                content_data = {
                    "text": content_text,
                    "type": "text",
                    "user_id": user_id,
                    "source": "user_simulation",
                    "expected_category": content_type,
                    "created_at": (datetime.utcnow() - timedelta(minutes=random.randint(0, 60))).isoformat()
                }
                
                content_items.append(content_data)
            
            return content_items
            
        except Exception as e:
            print(f"Error simulating user behavior: {e}")
            return []
    
    async def create_performance_test_data(self, count: int = 1000) -> List[Dict[str, Any]]:
        """Create large dataset for performance testing"""
        try:
            print(f"Generating {count} items for performance testing...")
            
            test_data = []
            user_ids = list(self.demo_users.keys()) * (count // len(self.demo_users) + 1)
            
            for i in range(count):
                # Distribute content types realistically
                content_type = random.choices(
                    ["clean", "borderline", "toxic", "spam"],
                    weights=[80, 12, 4, 4]
                )[0]
                
                content_text = random.choice(self.demo_posts[content_type])
                
                # Add unique identifier to prevent exact duplicates
                content_text += f" #{i}"
                
                content_data = {
                    "text": content_text,
                    "type": "text",
                    "user_id": user_ids[i % len(user_ids)],
                    "source": "performance_test",
                    "batch_id": i // 100,  # Group in batches of 100
                    "expected_category": content_type,
                    "created_at": datetime.utcnow().isoformat()
                }
                
                test_data.append(content_data)
            
            print(f"Generated {len(test_data)} performance test items")
            return test_data
            
        except Exception as e:
            print(f"Error creating performance test data: {e}")
            return []
    
    async def reset_demo_data(self):
        """Reset all demo data in Redis"""
        try:
            # Clear demo-related keys
            keys_to_clear = [
                "user_reputation",
                "moderation_stream",
                "dashboard_updates"
            ]
            
            for key in keys_to_clear:
                self.redis_client.redis.delete(key)
            
            # Clear user profiles and violations
            for user_id in self.demo_users.keys():
                self.redis_client.redis.delete(f"user_profile:{user_id}")
                self.redis_client.redis.delete(f"user_violations:{user_id}")
            
            # Clear content and cache data (pattern-based deletion)
            content_keys = self.redis_client.redis.keys("content:*")
            if content_keys:
                self.redis_client.redis.delete(*content_keys)
            
            cache_keys = self.redis_client.redis.keys("ai_cache:*")
            if cache_keys:
                self.redis_client.redis.delete(*cache_keys)
            
            vector_keys = self.redis_client.redis.keys("vector:*")
            if vector_keys:
                self.redis_client.redis.delete(*vector_keys)
            
            print("Demo data reset completed")
            return True
            
        except Exception as e:
            print(f"Error resetting demo data: {e}")
            return False
    
    async def get_demo_stats(self) -> Dict[str, Any]:
        """Get statistics about current demo data"""
        try:
            stats = {
                "users": {
                    "total": len(self.demo_users),
                    "by_type": {}
                },
                "content": {
                    "total_in_redis": len(self.redis_client.redis.keys("content:*")),
                    "stream_length": 0
                },
                "reputation": {
                    "leaderboard": await self.redis_client.get_reputation_leaderboard(10)
                }
            }
            
            # Count users by type
            for user_data in self.demo_users.values():
                user_type = user_data["type"]
                stats["users"]["by_type"][user_type] = stats["users"]["by_type"].get(user_type, 0) + 1
            
            # Get stream length
            try:
                stream_info = self.redis_client.redis.xinfo_stream("moderation_stream")
                stats["content"]["stream_length"] = stream_info.get("length", 0)
            except:
                stats["content"]["stream_length"] = 0
            
            return stats
            
        except Exception as e:
            print(f"Error getting demo stats: {e}")
            return {"error": str(e)}
