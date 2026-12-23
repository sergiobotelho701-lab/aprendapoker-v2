"""Gerador Procedural de Spots v2.0 (Pré-Flop 70% fronteira + ≥24 cenários Pós-Flop).

Garante:
- ZERO spoilers em `context_header` (apenas formato, stack, posições e rua)
- `concept_tag` revelado somente após a submissão
- Cálculos pós-flop feitos AO VIVO via `math_engine.py` para 100% de coerência
"""

from __future__ import annotations

import random
import uuid
from typing import Dict, List, Optional, Sequence, Tuple

from backend.math_engine import (
    RANK_TO_INT,
    RANKS,
    SUITS,
    calculate_equity,
    calculate_ev_call,
    calculate_mdf,
    calculate_outs,
    calculate_pot_odds,
    calculate_spr,
    classify_hand_strength,
    hand_class_from_ids,
)
from backend.ranges import classify_frontier_hands, get_matrix, load_ranges_data


def _deal_cards_for_class(hand_class: str, rng: random.Random) -> List[str]:
    """Sorteia 2 cartas físicas válidas para uma classe ('AA', 'AKs', 'QJo')."""
    if len(hand_class) == 2:
        r = hand_class[0]
        s1, s2 = rng.sample(list(SUITS), 2)
        return [f"{r}{s1}", f"{r}{s2}"]
    r1, r2, kind = hand_class[0], hand_class[1], hand_class[2]
    if kind == "s":
        s = rng.choice(list(SUITS))
        return [f"{r1}{s}", f"{r2}{s}"]
    s1, s2 = rng.sample(list(SUITS), 2)
    return [f"{r1}{s1}", f"{r2}{s2}"]


def _permute_suits(cards: Sequence[str], suit_map: Dict[str, str]) -> List[str]:
    return [f"{c[0]}{suit_map[c[1].lower()]}" for c in cards]


def _random_suit_map(rng: random.Random) -> Dict[str, str]:
    shuffled = list(SUITS)
    rng.shuffle(shuffled)
    return dict(zip(SUITS, shuffled))


def _pos_label_and_hero(position_key: str) -> Tuple[str, str]:
    """Converte chave como 'BB_vs_BTN' -> ('BTN vs BB', 'BB')."""
    if "_vs_" in position_key:
        hero, rest = position_key.split("_vs_", 1)
        villain = rest.replace("_3bet", "")
        return f"{hero} vs {villain}", hero
    return position_key, position_key


# ---------------------------------------------------------------------------
# Configurações dos módulos pré-flop
# ---------------------------------------------------------------------------

PREFLOP_POOL_CONFIG = {
    "mod1_rfi": [
        ("6max_100bb", "RFI", "UTG", 100, ["Raise", "Fold"], "6-Max Cash 100bb"),
        ("6max_100bb", "RFI", "HJ", 100, ["Raise", "Fold"], "6-Max Cash 100bb"),
        ("6max_100bb", "RFI", "CO", 100, ["Raise", "Fold"], "6-Max Cash 100bb"),
        ("6max_100bb", "RFI", "BTN", 100, ["Raise", "Fold"], "6-Max Cash 100bb"),
        ("6max_100bb", "RFI", "SB", 100, ["Raise", "Fold"], "6-Max Cash 100bb"),
    ],
    "mod2_blinds": [
        ("6max_100bb", "vs_open", "BB_vs_BTN", 100, ["3-Bet", "Call", "Fold"], "6-Max Cash 100bb"),
        ("6max_100bb", "vs_open", "BB_vs_UTG", 100, ["3-Bet", "Call", "Fold"], "6-Max Cash 100bb"),
        ("6max_100bb", "vs_open", "SB_vs_BTN", 100, ["3-Bet", "Call", "Fold"], "6-Max Cash 100bb"),
        ("6max_100bb", "vs_open", "BTN_vs_CO", 100, ["3-Bet", "Call", "Fold"], "6-Max Cash 100bb"),
        ("6max_100bb", "vs_open", "CO_vs_UTG", 100, ["3-Bet", "Call", "Fold"], "6-Max Cash 100bb"),
    ],
    "mod3_3bet": [
        ("6max_100bb", "vs_3bet", "BTN_vs_BB_3bet", 100, ["4-Bet", "Call", "Fold"], "6-Max Cash 100bb"),
        ("6max_100bb", "vs_3bet", "CO_vs_BTN_3bet", 100, ["4-Bet", "Call", "Fold"], "6-Max Cash 100bb"),
        ("6max_100bb", "vs_3bet", "UTG_vs_BTN_3bet", 100, ["4-Bet", "Call", "Fold"], "6-Max Cash 100bb"),
        ("6max_100bb", "vs_open", "BTN_vs_CO", 100, ["3-Bet", "Call", "Fold"], "6-Max Cash 100bb"),
        ("6max_100bb", "vs_open", "SB_vs_BTN", 100, ["3-Bet", "Call", "Fold"], "6-Max Cash 100bb"),
    ],
    "mod6_short_stack": [
        ("3max_15bb", "Push/Fold", "BTN", 15, ["All-in", "Raise", "Fold"], "3-Max 15bb"),
        ("3max_15bb", "Push/Fold", "SB", 15, ["All-in", "Fold"], "3-Max 15bb"),
        ("3max_15bb", "Push/Fold", "BB_vs_BTN", 15, ["Call", "Fold"], "3-Max 15bb"),
        ("3max_15bb", "Push/Fold", "BB_vs_SB", 15, ["Call", "Fold"], "3-Max 15bb"),
        ("3max_10bb", "Push/Fold", "BTN", 10, ["All-in", "Fold"], "3-Max 10bb"),
        ("3max_10bb", "Push/Fold", "SB", 10, ["All-in", "Fold"], "3-Max 10bb"),
        ("3max_10bb", "Push/Fold", "BB_vs_BTN", 10, ["Call", "Fold"], "3-Max 10bb"),
        ("3max_10bb", "Push/Fold", "BB_vs_SB", 10, ["Call", "Fold"], "3-Max 10bb"),
    ],
}


