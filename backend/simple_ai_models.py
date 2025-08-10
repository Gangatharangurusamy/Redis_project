"""
Simplified AI Models for testing - No external dependencies
"""
import hashlib
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
import random
import json

class SimpleAIModelManager:
    def __init__(self):
        print("✅ Using simplified AI models (no external dependencies)")
        self.models = {"simple": "loaded"}
    
    def generate_content_hash(self, content: str) -> str:
        """Generate hash for content"""
        return hashlib.md5(content.encode()).hexdigest()
    
    async def analyze_toxicity(self, text: str) -> Dict[str, Any]:
        """Simple toxicity detection using keywords"""
        try:
            # Simple keyword-based detection
            toxic_keywords = [
                "hate", "stupid", "idiot", "kill", "die", "hurt", "terrible", 
                "suck", "worst", "garbage", "worthless", "moron", "loser"
            ]
            
            text_lower = text.lower()
            toxic_count = sum(1 for word in toxic_keywords if word in text_lower)
            confidence = min(toxic_count * 0.3, 1.0)
            is_toxic = confidence > 0.5
            
            categories = []
            if any(word in text_lower for word in ["hate", "nazi", "racist"]):
                categories.append("hate_speech")
            if any(word in text_lower for word in ["kill", "die", "hurt"]):
                categories.append("violence")
            if any(word in text_lower for word in ["stupid", "idiot", "moron"]):
                categories.append("insult")
            
            return {
                "toxic": is_toxic,
                "confidence": confidence,
                "categories": categories,
                "cached": False
            }
            
        except Exception as e:
            print(f"Error in toxicity analysis: {e}")
            return {"toxic": False, "confidence": 0.0, "categories": [], "error": str(e)}
    
    async def detect_nsfw(self, image_path: str) -> Dict[str, Any]:
        """Simple NSFW detection (placeholder)"""
        try:
            # Placeholder NSFW detection
            return {
                "nsfw": False,
                "confidence": 0.1,
                "cached": False
            }
            
        except Exception as e:
            print(f"Error in NSFW detection: {e}")
            return {"nsfw": False, "confidence": 0.0, "error": str(e)}
    
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate simple embedding (random for demo)"""
        try:
            # Simple hash-based embedding for demo
            hash_val = hash(text)
            random.seed(hash_val)
            embedding = [random.random() for _ in range(384)]
            return embedding
            
        except Exception as e:
            print(f"Error generating embedding: {e}")
            return [0.0] * 384
    
    async def check_spam_similarity(self, text: str, user_id: str) -> Dict[str, Any]:
        """Simple spam detection using keywords and patterns"""
        try:
            spam_keywords = [
                "free money", "click here", "limited time", "buy now", 
                "guarantee", "work from home", "make money", "urgent",
                "congratulations", "winner", "prize", "offer"
            ]
            
            text_lower = text.lower()
            keyword_matches = sum(1 for keyword in spam_keywords if keyword in text_lower)
            
            # Check for excessive punctuation
            excessive_punct = text.count('!') > 3 or text.count('?') > 2
            
            # Check for all caps
            all_caps = len([c for c in text if c.isupper()]) > len(text) * 0.5
            
            # Calculate spam score
            spam_score = 0
            if keyword_matches > 1:
                spam_score += 0.4
            if excessive_punct:
                spam_score += 0.3
            if all_caps:
                spam_score += 0.2
            if len(text.split()) < 5:  # Very short messages
                spam_score += 0.1
            
            is_spam = spam_score > 0.5
            
            return {
                "spam": is_spam,
                "similarity_score": spam_score,
                "coordinated_attack": False,
                "unique_similar_users": 0,
                "spam_indicators": {
                    "keyword_matches": keyword_matches,
                    "has_substitution": False,
                    "has_spacing_manipulation": False
                },
                "overall_spam_score": spam_score
            }
            
        except Exception as e:
            print(f"Error in spam detection: {e}")
            return {"spam": False, "similarity_score": 0.0, "error": str(e)}
    
    async def combine_ai_scores(self, scores_dict: Dict[str, Any], user_reputation: int) -> Dict[str, Any]:
        """Combine AI scores for final decision"""
        try:
            # Extract scores
            toxicity_score = scores_dict.get("toxicity", {}).get("confidence", 0)
            nsfw_score = scores_dict.get("nsfw", {}).get("confidence", 0)  
            spam_score = scores_dict.get("spam", {}).get("overall_spam_score", 0)
            
            # Adjust based on reputation
            reputation_multiplier = self.get_reputation_multiplier(user_reputation)
            
            adjusted_toxicity = toxicity_score * reputation_multiplier
            adjusted_nsfw = nsfw_score * reputation_multiplier
            adjusted_spam = spam_score * reputation_multiplier
            
            # Decision logic
            decision = "approved"
            confidence = 0
            reasons = []
            
            if adjusted_toxicity > 0.5:
                decision = "flagged"
                confidence = max(confidence, adjusted_toxicity)
                reasons.append(f"Toxicity detected (score: {toxicity_score:.2f})")
            
            if adjusted_nsfw > 0.6:
                decision = "flagged"
                confidence = max(confidence, adjusted_nsfw)
                reasons.append(f"NSFW content detected (score: {nsfw_score:.2f})")
            
            if adjusted_spam > 0.5:
                decision = "flagged"
                confidence = max(confidence, adjusted_spam)
                reasons.append(f"Spam detected (score: {spam_score:.2f})")
            
            if confidence > 0.8:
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
        """Get moderation multiplier based on reputation"""
        if reputation >= 900:
            return 0.8  # More lenient for trusted users
        elif reputation >= 500:
            return 1.0  # Standard moderation
        elif reputation >= 200:
            return 1.3  # Stricter for watched users
        else:
            return 1.5  # Very strict for restricted users
