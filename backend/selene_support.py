"""Small, dependency-free helpers for Selene's finance prototype."""
from datetime import date, datetime, timezone
from urllib.parse import urlsplit
import re

SPECIALISTS = {
    "selene": {
        "name": "Selene",
        "role": "Finance research, budgeting, and patient tutoring",
        "instruction": "Focus on financial education and practical planning. Ask about goals before personalizing suggestions.",
    },
    "atlas": {
        "name": "Atlas",
        "role": "Systems, device architecture, and power planning",
        "instruction": "Support Selene with systems and energy planning. Ask for measured watts, runtime, peak loads, and location before sizing hardware. Never claim software generates energy or 5G supplies electricity.",
    },
    "iris": {
        "name": "Iris",
        "role": "Creative learning, visual concepts, and image prompts",
        "instruction": "Support Selene with creative explanations and requested images. Distinguish illustrative imagery from accurate data charts; never invent financial data in an image.",
    },
}

# Prompts are learning exercises, not personalized investment recommendations.
LESSONS = [
    ("Cash flow", "List your monthly income and essential expenses. What remains, and which amounts are uncertain?"),
    ("Emergency planning", "List the unexpected expenses you want to prepare for. Which would be most disruptive?"),
    ("Debt inventory", "List each balance, interest rate, minimum payment, and due date. What information is missing?"),
    ("Investment goals", "Describe a goal, its time horizon, and how much uncertainty you can tolerate."),
    ("Reading a company report", "Choose a company and locate its latest official filing. Identify the reporting period before discussing the figures."),
    ("Diversification", "Ask Selene to explain diversification with a hypothetical example, then describe the limits in your own words."),
    ("Weekly reflection", "Review one financial decision this week. What evidence helped, and what will you check next time?"),
]

def daily_lesson(day: date) -> dict:
    title, prompt = LESSONS[day.toordinal() % len(LESSONS)]
    return {"date": day.isoformat(), "title": title, "prompt": prompt,
            "kind": "educational_exercise", "scheduled_notification": False}

def public_research_query(query: str) -> str:
    # Minimize accidental contact-data sharing. The UI also requires research opt-in.
    query = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[email removed]", query)
    query = re.sub(r"(?<!\w)(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}(?!\w)", "[phone removed]", query)
    return query[:500]

def normalize_sources(results) -> list:
    sources, seen = [], set()
    for item in results:
        url = item.get("href") or item.get("url") or ""
        try:
            parsed = urlsplit(url)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
                continue
        except ValueError:
            continue
        if url in seen:
            continue
        seen.add(url)
        sources.append({
            "id": len(sources) + 1,
            "title": str(item.get("title") or parsed.hostname)[:240],
            "url": url,
            "excerpt": str(item.get("body") or "")[:1200],
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "verification": "search_excerpt_only",
        })
        if len(sources) == 5:
            break
    return sources