def generate_preflop_spot(
    module_id: str,
    position_filter: Optional[str] = None,
    format_filter: Optional[str] = None,
    exclude_keys: Optional[set[str]] = None,
    rng: Optional[random.Random] = None,
) -> Dict[str, object]:
    """Gera um spot pré-flop dinâmico a partir das matrizes 13×13 (70% borda / 30% clara)."""
    rng = rng or random.Random()
    pool = PREFLOP_POOL_CONFIG[module_id]
    if format_filter:
        filtered = [p for p in pool if p[0] == format_filter]
        if filtered:
            pool = filtered
    if position_filter:
        filtered = [p for p in pool if position_filter.upper() in p[2].upper()]
        if filtered:
            pool = filtered

    fmt, scen, pos_key, stack_bb, options, fmt_label = rng.choice(pool)
    matrix = get_matrix(fmt, scen, pos_key)
    frontier, clear = classify_frontier_hands(matrix)

    # Tenta evitar repetição recente
    chosen_class = ""
    for _ in range(30):
        use_frontier = (rng.random() < 0.70 and len(frontier) > 0) or len(clear) == 0
        bucket = frontier if use_frontier else clear
        candidate = rng.choice(bucket)
        key = f"{fmt}:{scen}:{pos_key}:{candidate}"
        if not exclude_keys or key not in exclude_keys:
            chosen_class = candidate
            break
    if not chosen_class:
        chosen_class = rng.choice(frontier or list(matrix.keys()))

    correct_action = matrix[chosen_class]
    hero_cards = _deal_cards_for_class(chosen_class, rng)
    pos_display, hero_pos = _pos_label_and_hero(pos_key)

    # Calcular pote e contexto pré-flop realista sem spoiler
    if scen == "RFI":
        pot_bb = 1.5
        call_bb = 0.0
        prompt = f"Todos foldam até você no {hero_pos} ({stack_bb}bb efetivos). Qual a melhor ação?"
        concept_tag = f"RFI {hero_pos} — {'Mão de Borda' if chosen_class in frontier else 'Mão Clara'}"
    elif scen == "vs_open":
        pot_bb = 4.0 if hero_pos != "BB" else 3.5
        call_bb = 2.5 if hero_pos != "BB" else 1.5
        villain_pos = pos_key.split("_vs_", 1)[1]
        prompt = f"{villain_pos} abre para 2.5bb. Ação em você no {hero_pos} ({stack_bb}bb efetivos). O que fazer?"
        concept_tag = f"Defesa vs Open ({pos_display})"
    elif scen == "vs_3bet":
        pot_bb = 13.0
        call_bb = 7.5
        villain_pos = pos_key.split("_vs_", 1)[1].replace("_3bet", "")
        prompt = f"Você abriu do {hero_pos} para 2.5bb e {villain_pos} aplicou 3-bet para 10bb. Qual sua ação?"
        concept_tag = f"Jogo vs 3-Bet ({pos_display})"
    else:  # Push/Fold
        if "_vs_" in pos_key:
            villain_pos = pos_key.split("_vs_", 1)[1]
            pot_bb = float(stack_bb) + 1.0
            call_bb = float(stack_bb) - 1.0
            prompt = f"3-Max ({stack_bb}bb). {villain_pos} vai All-in direto. Você está no {hero_pos}. Qual a ação?"
            concept_tag = f"Nash Call {stack_bb}bb ({pos_display})"
        else:
            pot_bb = 1.5
            call_bb = 0.0
            prompt = f"3-Max ({stack_bb}bb efetivos). Ação em você no {hero_pos}. Qual a melhor jogada?"
            concept_tag = f"Nash Push/Fold {stack_bb}bb ({hero_pos})"

    pot_odds = calculate_pot_odds(pot_bb, call_bb) if call_bb > 0 else 0.0
    spr = calculate_spr(stack_bb, pot_bb)
    is_frontier = chosen_class in frontier
    explanation = (
        f"Com **{chosen_class}** em **{pos_display}** ({fmt_label}), a ação padrão da matriz 13×13 é **{correct_action}**. "
        + (
            "Essa é uma **mão de fronteira/borda** (vizinha de outra ação no grid), por isso merece atenção especial no treino."
            if is_frontier
            else "Essa mão está no núcleo claro dessa região do range."
        )
    )
    if call_bb > 0:
        explanation += f" As Pot Odds imediatas são **{pot_odds}%**."

    return {
        "spot_id": f"pre_{uuid.uuid4().hex[:10]}",
        "dedup_key": f"{fmt}:{scen}:{pos_key}:{chosen_class}",
        "module_id": module_id,
        "category": "preflop",
        "format": fmt,
        "format_label": fmt_label,
        "position": pos_display,
        "hero_position": hero_pos,
        "street": "Pré-Flop",
        # CABEÇALHO 100% NEUTRO (SEM SPOILER!)
        "context_header": f"{fmt_label} • {pos_display} • Pré-Flop",
        # RÓTULO DO CONCEITO (EXIBIR SOMENTE APÓS RESPONDER!)
        "concept_tag": concept_tag,
        "effective_stack_bb": float(stack_bb),
        "pot_bb": pot_bb,
        "bet_to_call_bb": call_bb,
        "hero_cards": hero_cards,
        "hero_hand_class": chosen_class,
        "board_cards": [],
        "villain_range": "",
        "prompt": prompt,
        "options": options,
        "correct_action": correct_action,
        "explanation": explanation,
        "is_frontier": is_frontier,
        "math_metrics": {
            "spr": spr,
            "pot_odds_pct": pot_odds if call_bb > 0 else None,
            "mdf_pct": None,
            "equity_pct": None,
            "ev_call_bb": None,
            "method": "range_matrix_13x13",
        },
        "outs": {"outs": [], "total_outs": 0, "summary": ""},
        "matrix_meta": {
            "format": fmt,
            "scenario": scen,
            "position": pos_key,
            "hero_hand_class": chosen_class,
        },
    }


