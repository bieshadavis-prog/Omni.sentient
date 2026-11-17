"""OMNI v5 backend critical API regression tests."""

import uuid
import pytest


# Module: Health + modes + profile + stats + inspire
def test_health_version_payload(http, api_url):
    response = http.get(f"{api_url}/", timeout=30)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "OMNI ONLINE"
    assert "5.0" in data["version"]
    assert isinstance(data["capabilities"], list)
    assert len(data["capabilities"]) >= 6


def test_modes_returns_one_selene_identity(http, api_url):
    response = http.get(f"{api_url}/modes", timeout=30)
    assert response.status_code == 200
    data = response.json()
    expected = {"default"}
    got = {item["id"] for item in data}
    assert len(data) == 1
    assert data[0]["name"] == "Selene"
    assert got == expected
    assert all(set(["id", "name", "emoji", "color"]).issubset(item.keys()) for item in data)


def test_profile_put_and_get_persists_name_and_memory(http, api_url):
    unique_name = f"QA_{uuid.uuid4().hex[:8]}"
    put_resp = http.put(
        f"{api_url}/profile",
        params={"name": unique_name, "favorite_mode": "genius"},
        timeout=30,
    )
    assert put_resp.status_code == 200
    put_data = put_resp.json()
    assert put_data["name"] == unique_name
    assert put_data["favorite_mode"] == "default"

    get_resp = http.get(f"{api_url}/profile", timeout=30)
    assert get_resp.status_code == 200
    get_data = get_resp.json()
    assert get_data["name"] == unique_name
    assert any(unique_name in mem for mem in get_data["memories"])


def test_stats_payload_has_cpu_ram_usage_metrics(http, api_url):
    response = http.get(f"{api_url}/stats", timeout=30)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data.get("cpu"), (int, float))
    assert isinstance(data.get("memory"), (int, float))
    assert "total_chats" in data
    assert "images_generated" in data
    assert "modes_available" in data


def test_inspire_payload_shape(http, api_url):
    response = http.get(f"{api_url}/inspire", timeout=30)
    assert response.status_code == 200
    data = response.json()
    assert data["type"] in {"thought", "challenge", "create", "explore", "build", "think", "vision", "wisdom"}
    assert isinstance(data["content"], str)
    assert len(data["content"]) > 10
    assert isinstance(data["emoji"], str)


# Module: Chat/session persistence + search + execute + imagine
@pytest.fixture
def test_session_id():
    return f"qa_v5_{uuid.uuid4().hex[:10]}"


def test_chat_returns_contract_and_persists_both_sides(http, api_url, test_session_id):
    payload = {
        "session_id": test_session_id,
        "message": "Reply with one short sentence and include 2+2 result.",
        "mode": "default",
    }
    response = http.post(f"{api_url}/chat", json=payload, timeout=90)
    assert response.status_code == 200
    data = response.json()
    for key in ["id", "content", "timestamp", "mode", "suggestions", "actions_taken"]:
        assert key in data
    assert isinstance(data["content"], str) and len(data["content"]) > 0
    assert data["mode"] == "default"

    messages_resp = http.get(f"{api_url}/sessions/{test_session_id}/messages", timeout=30)
    assert messages_resp.status_code == 200
    messages = messages_resp.json()
    assert len(messages) >= 2
    roles = [m["role"] for m in messages[-2:]]
    assert roles == ["user", "assistant"]


def test_multi_turn_same_session_context_persists(http, api_url, test_session_id):
    first = http.post(
        f"{api_url}/chat",
        json={"session_id": test_session_id, "message": "Remember this codeword: ORBIT-77", "mode": "genius"},
        timeout=90,
    )
    assert first.status_code == 200

    second = http.post(
        f"{api_url}/chat",
        json={"session_id": test_session_id, "message": "What codeword did I ask you to remember?", "mode": "genius"},
        timeout=90,
    )
    assert second.status_code == 200
    second_data = second.json()
    assert second_data["mode"] == "default"  # Legacy modes use Selene too.
    assert isinstance(second_data.get("content"), str) and len(second_data["content"]) > 0

    msg_resp = http.get(f"{api_url}/sessions/{test_session_id}/messages", timeout=30)
    assert msg_resp.status_code == 200
    msg_data = msg_resp.json()
    assert len(msg_data) >= 4
    assert [m["role"] for m in msg_data[-4:]] == ["user", "assistant", "user", "assistant"]


def test_sessions_list_and_messages_endpoint(http, api_url, test_session_id):
    create = http.post(
        f"{api_url}/chat",
        json={"session_id": test_session_id, "message": "Session listing test", "mode": "creative"},
        timeout=90,
    )
    assert create.status_code == 200

    sessions_resp = http.get(f"{api_url}/sessions", timeout=30)
    assert sessions_resp.status_code == 200
    sessions = sessions_resp.json()
    assert any(s["id"] == test_session_id for s in sessions)

    messages_resp = http.get(f"{api_url}/sessions/{test_session_id}/messages", timeout=30)
    assert messages_resp.status_code == 200
    messages = messages_resp.json()
    assert len(messages) >= 2
    assert isinstance(messages[0]["content"], str)


def test_delete_session_removes_messages(http, api_url, test_session_id):
    create = http.post(
        f"{api_url}/chat",
        json={"session_id": test_session_id, "message": "Delete me", "mode": "default"},
        timeout=90,
    )
    assert create.status_code == 200

    delete_resp = http.delete(f"{api_url}/sessions/{test_session_id}", timeout=30)
    assert delete_resp.status_code == 200
    assert delete_resp.json().get("success") is True

    messages_resp = http.get(f"{api_url}/sessions/{test_session_id}/messages", timeout=30)
    assert messages_resp.status_code == 200
    assert messages_resp.json() == []


def test_execute_is_disabled_without_isolated_runner(http, api_url):
    response = http.post(f"{api_url}/execute", params={"code": "print(2+3*4)"}, timeout=30)
    assert response.status_code == 403
    assert "disabled" in response.json()["detail"]


def test_search_returns_structured_results(http, api_url):
    response = http.post(
        f"{api_url}/search",
        params={"query": "latest AI developer tooling", "max_results": 3},
        timeout=45,
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0
    first = data[0]
    assert set(["title", "body", "url"]).issubset(first.keys())


def test_imagine_returns_generated_image_payload(http, api_url):
    response = http.post(
        f"{api_url}/imagine",
        json={"prompt": "A neon-lit owl reading code in a cyberpunk library"},
        timeout=120,
    )
    assert response.status_code == 200
    data = response.json()
    assert data.get("success") is True
    assert isinstance(data.get("image"), str) and len(data["image"]) > 100
    assert "description" in data

def test_companion_profiles_and_contact_not_exposed(http, api_url):
    response = http.get(f"{api_url}/companions", timeout=30)
    assert response.status_code == 200
    profiles = response.json()
    assert {p["id"] for p in profiles} == {"selene", "atlas", "iris"}
    assert all(p["implementation"] == "shared_model_specialist_profile" for p in profiles)
    assert all(set(p) == {"id", "name", "role", "implementation"} for p in profiles)


def test_daily_lesson_is_stable_and_validates_date(http, api_url):
    first = http.get(f"{api_url}/daily-lesson", params={"day": "2026-11-16"}, timeout=30)
    second = http.get(f"{api_url}/daily-lesson", params={"day": "2026-11-16"}, timeout=30)
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert first.json()["date"] == "2026-11-16"
    assert first.json()["scheduled_notification"] is False
    invalid = http.get(f"{api_url}/daily-lesson", params={"day": "not-a-date"}, timeout=30)
    assert invalid.status_code == 422
