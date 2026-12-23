"""Carregamento, validação e análise das Matrizes 13×13 (ranges_data.json)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from backend.math_engine import RANKS, all_169_hand_classes, count_combos_for_class

RANGES_FILE = Path(__file__).parent / "ranges_data.json"

# Ordem dos ranks na grade: A (row 0) até 2 (row 12)
RANK_DESC = list(reversed(RANKS))  # ['A', 'K', 'Q', ..., '2']

EXPLORER_PRESETS = [
    {
        "id": "utg_open_15",
        "label": "UTG Open ~15%",
        "range_spec": "22+, ATs+, A5s-A2s, KTs+, QTs+, J9s+, T9s, 98s, 87s, AJo+, KQo",
        "description": "Range tight de abertura UTG 6-Max 100bb.",
    },
    {
        "id": "btn_open_40",
        "label": "BTN Open ~40%",
        "range_spec": "22+, A2s+, K2s+, Q4s+, J6s+, T6s+, 96s+, 85s+, 74s+, 63s+, 53s+, 43s, A2o+, K8o+, Q9o+, J9o+, T8o+, 98o, 87o",
        "description": "Range amplo de roubo no Botão 6-Max 100bb.",
    },
    {
        "id": "three_bet_8",
        "label": "3-Bet Range ~8%",
        "range_spec": "TT+, AQs+, A5s-A3s, KJs+, QJs, AQo+, KQo",
        "description": "Range polarizado/linear de 3-bet ~8% (valor + bluffs A5s-A3s).",
    },
    {
        "id": "call_bb_30",
        "label": "Call BB ~30%",
        "range_spec": "99-22, AJs-A2s, KTs-K5s, QTs-Q7s, JTs-J8s, T9s-T7s, 98s-97s, 87s-86s, 76s-75s, 65s, 54s, AJo-A8o, KJo-K9o, QJo-Q9o, JTo-J9o, T9o",
        "description": "Range típico de defesa (flat call) do Big Blind vs BTN.",
    },
]


@lru_cache(maxsize=1)
def load_ranges_data() -> Dict[str, object]:
    with RANGES_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_catalog() -> Dict[str, object]:
    data = load_ranges_data()
    catalog: Dict[str, object] = {}
    for fmt, fmt_obj in data.items():
        if not isinstance(fmt_obj, dict):
            continue
        scenarios = {}
        for key, val in fmt_obj.items():
            if key == "label":
                continue
            scenarios[key] = list(val.keys())
        catalog[fmt] = {
            "label": fmt_obj.get("label", fmt),
            "scenarios": scenarios,
        }
    return catalog


def get_matrix(fmt: str, scenario: str, position: str) -> Dict[str, str]:
    data = load_ranges_data()
    fmt_obj = data.get(fmt)
    if not isinstance(fmt_obj, dict):
        raise KeyError(f"Formato inválido: {fmt}")
    scen_obj = fmt_obj.get(scenario)
    if not isinstance(scen_obj, dict):
        raise KeyError(f"Cenário inválido '{scenario}' para '{fmt}'")
    matrix = scen_obj.get(position)
    if not isinstance(matrix, dict):
        raise KeyError(f"Posição inválida '{position}' em '{fmt}/{scenario}'")
    return matrix


def summarize_matrix(matrix: Dict[str, str]) -> Dict[str, object]:
    """Calcula combos e % total por ação (soma total = 1.326 combos)."""
    action_combos: Dict[str, int] = {}
    total_combos = 0
    for hc, action in matrix.items():
        c = count_combos_for_class(hc)
        total_combos += c
        action_combos[action] = action_combos.get(action, 0) + c

    summary = []
    for action, combos in sorted(action_combos.items(), key=lambda x: -x[1]):
        pct = round((combos / total_combos) * 100.0, 1) if total_combos else 0.0
        summary.append({"action": action, "combos": combos, "pct": pct})

    return {
        "total_classes": len(matrix),
        "total_combos": total_combos,
        "actions": summary,
    }


def class_to_grid_coords(hand_class: str) -> Tuple[int, int]:
    """Mapeia 'AA' -> (0,0), 'AKs' -> (0,1), 'AKo' -> (1,0)."""
    r1 = RANK_DESC.index(hand_class[0])
    r2 = RANK_DESC.index(hand_class[1])
    if len(hand_class) == 2 or r1 == r2:
        return r1, r1
    if hand_class.endswith("s"):
        return min(r1, r2), max(r1, r2)
    return max(r1, r2), min(r1, r2)


def grid_coords_to_class(row: int, col: int) -> str:
    if row == col:
        return f"{RANK_DESC[row]}{RANK_DESC[col]}"
    if row < col:
        return f"{RANK_DESC[row]}{RANK_DESC[col]}s"
    return f"{RANK_DESC[col]}{RANK_DESC[row]}o"


def classify_frontier_hands(matrix: Dict[str, str]) -> Tuple[List[str], List[str]]:
    """Separa mãos de fronteira/borda (vizinhas de outra ação na grade 13×13) das mãos claras."""
    frontier: List[str] = []
    clear: List[str] = []
    for hc, action in matrix.items():
        r, c = class_to_grid_coords(hc)
        is_border = False
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < 13 and 0 <= nc < 13:
                neighbor = grid_coords_to_class(nr, nc)
                if matrix.get(neighbor) != action:
                    is_border = True
                    break
        if is_border:
            frontier.append(hc)
        else:
            clear.append(hc)
    return frontier, clear


def validate_all_matrices() -> List[Dict[str, object]]:
    """Valida que todas as matrizes têm 169 classes e soma exata de 1.326 combos."""
    expected = set(all_169_hand_classes())
    results = []
    data = load_ranges_data()
    for fmt, fmt_obj in data.items():
        if not isinstance(fmt_obj, dict):
            continue
        for scen, scen_obj in fmt_obj.items():
            if scen == "label":
                continue
            for pos, matrix in scen_obj.items():
                keys = set(matrix.keys())
                total_combos = sum(count_combos_for_class(k) for k in keys)
                results.append({
                    "format": fmt,
                    "scenario": scen,
                    "position": pos,
                    "class_count": len(keys),
                    "total_combos": total_combos,
                    "valid": (keys == expected and total_combos == 1326),
                })
    return results


def get_matrix_payload(fmt: str, scenario: str, position: str) -> Dict[str, object]:
    matrix = get_matrix(fmt, scenario, position)
    stats = summarize_matrix(matrix)
    data = load_ranges_data()
    fmt_label = data[fmt]["label"]  # type: ignore[index]
    return {
        "format": fmt,
        "format_label": fmt_label,
        "scenario": scenario,
        "position": position,
        "matrix": matrix,
        "summary": stats,
    }


def get_presets() -> List[Dict[str, str]]:
    return EXPLORER_PRESETS
