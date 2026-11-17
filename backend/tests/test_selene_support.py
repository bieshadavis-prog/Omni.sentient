from datetime import date
from backend.selene_support import daily_lesson, normalize_sources, public_research_query


def test_sources_reject_non_web_links_and_duplicates():
    result = normalize_sources([
        {"href": "javascript:alert(1)", "title": "unsafe"},
        {"href": "https://example.com/report", "title": "report", "body": "excerpt"},
        {"href": "https://example.com/report", "title": "duplicate"},
        {"href": "https://user:password@example.com/private"},
    ])
    assert len(result) == 1
    assert result[0]["id"] == 1
    assert result[0]["verification"] == "search_excerpt_only"
    assert result[0]["retrieved_at"]


def test_research_query_removes_contact_details():
    query = public_research_query("Contact 202-555-0123 or example@example.com about stocks")
    assert "202-555-0123" not in query
    assert "example@example.com" not in query
    assert "stocks" in query


def test_lesson_repeatability_and_rotation():
    today = daily_lesson(date(2026, 11, 16))
    assert today == daily_lesson(date(2026, 11, 16))
    assert today["title"] != daily_lesson(date(2026, 11, 17))["title"]
    assert today["scheduled_notification"] is False