# ---------------------------------------------------------------------------
# 24 Cenários Parametrizados Pós-Flop (12 Módulo 4 + 12 Módulo 5)
# ---------------------------------------------------------------------------

POSTFLOP_SCENARIOS: List[Dict[str, object]] = [
    # ==================== MÓDULO 4: POT ODDS, OUTS & MDF (12) ====================
    {
        "id": "m4_01",
        "module_id": "mod4_postflop_math",
        "format_label": "6-Max Cash 100bb",
        "position": "BTN vs BB",
        "street": "Turn",
        "hero_cards": ["As", "Js"],
        "board_cards": ["Ks", "9h", "4d", "2s"],
        "villain_range": "KK, 99, 44, KQ, KJ, KT",
        "effective_stack_bb": 74,
        "pot_bb": 18,
        "bet_to_call_bb": 6,
        "options": ["Call", "Fold", "Raise"],
        "correct_action": "Call",
        "concept_tag": "Pot Odds & Nut Flush Draw",
        "prompt": "O vilão aposta 6bb em um pote de 18bb no Turn. Qual a decisão correta?",
        "reason": "Com Nut Flush Draw + Overcard no Turn, você tem 12 outs limpos (~25–27% de equidade) precisando de apenas 25.0% pelas Pot Odds.",
    },
    {
        "id": "m4_02",
        "module_id": "mod4_postflop_math",
        "format_label": "6-Max Cash 100bb",
        "position": "BB vs BTN",
        "street": "River",
        "hero_cards": ["Qh", "Th"],
        "board_cards": ["Js", "8d", "3c", "2d", "Kc"],
        "villain_range": "Kx, Jx, QTs+, 22+",
        "effective_stack_bb": 60,
        "pot_bb": 22,
        "bet_to_call_bb": 16,
        "options": ["Call", "Fold"],
        "correct_action": "Fold",
        "concept_tag": "Blefe Quebrado no River (Q-high)",
        "prompt": "O vilão aposta 16bb em um pote de 22bb no River. Qual sua decisão?",
        "reason": "Você tem apenas Q-high sem valor de showdown contra o range de valor do vilão. Sua equidade é muito abaixo das Pot Odds de 42.1%.",
    },
    {
        "id": "m4_03",
        "module_id": "mod4_postflop_math",
        "format_label": "6-Max Cash 100bb",
        "position": "CO vs BTN",
        "street": "Turn",
        "hero_cards": ["Kh", "Qd"],
        "board_cards": ["9h", "9d", "4c", "2s"],
        "villain_range": "7c7h",
        "effective_stack_bb": 80,
        "pot_bb": 16,
        "bet_to_call_bb": 12,
        "options": ["Call", "Fold"],
        "correct_action": "Fold",
        "concept_tag": "Overcards sem Odds no Turn",
        "prompt": "Vilão aposta 12bb em pote de 16bb no Turn. Qual a melhor ação?",
        "reason": "Você tem apenas 6 outs (3 Reis + 3 Damas) = 13.6% de equidade no Turn, muito abaixo das Pot Odds de 42.9%.",
    },
    {
        "id": "m4_04",
        "module_id": "mod4_postflop_math",
        "format_label": "6-Max Cash 100bb",
        "position": "BB vs CO",
        "street": "Flop",
        "hero_cards": ["Ts", "9s"],
        "board_cards": ["Js", "8d", "3s"],
        "villain_range": "AA, KK, QQ, JJ, AJ, KJ",
        "effective_stack_bb": 92,
        "pot_bb": 12,
        "bet_to_call_bb": 4,
        "options": ["Call", "Fold", "Raise"],
        "correct_action": "Call",
        "concept_tag": "Combo Draw (Flush + OESD)",
        "prompt": "Vilão c-beta 4bb em um pote de 12bb no Flop. Qual a decisão correta?",
        "reason": "Você tem Flush Draw + Straight Draw de duas pontas (enorme equidade) pagando apenas 25% de Pot Odds.",
    },
    {
        "id": "m4_05",
        "module_id": "mod4_postflop_math",
        "format_label": "6-Max Cash 100bb",
        "position": "BTN vs UTG",
        "street": "Flop",
        "hero_cards": ["Ah", "5h"],
        "board_cards": ["Kh", "9h", "2c"],
        "villain_range": "AA, KK, AK, KQ, KJ",
        "effective_stack_bb": 88,
        "pot_bb": 14,
        "bet_to_call_bb": 5,
        "options": ["Call", "Fold", "Raise"],
        "correct_action": "Call",
        "concept_tag": "Nut Flush Draw + Odds Baratas",
        "prompt": "UTG c-beta 5bb em pote de 14bb no Flop. Qual a ação correta?",
        "reason": "Você precisa de 26.3% de equidade e o Nut Flush Draw (9 outs) com 2 cartas por vir supera com folga essa marca.",
    },
    {
        "id": "m4_06",
        "module_id": "mod4_postflop_math",
        "format_label": "6-Max Cash 100bb",
        "position": "BB vs BTN",
        "street": "River",
        "hero_cards": ["Kd", "Qd"],
        "board_cards": ["Ks", "8h", "4c", "2d", "3s"],
        "villain_range": "AA, KK, KQ, KJ, KT, 88, A8s, 76s, 65s, QJs, QTs, JTs",
        "effective_stack_bb": 58,
        "pot_bb": 24,
        "bet_to_call_bb": 8,
        "options": ["Call", "Fold"],
        "correct_action": "Call",
        "concept_tag": "Defesa MDF com Top Pair Forte",
        "prompt": "BTN aposta 8bb (1/3 do pote) em pote de 24bb no River. Qual sua ação?",
        "reason": "Aposta pequena no river exige defender ~75% (MDF). Seu Top Pair com ótimo kicker (KQ) vence boa parte dos bluffs e mãos piores.",
    },
    {
        "id": "m4_07",
        "module_id": "mod4_postflop_math",
        "format_label": "6-Max Cash 100bb",
        "position": "CO vs BB",
        "street": "Turn",
        "hero_cards": ["7h", "6h"],
        "board_cards": ["9d", "8c", "2s", "Ah"],
        "villain_range": "AA, 99, 88, AK, AQ, AJ, A9s",
        "effective_stack_bb": 76,
        "pot_bb": 16,
        "bet_to_call_bb": 14,
        "options": ["Call", "Fold"],
        "correct_action": "Fold",
        "concept_tag": "OESD vs Aposta Grande no Turn",
        "prompt": "Vilão aposta 14bb em um pote de 16bb no Turn. Qual a ação mais correta?",
        "reason": "Mesmo com OESD (8 outs ≈ 18% para o river), pagar 14bb em pote de 16bb exige 46.7% de equidade imediata.",
    },
    {
        "id": "m4_08",
        "module_id": "mod4_postflop_math",
        "format_label": "6-Max Cash 100bb",
        "position": "BTN vs CO",
        "street": "Flop",
        "hero_cards": ["Qd", "Jd"],
        "board_cards": ["Ad", "Td", "4c"],
        "villain_range": "AA, TT, AK, AQ, AJ, KQ",
        "effective_stack_bb": 86,
        "pot_bb": 14,
        "bet_to_call_bb": 5,
        "options": ["Call", "Raise", "Fold"],
        "correct_action": "Call",
        "concept_tag": "Flush Draw + Gutshot Royal",
        "prompt": "CO c-beta 5bb em um pote de 14bb no Flop. O que você faz?",
        "reason": "Flush Draw + Gutshot para Royal Straight Flush (12 outs reais) gera altíssima equidade contra top pair.",
    },
    {
        "id": "m4_09",
        "module_id": "mod4_postflop_math",
        "format_label": "6-Max Cash 100bb",
        "position": "SB vs BB",
        "street": "River",
        "hero_cards": ["Jc", "Tc"],
        "board_cards": ["As", "Kd", "9c", "4h", "2d"],
        "villain_range": "Ax, Kx, 99, 44, A9s",
        "effective_stack_bb": 64,
        "pot_bb": 20,
        "bet_to_call_bb": 15,
        "options": ["Call", "Fold"],
        "correct_action": "Fold",
        "concept_tag": "Fold Disciplinado sem Showdown",
        "prompt": "Vilão aposta 15bb (3/4 pote) em pote de 20bb no River. Qual sua ação?",
        "reason": "Você perdeu seu draw e tem apenas Valete alto. Contra o range de valor do vilão sua equidade é praticamente 0%.",
    },
    {
        "id": "m4_10",
        "module_id": "mod4_postflop_math",
        "format_label": "6-Max Cash 100bb",
        "position": "BB vs BTN",
        "street": "Turn",
        "hero_cards": ["8s", "7s"],
        "board_cards": ["Ks", "6h", "5d", "2c"],
        "villain_range": "KK, AK, KQ, KJ, 66",
        "effective_stack_bb": 78,
        "pot_bb": 18,
        "bet_to_call_bb": 18,
        "options": ["Call", "Fold"],
        "correct_action": "Fold",
        "concept_tag": "Pot Odds Desfavoráveis vs Pote Inteiro",
        "prompt": "Vilão aposta o pote (18bb) em um pote de 18bb no Turn. Qual a ação correta?",
        "reason": "Aposta do tamanho do pote exige 33.3% de equidade. Com OESD (8 outs ≈ 18% no Turn), o call direto é -EV.",
    },
    {
        "id": "m4_11",
        "module_id": "mod4_postflop_math",
        "format_label": "6-Max Cash 100bb",
        "position": "CO vs HJ",
        "street": "River",
        "hero_cards": ["As", "Qs"],
        "board_cards": ["Ah", "Qd", "7c", "3s", "2d"],
        "villain_range": "AK, AJ, AT, A7s, KQ, QJ, 77",
        "effective_stack_bb": 52,
        "pot_bb": 28,
        "bet_to_call_bb": 14,
        "options": ["Call", "Raise", "Fold"],
        "correct_action": "Call",
        "concept_tag": "Dois Pares Máximo (Valor)",
        "prompt": "Vilão aposta 14bb em pote de 28bb no River. Qual sua decisão?",
        "reason": "Com Top Two Pair (AQ) em bordo seco, sua equidade contra o range de aposta do vilão esmaga as Pot Odds de 25.0%.",
    },
    {
        "id": "m4_12",
        "module_id": "mod4_postflop_math",
        "format_label": "6-Max Cash 100bb",
        "position": "BTN vs BB",
        "street": "Turn",
        "hero_cards": ["Jh", "9h"],
        "board_cards": ["Th", "8c", "2h", "3d"],
        "villain_range": "TT, 88, AT, KT, QT, A8s",
        "effective_stack_bb": 70,
        "pot_bb": 16,
        "bet_to_call_bb": 8,
        "options": ["Call", "Fold", "Raise"],
        "correct_action": "Call",
        "concept_tag": "Monster Draw (Flush + OESD) no Turn",
        "prompt": "BB lidera 8bb (meio pote) em pote de 16bb no Turn. Qual a ação correta?",
        "reason": "Você tem Flush Draw + Straight Draw de 2 pontas (15 outs limpos ≈ 34% no Turn) vs Pot Odds de apenas 25.0%.",
    },
    # ==================== MÓDULO 5: POT CONTROL, C-BET & BORDOS (12) ====================
    {
        "id": "m5_01",
        "module_id": "mod5_board_texture",
        "format_label": "6-Max Cash 100bb",
        "position": "BTN vs BB",
        "street": "Turn",
        "hero_cards": ["Jd", "Td"],
        "board_cards": ["9c", "9h", "4s", "2d"],
        "villain_range": "AA, KK, QQ, 9x, 44, A9s, K9s, J9s, 88, 77",
        "effective_stack_bb": 90,
        "pot_bb": 12,
        "bet_to_call_bb": 0,
        "options": ["Check", "Bet", "All-in"],
        "correct_action": "Check",
        "concept_tag": "Pot Control (SPR 7.50)",
        "prompt": "Stack efetivo 90bb em pote 12bb. BB dá check no Turn. Qual a melhor ação?",
        "reason": "Com SPR 7.50 em bordo dobrado, apostar grande com mão especulativa te expõe a check-raises de 9x. Dar Check realiza equidade grátis.",
    },
    {
        "id": "m5_02",
        "module_id": "mod5_board_texture",
        "format_label": "6-Max Cash 100bb",
        "position": "CO vs BB",
        "street": "Turn",
        "hero_cards": ["Ah", "Qd"],
        "board_cards": ["7s", "7d", "7c", "2h"],
        "villain_range": "AA, KK, QQ, JJ, TT, 99, 88, A7s, K7s, 22",
        "effective_stack_bb": 86,
        "pot_bb": 14,
        "bet_to_call_bb": 0,
        "options": ["Check", "Bet", "All-in"],
        "correct_action": "Check",
        "concept_tag": "Bordo Trincado — Pot Control",
        "prompt": "Stack efetivo 86bb em pote 14bb. BB dá check no Turn. Qual a ação correta?",
        "reason": "Em bordo trincado (777), sua mão (AQ) raramente extrai valor de mãos piores e toma call de todos os pares de mão/quadras.",
    },
    {
        "id": "m5_03",
        "module_id": "mod5_board_texture",
        "format_label": "6-Max Cash 100bb",
        "position": "BTN vs BB",
        "street": "Flop",
        "hero_cards": ["As", "Kd"],
        "board_cards": ["Kh", "7c", "2d"],
        "villain_range": "KQ, KJ, KT, 77, 22, A7s, 87s, 98s, 65s",
        "effective_stack_bb": 94,
        "pot_bb": 6,
        "bet_to_call_bb": 0,
        "options": ["Bet 33%", "Check", "All-in"],
        "correct_action": "Bet 33%",
        "concept_tag": "C-Bet Pequena em Bordo Seco",
        "prompt": "Pote de 6bb, stack 94bb. BB dá check no Flop. Qual sua ação?",
        "reason": "K72 rainbow é um bordo muito seco onde o abridor (BTN) tem grande vantagem de range. C-bet pequena (33%) extrai valor e nega equidade.",
    },
    {
        "id": "m5_04",
        "module_id": "mod5_board_texture",
        "format_label": "6-Max Cash 100bb",
        "position": "CO vs BB",
        "street": "Flop",
        "hero_cards": ["Qc", "Qs"],
        "board_cards": ["Jh", "Ts", "9d"],
        "villain_range": "KQ, Q8s, 87s, JJ, TT, 99, JTs, T9s, AJ, KJ",
        "effective_stack_bb": 90,
        "pot_bb": 10,
        "bet_to_call_bb": 0,
        "options": ["Check", "Bet 75%", "All-in"],
        "correct_action": "Check",
        "concept_tag": "Bordo Muito Coordenado (Check Range)",
        "prompt": "Stack efetivo 90bb em pote 10bb. BB dá check neste Flop. Qual a melhor ação?",
        "reason": "Em J-T-9 o BB tem muito mais sequências e dois pares (KQ, Q8s, 87s, JT, T9). Com overpair vulnerável e SPR 9, Check controla o pote.",
    },
    {
        "id": "m5_05",
        "module_id": "mod5_board_texture",
        "format_label": "6-Max Cash 100bb",
        "position": "BTN vs BB",
        "street": "River",
        "hero_cards": ["As", "7s"],
        "board_cards": ["Ac", "8d", "8h", "3c", "2s"],
        "villain_range": "AK, AQ, AJ, AT, A9, 8x, 33, 22",
        "effective_stack_bb": 62,
        "pot_bb": 22,
        "bet_to_call_bb": 0,
        "options": ["Check", "Overbet 150%", "All-in"],
        "correct_action": "Check",
        "concept_tag": "Evitar Overbet com Mão Não-Nuts",
        "prompt": "Pote de 22bb no River. BB dá check. Qual sua melhor jogada?",
        "reason": "Em bordo dobrado, dar overbet com Ás-7 só recebe call de mãos melhores (Ax mais fortes e 8x). Check garante showdown com valor.",
    },
    {
        "id": "m5_06",
        "module_id": "mod5_board_texture",
        "format_label": "6-Max Cash 100bb",
        "position": "CO vs BTN",
        "street": "Turn",
        "hero_cards": ["Kh", "Jh"],
        "board_cards": ["Kd", "9c", "4s", "4h"],
        "villain_range": "AA, AK, KQ, 44, A4s, 99, QJs, JTs",
        "effective_stack_bb": 75,
        "pot_bb": 15,
        "bet_to_call_bb": 0,
        "options": ["Check", "Bet 75%", "All-in"],
        "correct_action": "Check",
        "concept_tag": "Pot Control OOP em Bordo Dobrado",
        "prompt": "Fora de posição, pote 15bb, stack 75bb. Qual a melhor ação no Turn?",
        "reason": "KJ tem bom valor de showdown mas não aguenta 3 streets de valor/raise de AK/KQ/4x. Check protege seu range de check e controla o pote.",
    },
    {
        "id": "m5_07",
        "module_id": "mod5_board_texture",
        "format_label": "6-Max Cash 100bb",
        "position": "BTN vs BB",
        "street": "Flop",
        "hero_cards": ["Ad", "Tc"],
        "board_cards": ["As", "8c", "3h"],
        "villain_range": "A9, A7, A6, A5, A4, 88, 33, K8s, Q8s, 76s",
        "effective_stack_bb": 94,
        "pot_bb": 6,
        "bet_to_call_bb": 0,
        "options": ["Bet 33%", "Check", "All-in"],
        "correct_action": "Bet 33%",
        "concept_tag": "Vantagem de Range em A-high Seco",
        "prompt": "Pote 6bb, stack 94bb. BB dá check no Flop. Qual a decisão correta?",
        "reason": "Bordo A83 rainbow favorece enormemente o range de abertura do BTN. C-bet pequena extrai de Ax mais fracos e pares médios.",
    },
    {
        "id": "m5_08",
        "module_id": "mod5_board_texture",
        "format_label": "6-Max Cash 100bb",
        "position": "BB vs BTN",
        "street": "River",
        "hero_cards": ["Th", "Td"],
        "board_cards": ["Qs", "Js", "Ts", "9s", "2c"],
        "villain_range": "As, Ks, Qs, 8s, 7s, JJ, QQ, 99",
        "effective_stack_bb": 50,
        "pot_bb": 26,
        "bet_to_call_bb": 26,
        "options": ["Fold", "Call", "Raise"],
        "correct_action": "Fold",
        "concept_tag": "Bordo 4-Flush & 4-Straight (Trinca Perde Valor)",
        "prompt": "Vilão aposta o pote (26bb) neste River perigoso. Qual sua ação?",
        "reason": "Apesar de ter trinca de Dez, o bordo tem 4 espadas e 4 cartas para sequência. Contra aposta de pote no river, trinca vira bluff-catcher muito fraco.",
    },
    {
        "id": "m5_09",
        "module_id": "mod5_board_texture",
        "format_label": "6-Max Cash 100bb",
        "position": "BTN vs SB",
        "street": "Flop",
        "hero_cards": ["9s", "9d"],
        "board_cards": ["9h", "5c", "2d"],
        "villain_range": "AA, KK, QQ, JJ, TT, A5s, A2s, 55, 22, AK",
        "effective_stack_bb": 84,
        "pot_bb": 16,
        "bet_to_call_bb": 0,
        "options": ["Bet 33%", "Check", "Fold"],
        "correct_action": "Bet 33%",
        "concept_tag": "Extração com Top Set",
        "prompt": "Pote 16bb, stack 84bb. SB dá check. Qual sua melhor jogada?",
        "reason": "Com Top Set em bordo baixo e seco, uma aposta pequena mantém overpairs e overcards no pote para construir o stack-off nas próximas ruas.",
    },
    {
        "id": "m5_10",
        "module_id": "mod5_board_texture",
        "format_label": "6-Max Cash 100bb",
        "position": "CO vs BB",
        "street": "Turn",
        "hero_cards": ["Qc", "Jc"],
        "board_cards": ["Qh", "Th", "8d", "8c"],
        "villain_range": "AQ, KQ, 8x, TT, J9s, A8s, K8s",
        "effective_stack_bb": 72,
        "pot_bb": 18,
        "bet_to_call_bb": 18,
        "options": ["Fold", "Call"],
        "correct_action": "Fold",
        "concept_tag": "Fold Disciplinado em Bordo Dobrado",
        "prompt": "BB aposta o pote inteiro (18bb) no Turn quando o bordo dobra o 8. Qual a ação?",
        "reason": "A aposta de 100% do pote representa muitos 8x trips e mãos mais fortes. Com QJ em bordo conectado/dobrado, Fold evita pagar dominado.",
    },
    {
        "id": "m5_11",
        "module_id": "mod5_board_texture",
        "format_label": "6-Max Cash 100bb",
        "position": "BTN vs BB",
        "street": "Flop",
        "hero_cards": ["7h", "7c"],
        "board_cards": ["Kd", "Qd", "4s"],
        "villain_range": "AK, KQ, KJ, KT, QJ, QT, 44, AdJd, Td9d",
        "effective_stack_bb": 92,
        "pot_bb": 8,
        "bet_to_call_bb": 0,
        "options": ["Check", "Bet 75%", "All-in"],
        "correct_action": "Check",
        "concept_tag": "Valor de Showdown (Underpair)",
        "prompt": "Pote 8bb, stack 92bb. BB dá check neste Flop com duas broadways. O que fazer?",
        "reason": "Seu 77 tem valor de showdown contra draws falhos e pares menores, mas perde muito ao inflar o pote contra Kx/Qx.",
    },
    {
        "id": "m5_12",
        "module_id": "mod5_board_texture",
        "format_label": "6-Max Cash 100bb",
        "position": "SB vs BB",
        "street": "Turn",
        "hero_cards": ["As", "Kd"],
        "board_cards": ["Ah", "Kc", "9d", "3s"],
        "villain_range": "A9, K9, QJ, JT, A8, A7, KQ, 99, 33",
        "effective_stack_bb": 36,
        "pot_bb": 18,
        "bet_to_call_bb": 0,
        "options": ["Bet 66%", "Check", "Fold"],
        "correct_action": "Bet 66%",
        "concept_tag": "Valor em SPR Baixo (SPR 2.0)",
        "prompt": "Stack efetivo 36bb em pote 18bb. BB dá check no Turn. Qual sua ação?",
        "reason": "Com SPR 2.00 e Top Two Pair (AK), você quer construir o pote para colocar o restante das fichas no River contra Ax, Kx e draws.",
    },
]


