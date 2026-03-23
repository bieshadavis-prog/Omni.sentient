import requests
import sys
import json
from datetime import datetime

class OMNIv5SentientAPITester:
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
        """Test API health check - should return OMNI ONLINE status with capabilities"""
        success, response = self.run_test("API Health Check", "GET", "", 200)
        if success and isinstance(response, dict):
            expected_fields = ["status", "version", "capabilities", "tagline"]
            for field in expected_fields:
                if field in response:
                    print(f"   ✅ {field}: {response[field]}")
                else:
                    print(f"   ❌ Missing: {field}")
            
            # Check specific V5 values
            if response.get("status") == "OMNI ONLINE":
                print("   ✅ Status: OMNI ONLINE confirmed")
            if "5.0" in str(response.get("version", "")):
                print("   ✅ Version: V5 confirmed")
            if isinstance(response.get("capabilities"), list) and len(response["capabilities"]) >= 6:
                print(f"   ✅ Capabilities: {len(response['capabilities'])} found")
        return success, response

    def test_modes_get(self):
        """Test getting all OMNI modes - should return 8 modes for v5"""
        success, response = self.run_test("Get OMNI Modes", "GET", "modes", 200)
        if success and isinstance(response, list):
            print(f"   Found {len(response)} modes")
            expected_modes = ["default", "genius", "creative", "architect", "visionary", "philosopher", "hacker", "muse"]
            found_modes = [m.get('id') for m in response if isinstance(m, dict)]
            print(f"   Modes: {found_modes}")
            if len(response) == 8 and all(m in found_modes for m in expected_modes):
                print("✅ All 8 expected v5 modes found")
                # Check mode structure
                for mode in response:
                    if isinstance(mode, dict):
                        required_fields = ["id", "name", "emoji", "color"]
                        missing = [f for f in required_fields if f not in mode]
                        if missing:
                            print(f"   ❌ Mode {mode.get('id')} missing fields: {missing}")
                        else:
                            print(f"   ✅ Mode {mode.get('id')}: {mode.get('name')} {mode.get('emoji')}")
            else:
                print(f"❌ Expected 8 modes {expected_modes}, found {len(response)}: {found_modes}")
        return success, response

    def test_chat_with_mode(self):
        """Test chat endpoint with mode parameter"""
        success, response = self.run_test(
            "Chat with Mode",
            "POST",
            "chat",
            200,
            data={
                "session_id": self.session_id,
                "message": "Hello OMNI, what is 2+2?",
                "mode": "genius"
            },
            timeout=60
        )
        if success and isinstance(response, dict):
            expected_fields = ["id", "content", "timestamp", "mode", "suggestions"]
            for field in expected_fields:
                if field in response:
                    print(f"   ✅ {field}: {str(response[field])[:50]}...")
                else:
                    print(f"   ❌ Missing: {field}")
        return success, response

    def test_imagine_endpoint(self):
        """Test image generation endpoint"""
        success, response = self.run_test(
            "Image Generation",
            "POST",
            "imagine",
            200,
            data={
                "prompt": "A futuristic AI robot in a digital landscape"
            },
            timeout=60
        )
        if success and isinstance(response, dict):
            expected_fields = ["success", "image", "description"]
            for field in expected_fields:
                if field in response:
                    if field == "image" and response[field]:
                        print(f"   ✅ {field}: Base64 image data received ({len(response[field])} chars)")
                    else:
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
    print("🚀 Starting OMNI AI v4 Backend API Tests")
    print("=" * 50)
    
    tester = OMNIv4APITester()
    
    # Test basic functionality first
    print("\n📋 BASIC API TESTS")
    print("-" * 30)
    
    # 1. Health check - should return status, version, tagline
    health_success, health_response = tester.test_health_check()
    if not health_success:
        print("❌ API health check failed - stopping tests")
        return 1

    print("\n🎭 PERSONA TESTS (V4 - 6 personas)")
    print("-" * 30)
    
    # 2. Get personas - should return 6 personas for v4
    tester.test_personas_get()

    print("\n👤 PROFILE TESTS")
    print("-" * 30)
    
    # 3. Profile management
    tester.test_profile_get()
    tester.test_profile_put()

    print("\n🏆 ACHIEVEMENTS TESTS (V4 - 10 achievements)")
    print("-" * 30)
    
    # 4. Achievements - should return 10 achievements
    tester.test_achievements_get()

    print("\n📝 NOTES TESTS")
    print("-" * 30)
    
    # 5. Notes CRUD operations
    tester.test_notes_get()
    tester.test_notes_post()
    tester.test_notes_delete()

    print("\n📊 STATS & TIPS TESTS")
    print("-" * 30)
    
    # 6. Stats and daily tip
    tester.test_stats_get()
    tester.test_daily_tip()

    print("\n💬 CHAT TESTS")
    print("-" * 30)
    
    # 7. Chat with persona
    chat_success, chat_response = tester.test_chat_with_persona()
    if chat_success:
        print(f"   AI Response: {chat_response.get('content', 'No content')[:100]}...")

    print("\n📋 SESSION MANAGEMENT TESTS")
    print("-" * 30)
    
    # 8. Session management
    tester.test_sessions_list()
    tester.test_session_messages()
    tester.test_session_delete()

    print("\n🔧 TOOL TESTS")
    print("-" * 30)
    
    # 9. Web search and code execution
    tester.test_web_search()
    tester.test_code_execution()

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