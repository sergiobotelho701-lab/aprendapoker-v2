import pytest

from backend.math_engine import (
    calculate_equity,
    calculate_ev_call,
    calculate_mdf,
    calculate_outs,
    calculate_pot_odds,
    calculate_spr,
    parse_range_to_combos,
)


def test_turn_exact_6_outs_overcards():
    # Pure 6-out overcard spot: Kh Qd vs 7c 7h on 9h 9d 4c 2s -> 6/44 = 13.64%
    res = calculate_equity(["Kh", "Qd"], ["7c", "7h"], board_cards=["9h", "9d", "4c", "2s"])
    assert res["method"] == "exact_turn"
    assert res["samples"] == 44
    assert abs(res["hero_equity_pct"] - 13.64) <= 0.2


def test_turn_exact_trips_board_with_quads_kicker():
    # On 8h 8d 8c 3d, 8s gives 8888K > 88887, so exact equity is 7/44 = 15.91%
    res = calculate_equity(["Kh", "Qd"], ["7c", "7h"], board_cards=["8h", "8d", "8c", "3d"])
    assert res["method"] == "exact_turn"
    assert res["samples"] == 44
    assert abs(res["hero_equity_pct"] - 15.91) <= 0.2


def test_river_q_high_vs_value_range_is_low():
    # Qh Th on Js 8d 3c 2d Kc is Q-high (no straight), equity vs value range must be < 10%
    res = calculate_equity(
        ["Qh", "Th"],
        "Kx, Jx, QTs+, 22+",
        board_cards=["Js", "8d", "3c", "2d", "Kc"],
    )
    assert res["method"] == "exact_river"
    assert res["hero_equity_pct"] < 10.0


def test_river_straight_is_recognized_accurately():
    # Qh Th on Js 9d 3c 2d Kc makes a King-high straight (K-Q-J-T-9)
    res = calculate_equity(
        ["Qh", "Th"],
        "Kx, Jx, QTs+, 22+",
        board_cards=["Js", "9d", "3c", "2d", "Kc"],
    )
    assert res["method"] == "exact_river"
    assert res["hero_equity_pct"] > 90.0


def test_turn_nut_flush_draw_overcard_outs_and_equity():
    # As Js on turn Ks 9h 4d 2s vs top pair/set -> ~25-27% and lists spades + Aces
    res = calculate_equity(
        ["As", "Js"],
        "KK, 99, 44, KQ, KJ, KT",
        board_cards=["Ks", "9h", "4d", "2s"],
    )
    assert 20.0 <= res["hero_equity_pct"] <= 30.0
    outs = calculate_outs(["As", "Js"], ["Ks", "9h", "4d", "2s"], "KK, 99, 44, KQ, KJ, KT")
    assert outs["total_outs"] >= 9
    out_cards = {o["card"] for o in outs["outs"]}
    assert "Qs" in out_cards
    assert "Ts" in out_cards
    assert "Ah" in out_cards


def test_spr_and_core_formulas():
    assert calculate_spr(90, 12) == 7.5
    assert calculate_pot_odds(18, 6) == 25.0
    assert calculate_mdf(12, 6) == 66.67
    assert calculate_ev_call(27.3, 18, 6) > 0.0
    assert calculate_ev_call(13.6, 16, 12) < 0.0


def test_card_removal_in_range_expansion():
    combos_clean = parse_range_to_combos("AA", dead_cards=[])
    combos_blocked = parse_range_to_combos("AA", dead_cards=["As", "Kd"])
    assert len(combos_clean) == 6
    assert len(combos_blocked) == 3
