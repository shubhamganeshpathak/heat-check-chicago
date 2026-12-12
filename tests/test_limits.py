import json

from fastapi.testclient import TestClient

from backend import app as module


def test_cap_stops_live_checks(monkeypatch):
    async def fake(req):
        yield module.Step(agent="orchestrator", status="done", message="ran")

    monkeypatch.setenv("APP_MODE", "live")
    monkeypatch.setenv("MAX_LIVE_CHECKS", "2")
    monkeypatch.setattr(module, "used", 0)
    monkeypatch.setattr(module.orchestrator, "run", fake)
    client = TestClient(module.app)
    kinds = [json.loads(client.post("/api/check", json={"problem": "cold"}).text.splitlines()[-1])["type"] for _ in range(3)]
    assert kinds == ["step", "step", "error"]