def _build_postflop_spot(template: Dict[str, object], rng: random.Random) -> Dict[str, object]:
    suit_map = _random_suit_map(rng)
    hero_cards = _permute_suits(template["hero_cards"], suit_map)  # type: ignore[arg-type]
    board_cards = _permute_suits(template["board_cards"], suit_map)  # type: ignore[arg-type]

    # Se o range do vilão for uma mão exata de 4 chars (ex: '7c7h'), também permuta naipes!
    v_range = str(template["villain_range"])
    if len(v_range) == 4 and v_range[1].lower() in SUITS and v_range[3].lower() in SUITS:
        c1, c2 = _permute_suits([v_range[:2], v_range[2:]], suit_map)
        v_range = f"{c1}{c2}"

    pot_bb = float(template["pot_bb"])
    bet_bb = float(template["bet_to_call_bb"])
    stack_bb = float(template["effective_stack_bb"])

    eq_res = calculate_equity(hero_cards, v_range, board_cards=board_cards, iterations=5000, seed=rng.randint(1, 999999))
    spr = calculate_spr(stack_bb, pot_bb)
    pot_odds = calculate_pot_odds(pot_bb, bet_bb) if bet_bb > 0 else 0.0
    mdf = calculate_mdf(pot_bb, bet_bb) if bet_bb > 0 else 100.0
    ev_call = calculate_ev_call(float(eq_res["hero_equity_pct"]), pot_bb, bet_bb) if bet_bb > 0 else None
    outs_res = calculate_outs(hero_cards, board_cards, v_range) if len(board_cards) in (3, 4) else {"outs": [], "total_outs": 0, "summary": ""}
    strength = classify_hand_strength(hero_cards, board_cards)

    # Cabeçalho estritamente neutro — ZERO spoiler
    context_header = f"{template['format_label']} • {template['position']} • {template['street']}"

    return {
        "spot_id": f"post_{template['id']}_{uuid.uuid4().hex[:6]}",
        "dedup_key": str(template["id"]),
        "module_id": str(template["module_id"]),
        "category": "postflop",
        "format": "6max_100bb",
        "format_label": str(template["format_label"]),
        "position": str(template["position"]),
        "hero_position": str(template["position"]).split(" vs ")[0],
        "street": str(template["street"]),
        "context_header": context_header,
        "concept_tag": str(template["concept_tag"]),
        "effective_stack_bb": stack_bb,
        "pot_bb": pot_bb,
        "bet_to_call_bb": bet_bb,
        "hero_cards": hero_cards,
        "hero_hand_class": "",
        "board_cards": board_cards,
        "villain_range": v_range,
        "prompt": str(template["prompt"]),
        "options": list(template["options"]),  # type: ignore[arg-type]
        "correct_action": str(template["correct_action"]),
        "explanation": str(template["reason"]),
        "is_frontier": False,
        "math_metrics": {
            "spr": spr,
            "pot_odds_pct": pot_odds if bet_bb > 0 else None,
            "mdf_pct": mdf if bet_bb > 0 else None,
            "equity_pct": eq_res["hero_equity_pct"],
            "ev_call_bb": ev_call,
            "method": eq_res["method"],
            "samples": eq_res["samples"],
            "villain_combos_count": eq_res["villain_combos_count"],
            "current_strength": strength["label"],
        },
        "outs": outs_res,
        "matrix_meta": None,
    }


