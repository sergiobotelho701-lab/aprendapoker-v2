"""Utilitário para gerar backend/ranges_data.json com matrizes 13×13 completas (169 classes = 1.326 combos)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from backend.math_engine import all_169_hand_classes, parse_range_to_combos, hand_class_from_ids

ALL_CLASSES = all_169_hand_classes()


def _classes_from_spec(spec: str) -> set[str]:
    if not spec.strip():
        return set()
    combos = parse_range_to_combos(spec)
    return {hand_class_from_ids(c1, c2) for c1, c2 in combos}


def _build_matrix(action_specs: Dict[str, str], default_action: str = "Fold") -> Dict[str, str]:
    """Constrói mapa completo de 169 classes -> ação. A ordem das chaves dá prioridade."""
    matrix = {hc: default_action for hc in ALL_CLASSES}
    # Aplica da menor prioridade para a maior (inverte ordem para que o primeiro vença)
    for action, spec in reversed(list(action_specs.items())):
        for hc in _classes_from_spec(spec):
            matrix[hc] = action
    return matrix


def generate_ranges_data() -> Dict[str, object]:
    data = {
        "6max_100bb": {
            "label": "6-Max Cash 100bb",
            "RFI": {
                "UTG": _build_matrix({
                    "Raise": "22+, ATs+, A5s-A2s, KTs+, QTs+, J9s+, T9s, 98s, 87s, 76s, 65s, AJo+, KQo",
                }),
                "HJ": _build_matrix({
                    "Raise": "22+, A8s+, A5s-A2s, K9s+, Q9s+, J9s+, T8s+, 98s, 87s, 76s, 65s, 54s, ATo+, KJo+, QJo",
                }),
                "CO": _build_matrix({
                    "Raise": "22+, A2s+, K7s+, Q8s+, J8s+, T8s+, 97s+, 86s+, 75s+, 65s, 54s, ATo+, KTo+, QTo+, JTo",
                }),
                "BTN": _build_matrix({
                    "Raise": "22+, A2s+, K2s+, Q4s+, J6s+, T6s+, 96s+, 85s+, 74s+, 63s+, 53s+, 43s, A2o+, K8o+, Q9o+, J9o+, T8o+, 98o, 87o",
                }),
                "SB": _build_matrix({
                    "Raise": "22+, A2s+, K4s+, Q6s+, J7s+, T7s+, 97s+, 86s+, 75s+, 64s+, 54s, A5o+, K9o+, Q9o+, J9o+, T9o",
                }),
            },
            "vs_open": {
                "BB_vs_BTN": _build_matrix({
                    "3-Bet": "TT+, AQs+, A5s-A2s, KJs+, QJs, AQo+, KQo, 76s, 65s, 54s, K5s-K4s",
                    "Call": "99-22, AJs-A2s, KTs-K2s, QTs-Q4s, JTs-J6s, T9s-T6s, 98s-96s, 87s-85s, 75s, 64s, 53s, 43s, AJo-A7o, KJo-K9o, QJo-Q9o, JTo-J9o, T9o-T8o, 98o, 87o",
                }),
                "BB_vs_UTG": _build_matrix({
                    "3-Bet": "JJ+, AKs, A5s-A4s, KQs, AKo",
                    "Call": "TT-22, AQs-A9s, A3s-A2s, KJs-K9s, QJs-Q9s, JTs-J9s, T9s-T8s, 98s, 87s, 76s, 65s, 54s, AQo-AJo, KQo",
                }),
                "BTN_vs_CO": _build_matrix({
                    "3-Bet": "TT+, AJs+, A5s-A3s, KQs, KJs, QJs, AQo+, KQo, 76s, 65s, 54s",
                    "Call": "99-22, ATs-A7s, KTs-K9s, QTs-Q9s, JTs-J9s, T9s-T8s, 98s, 87s, AJo-ATo, KJo, QJo",
                }),
                "CO_vs_UTG": _build_matrix({
                    "3-Bet": "QQ+, AKs, AQs, A5s-A4s, KQs, AKo",
                    "Call": "JJ-55, AJs-ATs, KJs-KTs, QJs-QTs, JTs, T9s, 98s, 87s, AQo",
                }),
                "SB_vs_BTN": _build_matrix({
                    "3-Bet": "99+, ATs+, A5s-A2s, KTs+, QTs+, J9s+, T9s, 98s, 87s, 76s, AJo+, KJo+, QJo",
                    "Call": "88-55, A9s-A7s, K9s, Q9s, J8s, T8s, 65s, 54s",
                }),
            },
            "vs_3bet": {
                "BTN_vs_BB_3bet": _build_matrix({
                    "4-Bet": "QQ+, AKs, AKo, A5s-A4s, K9s, AQo",
                    "Call": "JJ-44, AQs-A9s, KQs-KTs, QJs-Q9s, JTs-J9s, T9s-T8s, 98s, 87s, 76s, 65s, AJo, KQo",
                }),
                "CO_vs_BTN_3bet": _build_matrix({
                    "4-Bet": "QQ+, AKs, AKo, A5s-A4s, KQs",
                    "Call": "JJ-55, AQs-ATs, KJs-KTs, QJs-QTs, JTs, T9s, 98s, 87s, AQo",
                }),
                "UTG_vs_BTN_3bet": _build_matrix({
                    "4-Bet": "KK+, AKs, AKo, A5s",
                    "Call": "QQ-77, AQs-ATs, KQs-KJs, QJs, JTs, T9s, 98s, AQo",
                }),
            },
        },
        "3max_15bb": {
            "label": "3-Max Short Stack 15bb",
            "Push/Fold": {
                "BTN": _build_matrix({
                    "All-in": "22+, A2s+, K5s+, Q7s+, J8s+, T8s+, 97s+, 87s, 76s, 65s, 54s, A4o+, K9o+, Q9o+, J9o+, T9o",
                    "Raise": "AA-JJ, AKs, AQs",
                }),
                "SB": _build_matrix({
                    "All-in": "22+, A2s+, K2s+, Q4s+, J6s+, T6s+, 96s+, 85s+, 75s+, 64s+, 53s+, 43s, A2o+, K7o+, Q8o+, J8o+, T8o+, 98o, 87o",
                }),
                "BB_vs_BTN": _build_matrix({
                    "Call": "22+, A2s+, K6s+, Q8s+, J9s+, T9s, 98s, A5o+, K9o+, QTo+, JTo",
                }),
                "BB_vs_SB": _build_matrix({
                    "Call": "22+, A2s+, K2s+, Q6s+, J8s+, T8s+, 98s, 87s, A2o+, K7o+, Q9o+, J9o+, T9o",
                }),
            },
        },
        "3max_10bb": {
            "label": "3-Max Short Stack 10bb",
            "Push/Fold": {
                "BTN": _build_matrix({
                    "All-in": "22+, A2s+, K2s+, Q5s+, J7s+, T7s+, 96s+, 86s+, 75s+, 65s, 54s, A2o+, K8o+, Q9o+, J9o+, T9o, 98o",
                }),
                "SB": _build_matrix({
                    "All-in": "22+, A2s+, K2s+, Q2s+, J2s+, T4s+, 95s+, 85s+, 74s+, 63s+, 53s+, 43s, A2o+, K4o+, Q6o+, J7o+, T7o+, 97o+, 86o+, 76o",
                }),
                "BB_vs_BTN": _build_matrix({
                    "Call": "22+, A2s+, K5s+, Q7s+, J8s+, T8s+, 98s, A3o+, K8o+, Q9o+, JTo",
                }),
                "BB_vs_SB": _build_matrix({
                    "Call": "22+, A2s+, K2s+, Q4s+, J6s+, T7s+, 97s+, 86s+, 76s, A2o+, K5o+, Q7o+, J8o+, T8o+, 98o",
                }),
            },
        },
    }
    return data


def main() -> None:
    out_path = Path(__file__).parent / "ranges_data.json"
    data = generate_ranges_data()
    out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
