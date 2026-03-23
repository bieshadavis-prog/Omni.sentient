import requests
import sys
import json
from datetime import datetime

class OMNIv4APITester:
    def __init__(self, base_url="https://omnilisten-1.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.session_id = f"test_session_{datetime.now().strftime('%H%M%S')}"

    def run_test(self, name, method, endpoint, expected_status, data=None, timeout=30):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}" if endpoint else self.base_url
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=timeout)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=timeout)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=timeout)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=timeout)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                except:
                    print(f"   Response: {response.text[:200]}...")
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")

            return success, response.json() if response.text and response.status_code < 500 else {}

        except requests.exceptions.Timeout:
            print(f"❌ Failed - Request timed out after {timeout} seconds")
            return False, {}
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test API health check"""
        return self.run_test("API Health Check", "GET", "", 200)

    def test_chat(self):
        """Test chat endpoint with AI"""
        success, response = self.run_test(
            "Chat with AI",
            "POST",
            "chat",
            200,
            data={
                "session_id": self.session_id,
                "message": "Hello, what is 2+2?"
            },
            timeout=60  # AI responses can take longer
        )
        return success, response

    def test_system_stats(self):
        """Test system stats endpoint"""
        return self.run_test("System Stats", "GET", "system-stats", 200)

    def test_web_search(self):
        """Test web search endpoint"""
        return self.run_test(
            "Web Search",
            "POST",
            "search",
            200,
            data={
                "query": "Python programming",
                "max_results": 3
            }
        )

    def test_code_execution(self):
        """Test code execution endpoint"""
        return self.run_test(
            "Code Execution",
            "POST",
            "execute",
            200,
            data={
                "code": "print('Hello from OMNI!')\nresult = 5 * 5\nprint(f'5 * 5 = {result}')",
                "timeout": 5
            }
        )

    def test_sessions_list(self):
        """Test sessions listing"""
        return self.run_test("List Sessions", "GET", "sessions", 200)

    def test_session_messages(self):
        """Test getting session messages"""
        return self.run_test(
            "Get Session Messages",
            "GET",
            f"sessions/{self.session_id}/messages",
            200
        )

    def test_delete_session(self):
        """Test session deletion"""
        return self.run_test(
            "Delete Session",
            "DELETE",
            f"sessions/{self.session_id}",
            200
        )

    def test_settings_get(self):
        """Test getting user settings"""
        return self.run_test("Get Settings", "GET", "settings", 200)

    def test_settings_put(self):
        """Test updating user settings"""
        return self.run_test(
            "Update Settings",
            "PUT",
            "settings",
            200,
            data={
                "id": "default",
                "temperature": 0.8,
                "max_tokens": 2048,
                "model": "gemini-3-flash-preview",
                "provider": "gemini",
                "voice_enabled": True,
                "voice_speed": 1.0,
                "voice_pitch": 1.0,
                "voice_language": "en-US",
                "theme": "dark",
                "auto_save": True,
                "show_timestamps": True,
                "show_tokens": False,
                "compact_mode": False,
                "keyboard_shortcuts": True,
                "notification_sound": True,
                "system_prompt": "You are OMNI, the most powerful AI assistant."
            }
        )

    def test_quick_actions(self):
        """Test quick actions endpoint"""
        return self.run_test("Quick Actions", "GET", "quick-actions", 200)

    def test_models(self):
        """Test available models endpoint"""
        return self.run_test("Available Models", "GET", "models", 200)

    def test_export_session(self):
        """Test session export"""
        return self.run_test(
            "Export Session",
            "GET",
            f"sessions/{self.session_id}/export",
            200
        )

    def test_chat_with_params(self):
        """Test chat endpoint with temperature and model parameters"""
        return self.run_test(
            "Chat with Parameters",
            "POST",
            "chat",
            200,
            data={
                "session_id": self.session_id + "_params",
                "message": "What is the capital of France?",
                "temperature": 0.5,
                "max_tokens": 1024,
                "model": "gemini-3-flash-preview",
                "provider": "gemini",
                "system_prompt": "You are a helpful geography assistant."
            },
            timeout=60
        )

    # === V3 FEATURE TESTS ===
    
    def test_profile_get(self):
        """Test getting user profile (V3 feature)"""
        return self.run_test("Get User Profile", "GET", "profile", 200)

    def test_profile_put(self):
        """Test updating user profile (V3 feature)"""
        return self.run_test(
            "Update User Profile",
            "PUT",
            "profile",
            200,
            data={
                "id": "default",
                "name": "Khloe",
                "preferred_name": "Khloe",
                "created_at": datetime.now().isoformat(),
                "last_seen": datetime.now().isoformat(),
                "total_messages": 5,
                "favorite_persona": "friendly"
            }
        )

    def test_profile_set_name(self):
        """Test setting user name (V3 feature)"""
        return self.run_test(
            "Set User Name",
            "POST",
            "profile/set-name?name=Khloe&preferred_name=Khloe",
            200
        )

    def test_personas_get(self):
        """Test getting all personas (V3 feature - should return 8 personas)"""
        success, response = self.run_test("Get Personas", "GET", "personas", 200)
        if success and isinstance(response, list):
            print(f"   Found {len(response)} personas")
            expected_personas = ["professional", "creative", "technical", "friendly", "concise", "mentor", "analyst", "charismatic"]
            found_personas = [p.get('id') for p in response if isinstance(p, dict)]
            print(f"   Personas: {found_personas}")
            if len(response) == 8 and all(p in found_personas for p in expected_personas):
                print("✅ All 8 expected personas found")
            else:
                print(f"❌ Expected 8 personas {expected_personas}, found {len(response)}: {found_personas}")
        return success, response

    def test_analyze_image(self):
        """Test image analysis endpoint (V3 feature)"""
        # Create a simple base64 test image (1x1 pixel)
        test_image_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="
        return self.run_test(
            "Analyze Image",
            "POST",
            "analyze-image",
            200,
            data={
                "image_data": test_image_b64,
                "prompt": "Describe this test image"
            },
            timeout=60
        )

    def test_chat_with_persona(self):
        """Test chat endpoint with persona parameter (V3 feature)"""
        return self.run_test(
            "Chat with Persona",
            "POST",
            "chat",
            200,
            data={
                "session_id": self.session_id + "_persona",
                "message": "Explain quantum computing",
                "persona": "technical",
                "temperature": 0.7,
                "model": "gemini-3-flash-preview",
                "provider": "gemini"
            },
            timeout=60
        )

    def test_system_stats_enhanced(self):
        """Test enhanced system stats (V3 feature - verify enhanced fields)"""
        success, response = self.run_test("Enhanced System Stats", "GET", "system-stats", 200)
        if success and isinstance(response, dict):
            enhanced_fields = ["cpu_count", "cpu_freq_current", "cpu_freq_max", "memory_available_gb", "disk_used_gb", "battery_percent", "platform"]
            found_fields = []
            missing_fields = []
            
            for field in enhanced_fields:
                if field in response:
                    found_fields.append(field)
                    print(f"   ✅ {field}: {response[field]}")
                else:
                    missing_fields.append(field)
                    print(f"   ❌ Missing: {field}")
            
            if len(found_fields) >= 6:  # Allow some fields to be None/missing on certain systems
                print(f"✅ Enhanced stats verified: {len(found_fields)}/{len(enhanced_fields)} fields present")
            else:
                print(f"❌ Enhanced stats incomplete: only {len(found_fields)}/{len(enhanced_fields)} fields present")
        
        return success, response

def main():
    print("🚀 Starting OMNI AI v3 Backend API Tests")
    print("=" * 50)
    
    tester = OMNIAPITester()
    
    # Test basic functionality first
    print("\n📋 BASIC API TESTS")
    print("-" * 30)
    
    # 1. Health check
    health_success, _ = tester.test_health_check()
    if not health_success:
        print("❌ API health check failed - stopping tests")
        return 1

    # 2. System stats
    tester.test_system_stats()

    # 3. Sessions list (should work even if empty)
    tester.test_sessions_list()

    print("\n🆕 V3 PROFILE & PERSONA TESTS")
    print("-" * 30)

    # V3 Features - Profile Management
    tester.test_profile_get()
    tester.test_profile_set_name()
    tester.test_profile_put()

    # V3 Features - Personas (should return 8 personas)
    tester.test_personas_get()

    # V3 Features - Enhanced System Stats
    tester.test_system_stats_enhanced()

    # V3 Features - Image Analysis
    tester.test_analyze_image()

    print("\n🤖 AI & TOOL TESTS")
    print("-" * 30)

    # 4. Chat with AI (this will create a session)
    chat_success, chat_response = tester.test_chat()
    if chat_success:
        print(f"   AI Response: {chat_response.get('content', 'No content')[:100]}...")

    # 5. Chat with parameters
    tester.test_chat_with_params()

    # V3 Features - Chat with Persona
    tester.test_chat_with_persona()

    # 6. Web search
    tester.test_web_search()

    # 7. Code execution
    tester.test_code_execution()

    print("\n⚙️ SETTINGS & CONFIGURATION TESTS")
    print("-" * 30)

    # 8. Get settings
    tester.test_settings_get()

    # 9. Update settings
    tester.test_settings_put()

    # 10. Quick actions
    tester.test_quick_actions()

    # 11. Available models
    tester.test_models()

    print("\n📝 SESSION MANAGEMENT TESTS")
    print("-" * 30)

    # 12. Get session messages (after chat)
    tester.test_session_messages()

    # 13. Export session
    tester.test_export_session()

    # 14. Delete session
    tester.test_delete_session()

    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 FINAL RESULTS: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"⚠️  {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())