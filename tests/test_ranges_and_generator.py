import random

from backend.ranges import validate_all_matrices
from backend.spot_generator import POSTFLOP_SCENARIOS, generate_spot


def test_all_13x13_matrices_have_169_classes_and_1326_combos():
    results = validate_all_matrices()
    assert len(results) >= 15
    for r in results:
        assert r["class_count"] == 169, f"Failed class count for {r}"
        assert r["total_combos"] == 1326, f"Failed combo sum for {r}"
        assert r["valid"] is True


def test_procedural_generator_20_distinct_spots_no_spoilers():
    rng = random.Random(123)
    seen_keys = set()
    spoiler_terms = ["Pot Control", "Defesa MDF", "Bordo Trincado", "Mão de Borda", "Nash", "Blefe"]

    for _ in range(20):
        spot = generate_spot("mod1_rfi", exclude_keys=seen_keys, rng=rng)
        assert spot["dedup_key"] not in seen_keys
        seen_keys.add(spot["dedup_key"])
        header = spot["context_header"]
        for term in spoiler_terms:
            assert term.lower() not in header.lower(), f"Spoiler found in header: {header}"
        assert len(spot["hero_cards"]) == 2
        assert spot["correct_action"] in spot["options"]
        assert spot["matrix_meta"] is not None

    assert len(seen_keys) == 20


def test_postflop_scenarios_count_and_coherence():
    assert len(POSTFLOP_SCENARIOS) >= 24
    rng = random.Random(7)
    for mod_id in ("mod4_postflop_math", "mod5_board_texture"):
        spot = generate_spot(mod_id, rng=rng)
        assert spot["math_metrics"]["equity_pct"] is not None
        assert spot["math_metrics"]["spr"] is not None
        assert spot["correct_action"] in spot["options"]
        assert " • " in spot["context_header"]
