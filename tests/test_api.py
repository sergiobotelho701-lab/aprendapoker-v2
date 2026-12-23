from fastapi.testclient import TestClient

from backend.database import init_db
from backend.main import app


init_db()
client = TestClient(app)


def test_api_health_and_curriculum():
    assert client.get("/api/health").json()["status"] == "ok"
    cur = client.get("/api/curriculum").json()
    assert len(cur["modules"]) == 6


def test_api_ranges_and_explorer_simulate():
    mat = client.get("/api/ranges/matrix?format=6max_100bb&scenario=RFI&position=BTN").json()
    assert mat["summary"]["total_classes"] == 169
    assert mat["summary"]["total_combos"] == 1326

    sim = client.post(
        "/api/explorer/simulate",
        json={
            "hero_cards": ["Qh", "Th"],
            "board_cards": ["Js", "8d", "3c", "2d", "Kc"],
            "villain_range": "Kx, Jx, QTs+, 22+",
            "pot_bb": 22,
            "call_bb": 16,
        },
    ).json()
    assert sim["method"] == "exact_river"
    assert sim["hero_equity_pct"] < 10.0
    assert sim["pot_odds_eval"]["is_plus_ev"] is False


def test_api_ai_models_and_lab_sample():
    models = client.get("/api/ai/models").json()
    assert "models" in models
    assert "configured" in models

    lab = client.post("/api/lab/import-sample").json()
    assert lab["ok"] is True
    assert lab["imported"] == 4
