"""Exercise the actual new route definitions without MongoDB or LLM services."""
import ast
from pathlib import Path
import unittest
import httpx
from fastapi import FastAPI, APIRouter, HTTPException
from pydantic import BaseModel, Field
from backend.advisory_tools import messenger_draft, game_economy, dna_learning


def isolated_app():
    names = {"MessengerDraftRequest", "GameSimulationRequest", "DnaLearningRequest",
             "prepare_messenger_draft", "send_messenger_message", "simulate_game", "analyze_dna"}
    source = Path(__file__).resolve().parents[1] / "server.py"
    tree = ast.parse(source.read_text())
    nodes = [node for node in tree.body if getattr(node, "name", None) in names]
    assert len(nodes) == len(names), "Route harness must cover every new definition"
    namespace = {"BaseModel": BaseModel, "Field": Field, "HTTPException": HTTPException,
                 "api_router": APIRouter(prefix="/api"), "messenger_draft": messenger_draft,
                 "game_economy": game_economy, "dna_learning": dna_learning}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), namespace)
    app = FastAPI()
    app.include_router(namespace["api_router"])
    return app


class AdvisoryRouteTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=isolated_app()), base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_send_is_blocked_even_with_confirmation(self):
        response = await self.client.post("/api/messenger/send", json={"confirmed": True})
        self.assertEqual(response.status_code, 503)
        self.assertIn("No message was sent", response.json()["detail"])

    async def test_draft_validation_and_content(self):
        response = await self.client.post("/api/messenger/draft", json={"recipient_psid": "1234", "text": "Hello"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["sent"])
        invalid = await self.client.post("/api/messenger/draft", json={"recipient_psid": "Alice", "text": "hello"})
        self.assertEqual(invalid.status_code, 422)

    async def test_simulation_and_bounds(self):
        response = await self.client.post("/api/games/simulate", json={"volatility": 0})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["mean_final_resources"], 160)
        invalid = await self.client.post("/api/games/simulate", json={"turns": 999999})
        self.assertEqual(invalid.status_code, 422)

    async def test_dna_validation(self):
        response = await self.client.post("/api/biology/analyze", json={"sequence": "ACGT"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["gc_percent"], 50)
        invalid = await self.client.post("/api/biology/analyze", json={"sequence": "XYZ"})
        self.assertEqual(invalid.status_code, 422)


if __name__ == "__main__":
    unittest.main()
