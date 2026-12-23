from pathlib import Path

from backend import ai_coach
from backend.hand_parser import parse_ggpoker_file


class _Fake503Error(Exception):
    code = 503


class _FakeModels:
    def __init__(self):
        self.calls = []

    def generate_content(self, model, contents):
        self.calls.append(model)
        raise _Fake503Error("503 Service Unavailable")


class _FakeClient:
    def __init__(self, api_key):
        self.models = _FakeModels()


def test_ai_coach_503_triggers_retries_and_offline_fallback(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key-for-test")
    monkeypatch.setenv("GEMINI_MODELS", "primary-model-x,fallback-lite-y")
    monkeypatch.setattr(ai_coach, "get_ai_settings", lambda: {"primary_model": "", "fallback_model": ""})

    sleeps = []
    spot = {
        "context_header": "6-Max Cash 100bb • BTN vs BB • Turn",
        "concept_tag": "Pot Odds & Nut Flush Draw",
        "hero_cards": ["As", "Js"],
        "board_cards": ["Ks", "9h", "4d", "2s"],
        "correct_action": "Call",
        "explanation": "12 outs limpos com boas odds.",
        "math_metrics": {"spr": 4.11, "pot_odds_pct": 25.0, "equity_pct": 25.8},
        "outs": {"total_outs": 12, "summary": "12 outs"},
    }

    res = ai_coach.analyze_spot(
        spot,
        chosen_action="Call",
        client_factory=lambda k: _FakeClient(k),
        sleep_fn=lambda s: sleeps.append(s),
    )

    assert res["fallback_triggered"] is True
    assert res["engine_used"] == "Modo Offline Determinístico"
    # 2 models × 2 retries = 4 sleep calls (1.0, 2.5, 1.0, 2.5)
    assert sleeps == [1.0, 2.5, 1.0, 2.5]
    assert "### 1. Diagnóstico Matemático" in res["markdown"]
    assert "### 2. Leitura Estratégica" in res["markdown"]
    assert "### 3. Ajuste Prático" in res["markdown"]


def test_ggpoker_sample_parser_all_in_ev_and_4_leak_tags():
    sample_path = Path(__file__).resolve().parent.parent / "sample_data" / "ggpoker_sample.txt"
    hands = parse_ggpoker_file(sample_path.read_text(encoding="utf-8"))
    assert len(hands) == 4

    all_tags = set()
    for h in hands:
        all_tags.update(h["leak_tags"])

    assert "Min-3-Bet / Sizing Pequeno" in all_tags
    assert "Call de 3-Bet OOP Marginal" in all_tags
    assert "Overbet de Valor no River" in all_tags
    assert "Stack-Off em Bordo Trincado/Dobrado" in all_tags

    # HD100001 went all-in on FLOP
    h1 = next(h for h in hands if h["hand_id"] == "HD100001")
    assert h1["all_in_street"] == "flop"
    assert h1["all_in_equity_pct"] is not None
    assert h1["ev_diff_bb"] is not None

    # HD100004 went all-in PREFLOP (AA vs KK -> ~82%)
    h4 = next(h for h in hands if h["hand_id"] == "HD100004")
    assert h4["all_in_street"] == "preflop"
    assert 75.0 <= h4["all_in_equity_pct"] <= 88.0
