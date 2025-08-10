import hashlib
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
import numpy as np
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
from sentence_transformers import SentenceTransformer
from PIL import Image
import torch
import re
from .config import AI_MODELS, SPAM_CONFIG
from .redis_client import RedisClient

class AIModelManager:
    def __init__(self):
        self.redis_client = RedisClient()
        self.models = {}
        self.load_models()
    
    def load_models(self):
        """Load all AI models"""
        try:
            # Toxicity Detection Model
            print("Loading toxicity detection model...")
            self.models["toxicity"] = pipeline(
                "text-classification",
                model=AI_MODELS["toxicity"]["model_name"],
                return_all_scores=True
            )
            
            # NSFW Image Detection Model
            print("Loading NSFW detection model...")
            self.models["nsfw"] = pipeline(
                "image-classification",
                model=AI_MODELS["nsfw"]["model_name"],
                return_all_scores=True
            )
            
            # Sentence Embeddings Model
            print("Loading embeddings model...")
            self.models["embeddings"] = SentenceTransformer(
                AI_MODELS["embeddings"]["model_name"]
            )
            
            print("All AI models loaded successfully!")
            
        except Exception as e:
            print(f"Error loading AI models: {e}")
            raise
    
    def generate_content_hash(self, content: str) -> str:
        """Generate hash for content to use as cache key"""
        return hashlib.md5(content.encode()).hexdigest()
    
    async def analyze_toxicity(self, text: str) -> Dict[str, Any]:
        """Analyze text for toxicity"""
        try:
            content_hash = self.generate_content_hash(text)
            
            # Check cache first
            cached_result = await self.redis_client.get_cached_ai_result(content_hash, "toxicity")
            if cached_result:
                return {
                    "toxic": cached_result.get("toxic") == "True",
                    "confidence": float(cached_result.get("confidence", 0)),
                    "categories": cached_result.get("categories", "").split(",") if cached_result.get("categories") else [],
                    "cached": True
                }
            
            # Run model inference
            results = self.models["toxicity"](text)
            
            # Process results
            toxic_score = 0
            categories = []
            
            for result in results[0]:  # First (and only) result
                if result["label"] == "TOXIC":
                    toxic_score = result["score"]
                elif result["label"] == "SEVERE_TOXIC":
                    if result["score"] > 0.3:
                        categories.append("severe")
                        toxic_score = max(toxic_score, result["score"])
            
            is_toxic = toxic_score > AI_MODELS["toxicity"]["threshold"]
            
            # Additional category detection based on keywords
            text_lower = text.lower()
            if any(word in text_lower for word in ["hate", "racist", "nazi"]):
                categories.append("hate_speech")
            if any(word in text_lower for word in ["kill", "die", "hurt"]):
                categories.append("violence")
            if any(word in text_lower for word in ["stupid", "idiot", "moron"]):
                categories.append("insult")
            
            result_dict = {
                "toxic": is_toxic,
                "confidence": toxic_score,
                "categories": categories
            }
            
            # Cache result
            cache_data = {
                "toxic": str(is_toxic),
                "confidence": str(toxic_score),
                "categories": ",".join(categories)
            }
            await self.redis_client.cache_ai_result(
                content_hash, "toxicity", cache_data, AI_MODELS["toxicity"]["cache_ttl"]
            )
            
            return {**result_dict, "cached": False}
            
        except Exception as e:
            print(f"Error in toxicity analysis: {e}")
            return {"toxic": False, "confidence": 0.0, "categories": [], "error": str(e)}
    
    async def detect_nsfw(self, image_path: str) -> Dict[str, Any]:
        """Detect NSFW content in images"""
        try:
            # Generate hash based on image path (in real app, would hash image content)
            content_hash = self.generate_content_hash(image_path)
            
            # Check cache first
            cached_result = await self.redis_client.get_cached_ai_result(content_hash, "nsfw")
            if cached_result:
                return {
                    "nsfw": cached_result.get("nsfw") == "True",
                    "confidence": float(cached_result.get("confidence", 0)),
                    "cached": True
                }
            
            # Load and process image
            image = Image.open(image_path)
            results = self.models["nsfw"](image)
            
            # Process results
            nsfw_score = 0
            for result in results:
                if result["label"] in ["nsfw", "porn", "explicit"]:
                    nsfw_score = max(nsfw_score, result["score"])
            
            is_nsfw = nsfw_score > AI_MODELS["nsfw"]["threshold"]
            
            result_dict = {
                "nsfw": is_nsfw,
                "confidence": nsfw_score
            }
            
            # Cache result
            cache_data = {
                "nsfw": str(is_nsfw),
                "confidence": str(nsfw_score)
            }
            await self.redis_client.cache_ai_result(
                content_hash, "nsfw", cache_data, AI_MODELS["nsfw"]["cache_ttl"]
            )
            
            return {**result_dict, "cached": False}
            
        except Exception as e:
            print(f"Error in NSFW detection: {e}")
            return {"nsfw": False, "confidence": 0.0, "error": str(e)}
    
    async def generate_embedding(self, text: str) -> np.ndarray:
        """Generate embeddings for text"""
        try:
            content_hash = self.generate_content_hash(text)
            
            # Check cache first
            cached_result = await self.redis_client.get_cached_ai_result(content_hash, "embeddings")
            if cached_result and "embedding" in cached_result:
                # Convert back from string representation
                embedding_str = cached_result["embedding"]
                embedding = np.fromstring(embedding_str[1:-1], sep=' ')  # Remove brackets and parse
                return embedding
            
            # Generate embedding
            embedding = self.models["embeddings"].encode([text])[0]
            
            # Cache result
            cache_data = {
                "embedding": str(embedding.tolist())[1:-1].replace(',', ' ')  # Convert to space-separated string
            }
            await self.redis_client.cache_ai_result(
                content_hash, "embeddings", cache_data, AI_MODELS["embeddings"]["cache_ttl"]
            )
            
            return embedding
            
        except Exception as e:
            print(f"Error generating embedding: {e}")
            return np.zeros(SPAM_CONFIG["vector_dimension"])
    
    async def check_spam_similarity(self, text: str, user_id: str) -> Dict[str, Any]:
        """Check for spam using similarity matching"""
        try:
            # Generate embedding for current text
            embedding = await self.generate_embedding(text)
            
            # Find similar content
            similar_items = await self.redis_client.find_similar_content(
                embedding, SPAM_CONFIG["similarity_threshold"]
            )
            
            # Analyze for coordinated attack patterns
            current_time = datetime.utcnow().timestamp()
            recent_similar = [
                item for item in similar_items 
                if current_time - item["timestamp"] < SPAM_CONFIG["time_window"]
            ]
            
            # Count unique users posting similar content
            unique_users = set(item["user_id"] for item in recent_similar if item["user_id"] != user_id)
            
            # Determine if this is spam
            is_coordinated_attack = len(unique_users) >= SPAM_CONFIG["coordinated_attack_threshold"]
            max_similarity = max([item["similarity"] for item in recent_similar], default=0)
            
            # Additional spam indicators
            spam_keywords = ["free money", "click here", "limited time", "buy now", "guarantee", "work from home"]
            keyword_matches = sum(1 for keyword in spam_keywords if keyword.lower() in text.lower())
            
            # Character substitution detection
            substitution_pattern = r'[@3!1o0]'
            has_substitution = bool(re.search(substitution_pattern, text))
            
            # Excessive spacing detection
            has_spacing_manipulation = bool(re.search(r'\s{2,}', text)) or len(text.split()) < len(text) * 0.3
            
            # Final spam determination
            spam_score = 0
            if max_similarity > SPAM_CONFIG["similarity_threshold"]:
                spam_score += 0.4
            if is_coordinated_attack:
                spam_score += 0.5
            if keyword_matches > 2:
                spam_score += 0.3
            if has_substitution:
                spam_score += 0.2
            if has_spacing_manipulation:
                spam_score += 0.2
            
            is_spam = spam_score > 0.6
            
            return {
                "spam": is_spam,
                "similarity_score": max_similarity,
                "coordinated_attack": is_coordinated_attack,
                "unique_similar_users": len(unique_users),
                "spam_indicators": {
                    "keyword_matches": keyword_matches,
                    "has_substitution": has_substitution,
                    "has_spacing_manipulation": has_spacing_manipulation
                },
                "overall_spam_score": spam_score
            }
            
        except Exception as e:
            print(f"Error in spam similarity check: {e}")
            return {"spam": False, "similarity_score": 0.0, "error": str(e)}
    
    async def combine_ai_scores(self, scores_dict: Dict[str, Any], user_reputation: int) -> Dict[str, Any]:
        """Combine all AI scores to make final moderation decision"""
        try:
            # Base scores
            toxicity_score = scores_dict.get("toxicity", {}).get("confidence", 0)
            nsfw_score = scores_dict.get("nsfw", {}).get("confidence", 0)
            spam_score = scores_dict.get("spam", {}).get("overall_spam_score", 0)
            
            # Adjust thresholds based on user reputation
            reputation_multiplier = self.get_reputation_multiplier(user_reputation)
            
            adjusted_toxicity = toxicity_score * reputation_multiplier
            adjusted_nsfw = nsfw_score * reputation_multiplier
            adjusted_spam = spam_score * reputation_multiplier
            
            # Determine final decision
            decision = "approved"
            confidence = 0
            reasons = []
            
            if adjusted_toxicity > AI_MODELS["toxicity"]["threshold"]:
                decision = "flagged"
                confidence = max(confidence, adjusted_toxicity)
                reasons.append(f"Toxicity detected (score: {toxicity_score:.2f})")
            
            if adjusted_nsfw > AI_MODELS["nsfw"]["threshold"]:
                decision = "flagged"
                confidence = max(confidence, adjusted_nsfw)
                reasons.append(f"NSFW content detected (score: {nsfw_score:.2f})")
            
            if adjusted_spam > 0.6:
                decision = "flagged"
                confidence = max(confidence, adjusted_spam)
                reasons.append(f"Spam detected (score: {spam_score:.2f})")
            
            # High confidence violations get blocked immediately
            if confidence > 0.9:
                decision = "blocked"
            
            return {
                "decision": decision,
                "confidence": confidence,
                "reasons": reasons,
                "individual_scores": {
                    "toxicity": toxicity_score,
                    "nsfw": nsfw_score,
                    "spam": spam_score
                },
                "adjusted_scores": {
                    "toxicity": adjusted_toxicity,
                    "nsfw": adjusted_nsfw,
                    "spam": adjusted_spam
                },
                "reputation_multiplier": reputation_multiplier
            }
            
        except Exception as e:
            print(f"Error combining AI scores: {e}")
            return {"decision": "error", "confidence": 0, "error": str(e)}
    
    def get_reputation_multiplier(self, reputation: int) -> float:
        """Get moderation multiplier based on user reputation"""
        from .config import REPUTATION_CONFIG
        
        if reputation >= REPUTATION_CONFIG["thresholds"]["trusted"]:
            return 0.8  # More lenient for trusted users
        elif reputation >= REPUTATION_CONFIG["thresholds"]["normal"]:
            return 1.0  # Standard moderation
        elif reputation >= REPUTATION_CONFIG["thresholds"]["watched"]:
            return 1.3  # Stricter for watched users
        else:
            return 1.5  # Very strict for restricted users
