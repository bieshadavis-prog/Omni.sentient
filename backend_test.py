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
        """Test API health check - should return status, version, tagline"""
        success, response = self.run_test("API Health Check", "GET", "", 200)
        if success and isinstance(response, dict):
            expected_fields = ["status", "version", "tagline"]
            for field in expected_fields:
                if field in response:
                    print(f"   ✅ {field}: {response[field]}")
                else:
                    print(f"   ❌ Missing: {field}")
        return success, response

    def test_personas_get(self):
        """Test getting all personas - should return 6 personas for v4"""
        success, response = self.run_test("Get Personas", "GET", "personas", 200)
        if success and isinstance(response, list):
            print(f"   Found {len(response)} personas")
            expected_personas = ["default", "genius", "creative", "coder", "coach", "zen"]
            found_personas = [p.get('id') for p in response if isinstance(p, dict)]
            print(f"   Personas: {found_personas}")
            if len(response) == 6 and all(p in found_personas for p in expected_personas):
                print("✅ All 6 expected v4 personas found")
                # Check persona structure
                for persona in response:
                    if isinstance(persona, dict):
                        required_fields = ["id", "name", "emoji", "color", "prompt"]
                        missing = [f for f in required_fields if f not in persona]
                        if missing:
                            print(f"   ❌ Persona {persona.get('id')} missing fields: {missing}")
                        else:
                            print(f"   ✅ Persona {persona.get('id')} has all required fields")
            else:
                print(f"❌ Expected 6 personas {expected_personas}, found {len(response)}: {found_personas}")
        return success, response

    def test_chat_with_persona(self):
        """Test chat endpoint with persona parameter"""
        success, response = self.run_test(
            "Chat with Persona",
            "POST",
            "chat",
            200,
            data={
                "session_id": self.session_id,
                "message": "Hello, what is 2+2?",
                "persona": "genius"
            },
            timeout=60
        )
        if success and isinstance(response, dict):
            expected_fields = ["id", "content", "timestamp", "persona", "suggestions"]
            for field in expected_fields:
                if field in response:
                    print(f"   ✅ {field}: {str(response[field])[:50]}...")
                else:
                    print(f"   ❌ Missing: {field}")
        return success, response

    def test_profile_get(self):
        """Test getting user profile"""
        success, response = self.run_test("Get User Profile", "GET", "profile", 200)
        if success and isinstance(response, dict):
            expected_fields = ["id", "name", "favorite_persona", "total_chats", "streak_days", "achievements", "notes", "created_at"]
            for field in expected_fields:
                if field in response:
                    print(f"   ✅ {field}: {response[field]}")
                else:
                    print(f"   ❌ Missing: {field}")
        return success, response

    def test_profile_put(self):
        """Test updating user profile"""
        success, response = self.run_test(
            "Update User Profile",
            "PUT",
            "profile?name=Khloe&favorite_persona=genius",
            200
        )
        return success, response

    def test_achievements_get(self):
        """Test getting achievements - should return 10 achievements"""
        success, response = self.run_test("Get Achievements", "GET", "achievements", 200)
        if success and isinstance(response, list):
            print(f"   Found {len(response)} achievements")
            if len(response) == 10:
                print("✅ All 10 expected achievements found")
                # Check achievement structure
                for achievement in response[:3]:  # Check first 3
                    if isinstance(achievement, dict):
                        required_fields = ["id", "name", "description", "icon", "unlocked"]
                        missing = [f for f in required_fields if f not in achievement]
                        if missing:
                            print(f"   ❌ Achievement {achievement.get('id')} missing fields: {missing}")
                        else:
                            print(f"   ✅ Achievement {achievement.get('id')}: {achievement.get('name')}")
            else:
                print(f"❌ Expected 10 achievements, found {len(response)}")
        return success, response

    def test_notes_get(self):
        """Test getting notes"""
        return self.run_test("Get Notes", "GET", "notes", 200)

    def test_notes_post(self):
        """Test creating a note"""
        success, response = self.run_test(
            "Create Note",
            "POST",
            "notes",
            200,
            data={
                "title": "Test Note",
                "content": "This is a test note for OMNI v4"
            }
        )
        return success, response

    def test_notes_delete(self):
        """Test deleting a note"""
        # First create a note to delete
        create_success, create_response = self.test_notes_post()
        if create_success:
            # Try to delete with a test ID
            return self.run_test(
                "Delete Note",
                "DELETE",
                "notes/test_note_id",
                200
            )
        return False, {}

    def test_sessions_list(self):
        """Test getting sessions list"""
        return self.run_test("List Sessions", "GET", "sessions", 200)

    def test_session_messages(self):
        """Test getting session messages"""
        return self.run_test(
            "Get Session Messages",
            "GET",
            f"sessions/{self.session_id}/messages",
            200
        )

    def test_session_delete(self):
        """Test deleting a session"""
        return self.run_test(
            "Delete Session",
            "DELETE",
            f"sessions/{self.session_id}",
            200
        )

    def test_stats_get(self):
        """Test getting system stats"""
        success, response = self.run_test("Get Stats", "GET", "stats", 200)
        if success and isinstance(response, dict):
            expected_fields = ["cpu", "memory", "total_chats", "achievements", "notes", "streak"]
            for field in expected_fields:
                if field in response:
                    print(f"   ✅ {field}: {response[field]}")
                else:
                    print(f"   ❌ Missing: {field}")
        return success, response

    def test_daily_tip(self):
        """Test getting daily tip"""
        success, response = self.run_test("Get Daily Tip", "GET", "daily-tip", 200)
        if success and isinstance(response, dict):
            expected_fields = ["tip", "icon"]
            for field in expected_fields:
                if field in response:
                    print(f"   ✅ {field}: {response[field]}")
                else:
                    print(f"   ❌ Missing: {field}")
        return success, response

    def test_web_search(self):
        """Test web search endpoint"""
        return self.run_test(
            "Web Search",
            "POST",
            "search?query=Python programming&max_results=3",
            200
        )

    def test_code_execution(self):
        """Test code execution endpoint"""
        return self.run_test(
            "Code Execution",
            "POST",
            "execute?code=print('Hello from OMNI v4!')",
            200
        )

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