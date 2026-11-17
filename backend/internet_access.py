"""Bounded search retries and honest last-observed provider status; no query storage."""
import asyncio
from datetime import datetime, timezone
import re
import time


class InternetAccess:
    def __init__(self, provider, timeout=12, retry_delay=0.5, cooldown=30):
        self.provider = provider
        self.timeout = timeout
        self.retry_delay = retry_delay
        self.cooldown = cooldown
        self._retry_after = 0
        self._state = "not_checked"
        self._checked_at = None
        self._gate = asyncio.Semaphore(2)

    def status(self):
        return {"search_provider": self._state, "last_checked_at": self._checked_at,
                "retry_after_seconds": max(0, round(self._retry_after - time.monotonic())),
                "scope": "Last search-provider result; not a guarantee of internet or LLM availability."}

    async def search(self, query, limit=5):
        query = query.strip()
        if not query:
            return {"status": "no_results", "results": []}
        if re.search(r"\b(?:ssn|social security number|password|account number)\b|\b\d{3}-\d{2}-\d{4}\b", query, re.I):
            return {"status": "privacy_blocked", "results": []}
        if time.monotonic() < self._retry_after:
            return {"status": "unavailable", "results": []}
        # Refuse overload quickly rather than accumulating an unbounded wait queue.
        try:
            await asyncio.wait_for(self._gate.acquire(), timeout=0.25)
        except asyncio.TimeoutError:
            return {"status": "busy", "results": []}
        try:
            if time.monotonic() < self._retry_after:
                return {"status": "unavailable", "results": []}
            for attempt in range(2):
                try:
                    results = await asyncio.wait_for(self.provider(query[:500], max(1, min(limit, 5))), self.timeout)
                    self._state = "reachable"
                    self._checked_at = datetime.now(timezone.utc).isoformat()
                    self._retry_after = 0
                    return {"status": "excerpts_only" if results else "no_results", "results": results}
                except (Exception,) as error:
                    # Cancellation propagates (CancelledError is a BaseException).
                    if attempt == 0:
                        await asyncio.sleep(self.retry_delay)
            self._state = "unavailable"
            self._checked_at = datetime.now(timezone.utc).isoformat()
            self._retry_after = time.monotonic() + self.cooldown
            return {"status": "unavailable", "results": []}
        finally:
            self._gate.release()
