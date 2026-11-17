import asyncio
import unittest
from backend.internet_access import InternetAccess


class InternetAccessTests(unittest.IsolatedAsyncioTestCase):
    async def test_transient_failure_retries_and_records_success(self):
        calls = []
        async def provider(query, limit):
            calls.append((query, limit))
            if len(calls) == 1:
                raise OSError("temporary outage")
            return [{"href": "https://example.com", "body": "evidence"}]
        access = InternetAccess(provider, retry_delay=0)
        result = await access.search("public topic", 99)
        self.assertEqual(result["status"], "excerpts_only")
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[-1][1], 5)
        self.assertEqual(access.status()["search_provider"], "reachable")
        self.assertIsNotNone(access.status()["last_checked_at"])

    async def test_outage_opens_cooldown_and_recovers(self):
        calls = 0
        failing = True
        async def provider(query, limit):
            nonlocal calls
            calls += 1
            if failing:
                raise OSError("down")
            return []
        access = InternetAccess(provider, retry_delay=0, cooldown=30)
        self.assertEqual((await access.search("topic"))["status"], "unavailable")
        await access.search("another topic")
        self.assertEqual(calls, 2)
        self.assertGreater(access.status()["retry_after_seconds"], 0)
        access._retry_after = 0
        failing = False
        self.assertEqual((await access.search("topic"))["status"], "no_results")
        self.assertEqual(access.status()["search_provider"], "reachable")

    async def test_private_identifiers_never_reach_provider(self):
        async def provider(query, limit):
            self.fail("private query reached provider")
        access = InternetAccess(provider)
        for query in ["My SSN is 123-45-6789", "account number 12345678", "password secret"]:
            self.assertEqual((await access.search(query))["status"], "privacy_blocked")
        self.assertEqual(access.status()["search_provider"], "not_checked")

    async def test_timeout_returns_unavailable(self):
        async def provider(query, limit):
            await asyncio.sleep(1)
        access = InternetAccess(provider, timeout=.001, retry_delay=0)
        self.assertEqual((await access.search("topic"))["status"], "unavailable")

    async def test_cancellation_propagates_and_releases_slot(self):
        async def provider(query, limit):
            raise asyncio.CancelledError()
        access = InternetAccess(provider)
        with self.assertRaises(asyncio.CancelledError):
            await access.search("topic")
        self.assertEqual(access._gate._value, 2)

    async def test_overload_is_bounded(self):
        async def provider(query, limit):
            return []
        access = InternetAccess(provider)
        await access._gate.acquire()
        await access._gate.acquire()
        self.assertEqual((await access.search("topic"))["status"], "busy")
