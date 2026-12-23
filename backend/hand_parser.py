"""Parser de Hand History GGPoker (.txt) + Cálculo Exato de All-in EV na rua correta + Detector de Leaks."""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from backend.math_engine import (
    calculate_equity,
    classify_hand_strength,
    evaluate_7cards,
    evaluate_score_category,
    hand_class_from_ids,
    parse_cards,
)

# Weak offsuit broadways that shouldn't cold-call/call 3-bet OOP
MARGINAL_OOP_3BET_CALL_HANDS = {"KTo", "QTo", "JTo", "KJo", "QJo", "ATo", "K9o", "Q9o", "J9o"}


def _parse_money(val: str) -> float:
    cleaned = val.replace("$", "").replace("€", "").replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def _board_is_trips_or_paired(board_cards: List[str]) -> Tuple[bool, bool]:
    """Retorna (is_trips, is_paired)."""
    if len(board_cards) < 3:
        return False, False
    counts: Dict[str, int] = {}
    for c in board_cards:
        r = c[0].upper()
        counts[r] = counts.get(r, 0) + 1
    mx = max(counts.values())
    return mx >= 3, mx >= 2


def _board_is_dangerous(board_cards: List[str]) -> bool:
    """Detecta bordo perigoso no river (4-flush, 4-straight ou dobrado/trincado)."""
    if len(board_cards) < 5:
        return False
    is_trips, is_paired = _board_is_trips_or_paired(board_cards)
    if is_trips or is_paired:
        return True
    suits: Dict[str, int] = {}
    for c in board_cards:
        s = c[1].lower()
        suits[s] = suits.get(s, 0) + 1
    if max(suits.values()) >= 4:
        return True
    # Verifica 4 cartas em janela de 5 ranks
    order = "23456789TJQKA"
    ranks = sorted({order.index(c[0].upper()) for c in board_cards})
    for i in range(len(ranks)):
        window = [r for r in ranks if ranks[i] <= r <= ranks[i] + 4]
        if len(window) >= 4:
            return True
    return False


def _detect_leaks(
    hero_name: str,
    hero_cards: List[str],
    hero_pos: str,
    street_actions: Dict[str, List[str]],
    board_by_street: Dict[str, List[str]],
    pot_before_street: Dict[str, float],
    bb_size: float,
    all_in_street: str,
) -> List[str]:
    """Detector automático de leaks sem gastar tokens da IA."""
    tags: List[str] = []

    # 1. Min-3-Bet / Sizing Pequeno (3-bet < 2.5x do open em cash game)
    pf_actions = street_actions.get("preflop", [])
    open_size: Optional[float] = None
    raise_count = 0
    hero_3bet_called = False
    for line in pf_actions:
        m_raise = re.match(r"^(.+?):\s+raises\s+\$?([\d.,]+)\s+to\s+\$?([\d.,]+)", line, re.IGNORECASE)
        m_call = re.match(r"^(.+?):\s+calls\s+\$?([\d.,]+)", line, re.IGNORECASE)
        if m_raise:
            actor = m_raise.group(1).strip()
            to_amt = _parse_money(m_raise.group(3))
            raise_count += 1
            if raise_count == 1:
                open_size = to_amt
            elif raise_count == 2:
                if actor == hero_name and open_size and open_size > 0:
                    ratio = to_amt / open_size
                    if ratio < 2.5:
                        tags.append("Min-3-Bet / Sizing Pequeno")
        elif m_call:
            actor = m_call.group(1).strip()
            if actor == hero_name and raise_count == 2:
                hero_3bet_called = True

    # 2. Call de 3-Bet OOP Marginal
    if hero_3bet_called and len(hero_cards) == 2 and hero_pos in ("SB", "BB", "UTG", "HJ", "CO"):
        ids = parse_cards(hero_cards)
        hc = hand_class_from_ids(ids[0], ids[1])
        if hc in MARGINAL_OOP_3BET_CALL_HANDS:
            tags.append("Call de 3-Bet OOP Marginal")

    # 3. Overbet de Valor no River (> 100% pote com 1 par ou não-nuts em bordo perigoso)
    river_board = board_by_street.get("river", [])
    river_pot = pot_before_street.get("river", 0.0)
    if len(river_board) == 5 and len(hero_cards) == 2 and river_pot > 0:
        hero_bet_river = 0.0
        for line in street_actions.get("river", []):
            m_bet = re.match(rf"^{re.escape(hero_name)}:\s+(?:bets)\s+\$?([\d.,]+)", line, re.IGNORECASE)
            if m_bet:
                hero_bet_river = max(hero_bet_river, _parse_money(m_bet.group(1)))
        if hero_bet_river > river_pot:
            score = evaluate_7cards(parse_cards(hero_cards + river_board))
            cat = evaluate_score_category(score)
            if cat <= 1 or (cat <= 3 and _board_is_dangerous(river_board)):
                tags.append("Overbet de Valor no River")

    # 4. Stack-Off em Bordo Trincado/Dobrado (all-in sem Full House ou melhor)
    if all_in_street in ("flop", "turn", "river"):
        b_cards = board_by_street.get(all_in_street, [])
        if len(b_cards) >= 3 and len(hero_cards) == 2:
            is_trips, is_paired = _board_is_trips_or_paired(b_cards)
            if is_trips or is_paired:
                score = evaluate_7cards(parse_cards(hero_cards + b_cards))
                cat = evaluate_score_category(score)
                if cat < 6:  # Abaixo de Full House
                    tags.append("Stack-Off em Bordo Trincado/Dobrado")

    return list(dict.fromkeys(tags))