def generate_postflop_spot(
    module_id: str,
    exclude_keys: Optional[set[str]] = None,
    rng: Optional[random.Random] = None,
) -> Dict[str, object]:
    rng = rng or random.Random()
    candidates = [s for s in POSTFLOP_SCENARIOS if s["module_id"] == module_id]
    if not candidates:
        candidates = POSTFLOP_SCENARIOS
    fresh = [s for s in candidates if not exclude_keys or s["id"] not in exclude_keys]
    chosen = rng.choice(fresh if fresh else candidates)
    return _build_postflop_spot(chosen, rng)


def generate_spot(
    module_id: str,
    position_filter: Optional[str] = None,
    format_filter: Optional[str] = None,
    exclude_keys: Optional[set[str]] = None,
    rng: Optional[random.Random] = None,
) -> Dict[str, object]:
    """Ponto de entrada unificado para gerar um spot (Trilha ou Treino Infinito)."""
    if module_id in PREFLOP_POOL_CONFIG:
        return generate_preflop_spot(
            module_id=module_id,
            position_filter=position_filter,
            format_filter=format_filter,
            exclude_keys=exclude_keys,
            rng=rng,
        )
    return generate_postflop_spot(
        module_id=module_id,
        exclude_keys=exclude_keys,
        rng=rng,
    )
