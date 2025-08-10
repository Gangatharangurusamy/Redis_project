#!/usr/bin/env python3
"""
AI Content Moderation System - Test Script
Validates system functionality and performance
"""

import requests
import time
import json
import asyncio
from typing import Dict, List

BACKEND_URL = "http://localhost:8000"

class SystemTester:
    def __init__(self):
        self.results = []
    
    def log_result(self, test_name: str, success: bool, message: str, duration: float = 0):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        self.results.append({
            "test": test_name,
            "success": success,
            "message": message,
            "duration": duration
        })
        print(f"{status} {test_name}: {message} ({duration:.3f}s)")
    
    def test_health_check(self):
        """Test system health"""
        start = time.time()
        try:
            response = requests.get(f"{BACKEND_URL}/health", timeout=10)
            duration = time.time() - start
            
            if response.status_code == 200:
                health_data = response.json()
                if health_data.get("status") == "healthy":
                    self.log_result("Health Check", True, "System is healthy", duration)
                    return True
                else:
                    self.log_result("Health Check", False, f"System unhealthy: {health_data}", duration)
            else:
                self.log_result("Health Check", False, f"HTTP {response.status_code}", duration)
        except Exception as e:
            self.log_result("Health Check", False, f"Connection error: {e}", time.time() - start)
        return False
    
    def test_content_submission(self):
        """Test content submission"""
        test_content = {
            "text": "This is a test message for the moderation system.",
            "user_id": "test_user",
            "content_type": "text",
            "source": "test_script"
        }
        
        start = time.time()
        try:
            response = requests.post(f"{BACKEND_URL}/api/content/submit", json=test_content, timeout=10)
            duration = time.time() - start
            
            if response.status_code == 200:
                result = response.json()
                if result.get("success"):
                    content_id = result["data"]["content_id"]
                    self.log_result("Content Submission", True, f"Content ID: {content_id}", duration)
                    return content_id
                else:
                    self.log_result("Content Submission", False, "API returned failure", duration)
            else:
                self.log_result("Content Submission", False, f"HTTP {response.status_code}", duration)
        except Exception as e:
            self.log_result("Content Submission", False, f"Error: {e}", time.time() - start)
        return None
    
    def test_content_processing(self, content_id: str, max_wait: int = 30):
        """Test content processing completion"""
        start = time.time()
        
        for attempt in range(max_wait):
            try:
                response = requests.get(f"{BACKEND_URL}/api/content/{content_id}/status", timeout=5)
                
                if response.status_code == 200:
                    status_data = response.json()["data"]
                    status = status_data.get("status")
                    
                    if status in ["approved", "flagged", "blocked"]:
                        duration = time.time() - start
                        processing_time = status_data.get("processing_time", 0)
                        self.log_result("Content Processing", True, 
                                      f"Status: {status}, Processing: {processing_time:.3f}s", duration)
                        return True
                    elif status == "error":
                        duration = time.time() - start
                        error = status_data.get("error", "Unknown error")
                        self.log_result("Content Processing", False, f"Processing error: {error}", duration)
                        return False
                
                time.sleep(1)
            except Exception as e:
                if attempt == max_wait - 1:
                    self.log_result("Content Processing", False, f"Timeout or error: {e}", time.time() - start)
                    return False
                time.sleep(1)
        
        self.log_result("Content Processing", False, f"Timeout after {max_wait}s", time.time() - start)
        return False
    
    def test_dashboard_data(self):
        """Test dashboard data retrieval"""
        start = time.time()
        try:
            response = requests.get(f"{BACKEND_URL}/api/analytics/dashboard", timeout=10)
            duration = time.time() - start
            
            if response.status_code == 200:
                dashboard_data = response.json()["data"]
                required_keys = ["processing_stats", "metrics", "leaderboard", "system_health"]
                
                missing_keys = [key for key in required_keys if key not in dashboard_data]
                if not missing_keys:
                    self.log_result("Dashboard Data", True, "All required data present", duration)
                    return True
                else:
                    self.log_result("Dashboard Data", False, f"Missing keys: {missing_keys}", duration)
            else:
                self.log_result("Dashboard Data", False, f"HTTP {response.status_code}", duration)
        except Exception as e:
            self.log_result("Dashboard Data", False, f"Error: {e}", time.time() - start)
        return False
    
    def test_user_reputation(self):
        """Test user reputation system"""
        start = time.time()
        try:
            response = requests.get(f"{BACKEND_URL}/api/user/alice_trusted/reputation", timeout=10)
            duration = time.time() - start
            
            if response.status_code == 200:
                rep_data = response.json()["data"]
                if "current_score" in rep_data and "violations" in rep_data:
                    score = rep_data["current_score"]
                    self.log_result("User Reputation", True, f"Score: {score}", duration)
                    return True
                else:
                    self.log_result("User Reputation", False, "Missing reputation data", duration)
            else:
                self.log_result("User Reputation", False, f"HTTP {response.status_code}", duration)
        except Exception as e:
            self.log_result("User Reputation", False, f"Error: {e}", time.time() - start)
        return False
    
    def test_demo_scenarios(self):
        """Test demo scenario generation"""
        scenarios = [
            {"scenario": "mixed_content", "parameters": {"count": 10}},
            {"scenario": "spam_attack", "parameters": {"size": 5}}
        ]
        
        for scenario_config in scenarios:
            start = time.time()
            try:
                response = requests.post(f"{BACKEND_URL}/api/demo/generate", 
                                       json=scenario_config, timeout=30)
                duration = time.time() - start
                
                if response.status_code == 200:
                    result = response.json()
                    if result.get("success"):
                        scenario_name = scenario_config["scenario"]
                        count = result["data"]["content_generated"]
                        self.log_result(f"Demo - {scenario_name}", True, 
                                      f"Generated {count} items", duration)
                    else:
                        self.log_result(f"Demo - {scenario_name}", False, "Generation failed", duration)
                else:
                    self.log_result(f"Demo - {scenario_name}", False, f"HTTP {response.status_code}", duration)
            except Exception as e:
                self.log_result(f"Demo - {scenario_name}", False, f"Error: {e}", time.time() - start)
    
    def test_performance(self, content_count: int = 50):
        """Test system performance with multiple submissions"""
        print(f"\n🏃 Performance Test - Submitting {content_count} items...")
        
        test_messages = [
            "Clean message about technology and innovation",
            "Spam message: CLICK HERE FOR FREE MONEY!!!",
            "Toxic message: You're all terrible people",
            "Borderline message: This is quite frustrating"
        ]
        
        start = time.time()
        submitted = 0
        
        for i in range(content_count):
            message = f"{test_messages[i % len(test_messages)]} #{i}"
            try:
                response = requests.post(f"{BACKEND_URL}/api/content/submit", json={
                    "text": message,
                    "user_id": f"perf_user_{i % 10}",
                    "content_type": "text",
                    "source": "performance_test"
                }, timeout=5)
                
                if response.status_code == 200:
                    submitted += 1
                
                if i % 10 == 0:
                    print(f"  Submitted: {submitted}/{i+1}")
                    
            except Exception as e:
                print(f"  Error submitting item {i}: {e}")
        
        duration = time.time() - start
        rate = submitted / duration if duration > 0 else 0
        
        self.log_result("Performance Test", True, 
                       f"Submitted {submitted}/{content_count} items at {rate:.1f}/sec", duration)
    
    def run_all_tests(self):
        """Run all system tests"""
        print("🛡️ AI Content Moderation System - Test Suite")
        print("=" * 50)
        
        # Basic connectivity
        if not self.test_health_check():
            print("❌ Health check failed - stopping tests")
            return self.print_summary()
        
        # Core functionality
        content_id = self.test_content_submission()
        if content_id:
            self.test_content_processing(content_id)
        
        # API endpoints
        self.test_dashboard_data()
        self.test_user_reputation()
        
        # Demo functionality
        self.test_demo_scenarios()
        
        # Performance test
        self.test_performance(20)  # Smaller count for testing
        
        return self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 50)
        print("📊 TEST SUMMARY")
        print("=" * 50)
        
        passed = sum(1 for r in self.results if r["success"])
        total = len(self.results)
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        print(f"Success Rate: {(passed/total*100):.1f}%")
        
        # Show failed tests
        failed_tests = [r for r in self.results if not r["success"]]
        if failed_tests:
            print("\n❌ FAILED TESTS:")
            for test in failed_tests:
                print(f"  - {test['test']}: {test['message']}")
        
        # Performance summary
        perf_tests = [r for r in self.results if "Performance" in r["test"]]
        if perf_tests:
            print("\n🏃 PERFORMANCE:")
            for test in perf_tests:
                print(f"  - {test['test']}: {test['message']}")
        
        print("\n" + "=" * 50)
        return passed == total

def main():
    """Main test function"""
    tester = SystemTester()
    
    print("🔍 Checking if system is running...")
    try:
        response = requests.get(f"{BACKEND_URL}/", timeout=5)
        if response.status_code != 200:
            print("❌ Backend not accessible. Please start the system first:")
            print("   Windows: start.bat")
            print("   Linux/Mac: ./start.sh")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to backend at {BACKEND_URL}")
        print("   Please ensure the system is running")
        return False
    
    return tester.run_all_tests()

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
