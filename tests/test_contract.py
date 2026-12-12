"""Run before every push: uv run pytest -q"""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import app
from backend.models import Report

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "report_heat.json"


def test_fixture_matches_contract():
    Report.model_validate_json(FIXTURE.read_text())


def test_mock_stream_ends_with_report(monkeypatch):
    monkeypatch.setenv("APP_MODE", "mock")
    res = TestClient(app).post("/api/check", json={"problem": "62 degrees at 9pm"})
    events = [json.loads(line) for line in res.text.splitlines()]
    assert events[0]["type"] == "step"
    assert events[-1]["type"] == "report"
    assert events[-1]["report"]["mode"] == "mock"


def test_page_loads():
    assert TestClient(app).get("/").status_code == 200