def parse_ggpoker_hand(raw_text: str) -> Optional[Dict[str, object]]:
    """Faz o parse de uma única mão GGPoker .txt."""
    text = raw_text.strip()
    if not text:
        return None

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    header = lines[0]

    # Hand ID
    m_id = re.search(r"Hand\s+#([A-Za-z0-9\-]+)", header)
    hand_id = m_id.group(1) if m_id else "UNKNOWN"

    # Stakes / BB
    m_stakes = re.search(r"\(\$?([\d.,]+)/\$?([\d.,]+)\)", header)
    sb_size = _parse_money(m_stakes.group(1)) if m_stakes else 0.5
    bb_size = _parse_money(m_stakes.group(2)) if m_stakes else 1.0
    if bb_size <= 0:
        bb_size = 1.0
    stakes_label = f"${sb_size:g}/${bb_size:g}"

    hero_name = "Hero"
    hero_cards: List[str] = []
    villain_cards: Dict[str, List[str]] = {}
    players: Dict[str, Dict[str, object]] = {}
    button_seat = 1
    seat_order: List[Tuple[int, str]] = []

    current_street = "preflop"
    street_actions: Dict[str, List[str]] = {
        "preflop": [],
        "flop": [],
        "turn": [],
        "river": [],
        "showdown": [],
    }
    board_by_street: Dict[str, List[str]] = {
        "preflop": [],
        "flop": [],
        "turn": [],
        "river": [],
    }
    pot_before_street: Dict[str, float] = {"preflop": sb_size + bb_size}
    running_pot = sb_size + bb_size
    street_contributed: Dict[str, float] = {}
    total_pot = 0.0
    hero_invested = 0.0
    hero_collected = 0.0
    all_in_street = ""
    all_in_pot_at_street = 0.0

    for line in lines[1:]:
        m_btn = re.search(r"Seat\s+#(\d+)\s+is\s+the\s+button", line)
        if m_btn:
            button_seat = int(m_btn.group(1))
            continue

        m_seat = re.match(r"Seat\s+(\d+):\s+(.+?)\s+\(\$?([\d.,]+)\s+in\s+chips\)", line)
        if m_seat:
            seat_no = int(m_seat.group(1))
            pname = m_seat.group(2).strip()
            stack = _parse_money(m_seat.group(3))
            players[pname] = {"seat": seat_no, "stack": stack, "name": pname}
            seat_order.append((seat_no, pname))
            continue

        if line.startswith("*** HOLE CARDS ***"):
            current_street = "preflop"
            continue
        if line.startswith("*** FLOP ***"):
            pot_before_street["flop"] = running_pot
            current_street = "flop"
            m_b = re.search(r"\[([^\]]+)\]", line)
            if m_b:
                board_by_street["flop"] = m_b.group(1).split()
            street_contributed = {}
            continue
        if line.startswith("*** TURN ***"):
            pot_before_street["turn"] = running_pot
            current_street = "turn"
            cards_in_brackets = re.findall(r"\[([^\]]+)\]", line)
            if cards_in_brackets:
                all_c: List[str] = []
                for grp in cards_in_brackets:
                    all_c.extend(grp.split())
                board_by_street["turn"] = all_c[:4]
            street_contributed = {}
            continue
        if line.startswith("*** RIVER ***"):
            pot_before_street["river"] = running_pot
            current_street = "river"
            cards_in_brackets = re.findall(r"\[([^\]]+)\]", line)
            if cards_in_brackets:
                all_c = []
                for grp in cards_in_brackets:
                    all_c.extend(grp.split())
                board_by_street["river"] = all_c[:5]
            street_contributed = {}
            continue
        if line.startswith("*** SHOWDOWN ***") or line.startswith("*** SHOW DOWN ***"):
            current_street = "showdown"
            continue
        if line.startswith("*** SUMMARY ***"):
            current_street = "summary"
            continue

        m_dealt = re.match(r"Dealt\s+to\s+(.+?)\s+\[([^\]]+)\]", line)
        if m_dealt:
            hero_name = m_dealt.group(1).strip()
            hero_cards = m_dealt.group(2).split()
            continue

        m_show = re.match(r"(.+?):\s+shows\s+\[([^\]]+)\]", line, re.IGNORECASE)
        if m_show:
            actor = m_show.group(1).strip()
            cards = m_show.group(2).split()
            if actor != hero_name:
                villain_cards[actor] = cards
            street_actions["showdown"].append(line)
            continue

        if current_street == "summary":
            m_pot = re.search(r"Total\s+pot\s+\$?([\d.,]+)", line, re.IGNORECASE)
            if m_pot:
                total_pot = _parse_money(m_pot.group(1))
            continue

        # Action line parsing
        if current_street in ("preflop", "flop", "turn", "river"):
            street_actions[current_street].append(line)

        m_post = re.match(r"^(.+?):\s+posts\s+(?:small|big)\s+blind\s+\$?([\d.,]+)", line, re.IGNORECASE)
        if m_post:
            actor, amt = m_post.group(1).strip(), _parse_money(m_post.group(2))
            street_contributed[actor] = amt
            if actor == hero_name:
                hero_invested += amt
            continue

        m_col = re.match(r"^(.+?)\s+collected\s+\$?([\d.,]+)", line, re.IGNORECASE)
        if m_col:
            actor, amt = m_col.group(1).strip(), _parse_money(m_col.group(2))
            if actor == hero_name:
                hero_collected += amt
            continue

        m_ret = re.match(r"^Uncalled\s+bet\s+\(\$?([\d.,]+)\)\s+returned\s+to\s+(.+)", line, re.IGNORECASE)
        if m_ret:
            amt, actor = _parse_money(m_ret.group(1)), m_ret.group(2).strip()
            running_pot = max(0.0, running_pot - amt)
            if actor == hero_name:
                hero_invested = max(0.0, hero_invested - amt)
            continue

        m_act = re.match(r"^(.+?):\s+(bets|calls|raises)\s+\$?([\d.,]+)(?:\s+to\s+\$?([\d.,]+))?", line, re.IGNORECASE)
        if m_act:
            actor = m_act.group(1).strip()
            verb = m_act.group(2).lower()
            amt1 = _parse_money(m_act.group(3))
            amt2 = _parse_money(m_act.group(4)) if m_act.group(4) else amt1
            prev = street_contributed.get(actor, 0.0)
            if verb == "raises":
                added = max(0.0, amt2 - prev)
                street_contributed[actor] = amt2
            else:
                added = amt1
                street_contributed[actor] = prev + amt1
            running_pot += added
            if actor == hero_name:
                hero_invested += added
            if "all-in" in line.lower() and not all_in_street:
                all_in_street = current_street
                all_in_pot_at_street = running_pot

    final_board = board_by_street.get("river") or board_by_street.get("turn") or board_by_street.get("flop") or []
    if total_pot <= 0:
        total_pot = running_pot

    # Determinar posição simples do Herói
    hero_pos = "BTN"
    if seat_order:
        seats_sorted = [name for _, name in sorted(seat_order, key=lambda x: x[0])]
        btn_idx = next((i for i, (s, _) in enumerate(sorted(seat_order, key=lambda x: x[0])) if s == button_seat), 0)
        if hero_name in seats_sorted:
            h_idx = seats_sorted.index(hero_name)
            rel = (h_idx - btn_idx) % len(seats_sorted)
            pos_map = {0: "BTN", 1: "SB", 2: "BB", 3: "UTG", 4: "HJ", 5: "CO"}
            hero_pos = pos_map.get(rel, "CO")

    # Equidade EXATA na rua onde o all-in ocorreu
    all_in_equity_pct: Optional[float] = None
    ev_diff_bb: Optional[float] = None
    villain_shown: List[str] = []
    if villain_cards:
        villain_shown = next(iter(villain_cards.values()))

    net_bb = round((hero_collected - hero_invested) / bb_size, 2)

    if all_in_street and len(hero_cards) == 2 and len(villain_shown) == 2:
        ai_board = board_by_street.get(all_in_street, [])
        eq_res = calculate_equity(hero_cards, villain_shown, board_cards=ai_board, iterations=5000, seed=42)
        all_in_equity_pct = float(eq_res["hero_equity_pct"])
        expected_win = (all_in_equity_pct / 100.0) * total_pot
        expected_net_bb = (expected_win - hero_invested) / bb_size
        ev_diff_bb = round(net_bb - expected_net_bb, 2)

    leak_tags = _detect_leaks(
        hero_name=hero_name,
        hero_cards=hero_cards,
        hero_pos=hero_pos,
        street_actions=street_actions,
        board_by_street=board_by_street,
        pot_before_street=pot_before_street,
        bb_size=bb_size,
        all_in_street=all_in_street,
    )

    strength_label = ""
    if len(hero_cards) == 2:
        strength_label = str(classify_hand_strength(hero_cards, final_board)["label"])

    return {
        "hand_id": hand_id,
        "stakes": stakes_label,
        "bb_size": bb_size,
        "hero_name": hero_name,
        "hero_position": hero_pos,
        "hero_cards": hero_cards,
        "villain_cards": villain_shown,
        "board_cards": final_board,
        "board_by_street": board_by_street,
        "street_actions": street_actions,
        "total_pot_bb": round(total_pot / bb_size, 2),
        "net_bb": net_bb,
        "all_in_street": all_in_street,
        "all_in_equity_pct": all_in_equity_pct,
        "ev_diff_bb": ev_diff_bb,
        "leak_tags": leak_tags,
        "final_strength": strength_label,
        "all_in_pot_bb": round((all_in_pot_at_street or total_pot) / bb_size, 2),
    }


def parse_ggpoker_file(content: str) -> List[Dict[str, object]]:
    """Separa múltiplas mãos em um arquivo .txt do GGPoker e retorna todas parseadas."""
    blocks = re.split(r"(?=Poker\s+Hand\s+#)", content.strip())
    hands: List[Dict[str, object]] = []
    for block in blocks:
        if "Poker Hand #" in block:
            parsed = parse_ggpoker_hand(block)
            if parsed:
                hands.append(parsed)
    return hands
