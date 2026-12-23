"""Motor Matemático Corrigido do AprendaPoker v2.0.

Suporta:
- Avaliação exata de mãos de 5, 6 e 7 cartas (Texas Hold'em)
- Expansão de ranges explícitos (169 classes, +, -, x, combos exatos) com card removal
- Equidade por rua:
  - River (5 cartas no bordo): enumeração 100% exata
  - Turn (4 cartas no bordo): enumeração exata sobre as 44 cartas restantes (ou MC estratificado >= 5.000)
  - Flop / Pré-flop: Monte Carlo otimizado (5.000–10.000 iterações) com card removal
- Detecção visual de outs
- Classificação de força da mão em português
- SPR, Pot Odds, MDF e EV do Call
"""

from __future__ import annotations

import itertools
import random
import re
import time
from typing import Dict, List, Optional, Sequence, Tuple, Union

# Ranks: 2..A -> 0..12
RANKS = "23456789TJQKA"
RANK_TO_INT = {r: i for i, r in enumerate(RANKS)}
INT_TO_RANK = {i: r for i, r in enumerate(RANKS)}

# Suits: c, d, h, s -> 0..3
SUITS = "cdhs"
SUIT_TO_INT = {s: i for i, s in enumerate(SUITS)}
INT_TO_SUIT = {i: s for i, s in enumerate(SUITS)}

SUIT_NAMES_PT = {
    "s": "espadas",
    "h": "copas",
    "d": "ouros",
    "c": "paus",
}

ALL_CARD_IDS = list(range(52))

CATEGORY_NAMES_PT = {
    8: "Straight Flush",
    7: "Quadra",
    6: "Full House",
    5: "Flush",
    4: "Sequência",
    3: "Trinca",
    2: "Dois Pares",
    1: "Um Par",
    0: "Carta Alta",
}

# Precomputed 5-card combinations indices for 7-card and 6-card hands
_COMBS_7_5 = tuple(itertools.combinations(range(7), 5))
_COMBS_6_5 = tuple(itertools.combinations(range(6), 5))


def card_to_id(card: Union[str, int]) -> int:
    """Converte string ('As', 'Th', '2c') para inteiro 0..51."""
    if isinstance(card, int):
        if 0 <= card < 52:
            return card
        raise ValueError(f"Card ID inválido: {card}")
    s = card.strip()
    if len(s) != 2:
        raise ValueError(f"Carta inválida: {card!r}")
    r_ch = s[0].upper()
    s_ch = s[1].lower()
    if r_ch not in RANK_TO_INT or s_ch not in SUIT_TO_INT:
        raise ValueError(f"Carta inválida: {card!r}")
    return RANK_TO_INT[r_ch] * 4 + SUIT_TO_INT[s_ch]


def id_to_card(cid: int) -> str:
    """Converte inteiro 0..51 para string ('As', 'Th', '2c')."""
    return f"{INT_TO_RANK[cid >> 2]}{INT_TO_SUIT[cid & 3]}"


def parse_cards(cards: Union[str, Sequence[Union[str, int]]]) -> List[int]:
    """Aceita lista ['As', 'Kh'] ou string 'As Kh' / 'AsKh'."""
    if not cards:
        return []
    if isinstance(cards, str):
        cleaned = cards.replace(",", " ").strip()
        if not cleaned:
            return []
        if " " in cleaned:
            tokens = [t for t in cleaned.split() if t]
        else:
            if len(cleaned) % 2 != 0:
                raise ValueError(f"String de cartas inválida: {cards!r}")
            tokens = [cleaned[i : i + 2] for i in range(0, len(cleaned), 2)]
        return [card_to_id(t) for t in tokens]
    return [card_to_id(c) for c in cards]


def hand_class_from_ids(c1: int, c2: int) -> str:
    """Retorna a classe canônica ('AA', 'AKs', 'QJo')."""
    r1, s1 = c1 >> 2, c1 & 3
    r2, s2 = c2 >> 2, c2 & 3
    if r1 == r2:
        return f"{INT_TO_RANK[r1]}{INT_TO_RANK[r2]}"
    hi, lo = (r1, r2) if r1 > r2 else (r2, r1)
    suffix = "s" if s1 == s2 else "o"
    return f"{INT_TO_RANK[hi]}{INT_TO_RANK[lo]}{suffix}"


def _straight_high(rank_mask: int) -> int:
    """Retorna o rank mais alto (3..12) de uma sequência no bitmask, ou -1."""
    # Straight normal (5..A)
    for high in range(12, 3, -1):
        mask = 0x1F << (high - 4)
        if (rank_mask & mask) == mask:
            return high
    # Wheel A-2-3-4-5
    if (rank_mask & 0x100F) == 0x100F:
        return 3  # 5-high straight
    return -1


def evaluate_5cards(c0: int, c1: int, c2: int, c3: int, c4: int) -> int:
    """Avalia exatamente 5 cartas e retorna inteiro comparável (maior = melhor).

    Layout: (category << 20) | (k0 << 16) | (k1 << 12) | (k2 << 8) | (k3 << 4) | k4
    """
    r0, r1, r2, r3, r4 = c0 >> 2, c1 >> 2, c2 >> 2, c3 >> 2, c4 >> 2
    s0 = c0 & 3
    is_flush = (s0 == (c1 & 3)) and (s0 == (c2 & 3)) and (s0 == (c3 & 3)) and (s0 == (c4 & 3))

    rank_mask = (1 << r0) | (1 << r1) | (1 << r2) | (1 << r3) | (1 << r4)
    distinct = rank_mask.bit_count()

    if distinct == 5:
        sh = _straight_high(rank_mask)
        if is_flush:
            if sh >= 0:
                return (8 << 20) | (sh << 16)
            # Flush: top 5 ranks
            ranks_sorted = sorted((r0, r1, r2, r3, r4), reverse=True)
            return (
                (5 << 20)
                | (ranks_sorted[0] << 16)
                | (ranks_sorted[1] << 12)
                | (ranks_sorted[2] << 8)
                | (ranks_sorted[3] << 4)
                | ranks_sorted[4]
            )
        if sh >= 0:
            return (4 << 20) | (sh << 16)
        ranks_sorted = sorted((r0, r1, r2, r3, r4), reverse=True)
        return (
            (ranks_sorted[0] << 16)
            | (ranks_sorted[1] << 12)
            | (ranks_sorted[2] << 8)
            | (ranks_sorted[3] << 4)
            | ranks_sorted[4]
        )

    # Count ranks (max 5 cards, distinct in {2, 3, 4})
    counts: Dict[int, int] = {}
    for r in (r0, r1, r2, r3, r4):
        counts[r] = counts.get(r, 0) + 1

    # Sort by (count desc, rank desc)
    ordered = sorted(counts.items(), key=lambda x: (x[1], x[0]), reverse=True)
    c_top = ordered[0][1]

    if distinct == 2:
        if c_top == 4:
            # Quads: (7, quad_rank, kicker)
            return (7 << 20) | (ordered[0][0] << 16) | (ordered[1][0] << 12)
        # Full house: (6, trips_rank, pair_rank)
        return (6 << 20) | (ordered[0][0] << 16) | (ordered[1][0] << 12)

    if distinct == 3:
        if c_top == 3:
            # Trips: (3, trips_rank, kicker1, kicker2)
            return (
                (3 << 20)
                | (ordered[0][0] << 16)
                | (ordered[1][0] << 12)
                | (ordered[2][0] << 8)
            )
        # Two pair: (2, pair1, pair2, kicker)
        return (
            (2 << 20)
            | (ordered[0][0] << 16)
            | (ordered[1][0] << 12)
            | (ordered[2][0] << 8)
        )

    # distinct == 4 -> One pair: (1, pair_rank, k1, k2, k3)
    return (
        (1 << 20)
        | (ordered[0][0] << 16)
        | (ordered[1][0] << 12)
        | (ordered[2][0] << 8)
        | (ordered[3][0] << 4)
    )


def evaluate_7cards(cards: Sequence[int]) -> int:
    """Avalia a melhor mão de 5 cartas dentre 5, 6 ou 7 cartas."""
    n = len(cards)
    if n == 5:
        return evaluate_5cards(cards[0], cards[1], cards[2], cards[3], cards[4])
    if n == 7:
        # Fast direct 7-card evaluator (much faster than C(7,5)=21 Python calls)
        s_counts = [0, 0, 0, 0]
        r_counts = [0] * 13
        suit_masks = [0, 0, 0, 0]
        rank_mask = 0
        for cid in cards:
            r = cid >> 2
            s = cid & 3
            r_counts[r] += 1
            s_counts[s] += 1
            bit = 1 << r
            rank_mask |= bit
            suit_masks[s] |= bit

        # Check flush / straight flush
        flush_suit = -1
        if s_counts[0] >= 5:
            flush_suit = 0
        elif s_counts[1] >= 5:
            flush_suit = 1
        elif s_counts[2] >= 5:
            flush_suit = 2
        elif s_counts[3] >= 5:
            flush_suit = 3

        if flush_suit >= 0:
            fm = suit_masks[flush_suit]
            sf_high = _straight_high(fm)
            if sf_high >= 0:
                return (8 << 20) | (sf_high << 16)

        # Group ranks by count descending
        quad = -1
        trips1 = -1
        trips2 = -1
        pair1 = -1
        pair2 = -1
        singles: List[int] = []
        for r in range(12, -1, -1):
            c = r_counts[r]
            if c == 4:
                quad = r
            elif c == 3:
                if trips1 < 0:
                    trips1 = r
                else:
                    trips2 = r
            elif c == 2:
                if pair1 < 0:
                    pair1 = r
                elif pair2 < 0:
                    pair2 = r
            elif c == 1:
                singles.append(r)

        if quad >= 0:
            kicker = -1
            for r in range(12, -1, -1):
                if r != quad and r_counts[r] > 0:
                    kicker = r
                    break
            return (7 << 20) | (quad << 16) | (kicker << 12)

        if trips1 >= 0 and (trips2 >= 0 or pair1 >= 0):
            pair_part = trips2 if trips2 > pair1 else pair1
            return (6 << 20) | (trips1 << 16) | (pair_part << 12)

        if flush_suit >= 0:
            fm = suit_masks[flush_suit]
            val = 5 << 20
            shift = 16
            for r in range(12, -1, -1):
                if fm & (1 << r):
                    val |= r << shift
                    shift -= 4
                    if shift < 0:
                        break
            return val

        sh = _straight_high(rank_mask)
        if sh >= 0:
            return (4 << 20) | (sh << 16)

        if trips1 >= 0:
            k1 = singles[0]
            k2 = singles[1]
            return (3 << 20) | (trips1 << 16) | (k1 << 12) | (k2 << 8)

        if pair1 >= 0 and pair2 >= 0:
            # Best kicker from remaining ranks (could be a 3rd pair or single)
            kicker = -1
            for r in range(12, -1, -1):
                if r != pair1 and r != pair2 and r_counts[r] > 0:
                    kicker = r
                    break
            return (2 << 20) | (pair1 << 16) | (pair2 << 12) | (kicker << 8)

        if pair1 >= 0:
            return (
                (1 << 20)
                | (pair1 << 16)
                | (singles[0] << 12)
                | (singles[1] << 8)
                | (singles[2] << 4)
            )

        return (
            (singles[0] << 16)
            | (singles[1] << 12)
            | (singles[2] << 8)
            | (singles[3] << 4)
            | singles[4]
        )

    if n == 6:
        best = -1
        for idx in _COMBS_6_5:
            score = evaluate_5cards(cards[idx[0]], cards[idx[1]], cards[idx[2]], cards[idx[3]], cards[idx[4]])
            if score > best:
                best = score
        return best

    raise ValueError(f"Número de cartas não suportado para avaliação: {n}")


def evaluate_score_category(score: int) -> int:
    return score >> 20


# ---------------------------------------------------------------------------
# Range Expansion & Card Removal
# ---------------------------------------------------------------------------

def all_169_hand_classes() -> List[str]:
    """Retorna as 169 classes na ordem padrão da matriz 13×13 (AA no canto sup. esq.)."""
    classes: List[str] = []
    for i in range(12, -1, -1):
        for j in range(12, -1, -1):
            if i == j:
                classes.append(f"{RANKS[i]}{RANKS[j]}")
            elif i > j:
                classes.append(f"{RANKS[i]}{RANKS[j]}s")
            else:
                classes.append(f"{RANKS[j]}{RANKS[i]}o")
    return classes


def expand_hand_class(hand_class: str) -> List[Tuple[int, int]]:
    """Expande uma classe ('AA', 'AKs', 'QJo') em todos os combos físicos possíveis."""
    hc = hand_class.strip()
    if len(hc) == 2 and hc[0].upper() == hc[1].upper():
        r = RANK_TO_INT[hc[0].upper()]
        ids = [r * 4 + s for s in range(4)]
        return [(ids[a], ids[b]) for a in range(4) for b in range(a + 1, 4)]

    if len(hc) == 3:
        r1 = RANK_TO_INT[hc[0].upper()]
        r2 = RANK_TO_INT[hc[1].upper()]
        hi, lo = (r1, r2) if r1 > r2 else (r2, r1)
        kind = hc[2].lower()
        if kind == "s":
            return [(hi * 4 + s, lo * 4 + s) for s in range(4)]
        if kind == "o":
            return [(hi * 4 + s1, lo * 4 + s2) for s1 in range(4) for s2 in range(4) if s1 != s2]

    if len(hc) == 2:
        # Sem sufixo (ex: 'AK' -> suited + offsuit)
        r1 = RANK_TO_INT[hc[0].upper()]
        r2 = RANK_TO_INT[hc[1].upper()]
        if r1 == r2:
            return expand_hand_class(f"{RANKS[r1]}{RANKS[r2]}")
        hi, lo = (r1, r2) if r1 > r2 else (r2, r1)
        return expand_hand_class(f"{RANKS[hi]}{RANKS[lo]}s") + expand_hand_class(f"{RANKS[hi]}{RANKS[lo]}o")

    raise ValueError(f"Classe de mão inválida: {hand_class!r}")


def _expand_token(token: str) -> List[Tuple[int, int]]:
    tok = token.strip()
    if not tok:
        return []

    # Combo exato de 4 chars, ex: '7c7h' ou 'AsKd'
    if re.fullmatch(r"[2-9TJQKA][cdhs][2-9TJQKA][cdhs]", tok, re.IGNORECASE):
        c1 = card_to_id(tok[:2])
        c2 = card_to_id(tok[2:])
        if c1 == c2:
            return []
        return [(min(c1, c2), max(c1, c2))]

    # Wildcard 'Kx', 'Jx', 'Ax', 'Qx', 'Tx', etc. (todos suited + offsuit com aquele rank)
    m_x = re.fullmatch(r"([2-9TJQKA])x", tok, re.IGNORECASE)
    if m_x:
        r = RANK_TO_INT[m_x.group(1).upper()]
        combos: List[Tuple[int, int]] = []
        for other in range(13):
            if other == r:
                continue
            hi, lo = (r, other) if r > other else (other, r)
            combos.extend(expand_hand_class(f"{RANKS[hi]}{RANKS[lo]}s"))
            combos.extend(expand_hand_class(f"{RANKS[hi]}{RANKS[lo]}o"))
        return combos

    # Dash range: 'AA-22', 'AKs-ATs', 'KQo-KTo', '77-55'
    if "-" in tok:
        left, right = [p.strip() for p in tok.split("-", 1)]
        if len(left) == 2 and len(right) == 2 and left[0].upper() == left[1].upper() and right[0].upper() == right[1].upper():
            r_hi = RANK_TO_INT[left[0].upper()]
            r_lo = RANK_TO_INT[right[0].upper()]
            if r_lo > r_hi:
                r_hi, r_lo = r_lo, r_hi
            combos = []
            for r in range(r_lo, r_hi + 1):
                combos.extend(expand_hand_class(f"{RANKS[r]}{RANKS[r]}"))
            return combos
        if len(left) == 3 and len(right) == 3 and left[0].upper() == right[0].upper() and left[2].lower() == right[2].lower():
            hi = RANK_TO_INT[left[0].upper()]
            lo1 = RANK_TO_INT[left[1].upper()]
            lo2 = RANK_TO_INT[right[1].upper()]
            kind = left[2].lower()
            lo_min, lo_max = min(lo1, lo2), max(lo1, lo2)
            combos = []
            for lo in range(lo_min, lo_max + 1):
                if lo == hi:
                    continue
                combos.extend(expand_hand_class(f"{RANKS[hi]}{RANKS[lo]}{kind}"))
            return combos
        raise ValueError(f"Intervalo de range não suportado: {token!r}")

    # Plus range: '22+', 'ATs+', 'QJo+', 'K9+'
    if tok.endswith("+"):
        base = tok[:-1]
        if len(base) == 2 and base[0].upper() == base[1].upper():
            r_start = RANK_TO_INT[base[0].upper()]
            combos = []
            for r in range(r_start, 13):
                combos.extend(expand_hand_class(f"{RANKS[r]}{RANKS[r]}"))
            return combos
        if len(base) == 3:
            hi = RANK_TO_INT[base[0].upper()]
            lo_start = RANK_TO_INT[base[1].upper()]
            kind = base[2].lower()
            combos = []
            for lo in range(lo_start, hi):
                combos.extend(expand_hand_class(f"{RANKS[hi]}{RANKS[lo]}{kind}"))
            return combos
        if len(base) == 2:
            hi = RANK_TO_INT[base[0].upper()]
            lo_start = RANK_TO_INT[base[1].upper()]
            if lo_start > hi:
                hi, lo_start = lo_start, hi
            combos = []
            for lo in range(lo_start, hi):
                combos.extend(expand_hand_class(f"{RANKS[hi]}{RANKS[lo]}s"))
                combos.extend(expand_hand_class(f"{RANKS[hi]}{RANKS[lo]}o"))
            return combos
        raise ValueError(f"Sintaxe '+' inválida: {token!r}")

    return expand_hand_class(tok)


def parse_range_to_combos(
    range_spec: Union[str, Sequence[Union[str, Tuple[int, int]]]],
    dead_cards: Optional[Sequence[Union[str, int]]] = None,
) -> List[Tuple[int, int]]:
    """Converte string de range, lista de classes/combos ou mão exata em combos únicos sem cartas mortas."""
    dead_set = set(parse_cards(dead_cards)) if dead_cards else set()
    seen: set[Tuple[int, int]] = set()
    result: List[Tuple[int, int]] = []

    def _add(c1: int, c2: int) -> None:
        if c1 == c2 or c1 in dead_set or c2 in dead_set:
            return
        pair = (c1, c2) if c1 < c2 else (c2, c1)
        if pair not in seen:
            seen.add(pair)
            result.append(pair)

    if isinstance(range_spec, str):
        tokens = [t.strip() for t in re.split(r"[,\s]+", range_spec.strip()) if t.strip()]
        for tok in tokens:
            for c1, c2 in _expand_token(tok):
                _add(c1, c2)
        return result

    # Lista de cartas exatas (ex: ['7c', '7h'])
    if (
        len(range_spec) == 2
        and all(isinstance(x, str) and len(x.strip()) == 2 and x.strip()[1].lower() in SUITS for x in range_spec)
    ):
        c1, c2 = card_to_id(range_spec[0]), card_to_id(range_spec[1])  # type: ignore[arg-type]
        _add(c1, c2)
        return result

    for item in range_spec:
        if isinstance(item, tuple) and len(item) == 2:
            _add(int(item[0]), int(item[1]))
        elif isinstance(item, str):
            for c1, c2 in _expand_token(item):
                _add(c1, c2)

    return result


def count_combos_for_class(hand_class: str) -> int:
    """Retorna 6 para pares, 4 para suited, 12 para offsuit."""
    hc = hand_class.strip()
    if len(hc) == 2:
        return 6
    if hc.endswith("s"):
        return 4
    if hc.endswith("o"):
        return 12
    return len(expand_hand_class(hc))


# ---------------------------------------------------------------------------
# Hand Strength & Outs Detection
# ---------------------------------------------------------------------------

def classify_hand_strength(
    hero_cards: Sequence[Union[str, int]],
    board_cards: Sequence[Union[str, int]],
) -> Dict[str, Union[str, int, bool, List[str]]]:
    """Classifica a força atual da mão do Herói e seus draws em português."""
    h_ids = parse_cards(hero_cards)
    b_ids = parse_cards(board_cards)
    if len(h_ids) != 2:
        raise ValueError("Herói precisa ter exatamente 2 cartas.")

    if len(b_ids) < 3:
        hc = hand_class_from_ids(h_ids[0], h_ids[1])
        r1, r2 = sorted((h_ids[0] >> 2, h_ids[1] >> 2), reverse=True)
        if r1 == r2:
            label = f"Par de Mão ({RANKS[r1]}{RANKS[r2]})"
        elif r1 >= 11:
            label = f"Mão Alta ({hc})"
        else:
            label = f"Pré-Flop ({hc})"
        return {"label": label, "category": -1, "draws": [], "made_hand": label}

    all_cards = h_ids + b_ids
    score = evaluate_7cards(all_cards)
    cat = evaluate_score_category(score)
    base_name = CATEGORY_NAMES_PT.get(cat, "Carta Alta")

    board_ranks = [c >> 2 for c in b_ids]
    hero_ranks = [c >> 2 for c in h_ids]
    max_board_rank = max(board_ranks)

    # Melhorar rótulo para pares/overpair/top pair
    made_hand = base_name
    if cat == 1:
        pair_rank = (score >> 16) & 0xF
        if hero_ranks[0] == hero_ranks[1] == pair_rank:
            if pair_rank > max_board_rank:
                made_hand = f"Overpair ({RANKS[pair_rank]}{RANKS[pair_rank]})"
            else:
                made_hand = f"Par de Mão ({RANKS[pair_rank]}{RANKS[pair_rank]})"
        elif pair_rank == max_board_rank:
            made_hand = f"Top Pair ({RANKS[pair_rank]})"
        elif pair_rank in hero_ranks:
            made_hand = f"Par ({RANKS[pair_rank]})"
        else:
            made_hand = f"Par no Bordo ({RANKS[pair_rank]})"

    draws: List[str] = []
    if len(b_ids) in (3, 4):
        # Flush draw check
        suit_counts = [0, 0, 0, 0]
        hero_suits = [c & 3 for c in h_ids]
        for c in all_cards:
            suit_counts[c & 3] += 1
        for s in range(4):
            if suit_counts[s] == 4 and s in hero_suits and cat < 5:
                draws.append("Flush Draw")
            elif suit_counts[s] == 3 and len(b_ids) == 3 and hero_suits[0] == s and hero_suits[1] == s and cat < 5:
                draws.append("Backdoor Flush Draw")

        # Straight draw check (OESD / Gutshot)
        if cat < 4:
            rank_mask = 0
            for c in all_cards:
                rank_mask |= 1 << (c >> 2)
            straight_outs = 0
            for r in range(13):
                if _straight_high(rank_mask | (1 << r)) >= 0 and not (rank_mask & (1 << r)):
                    straight_outs += 1
            if straight_outs >= 2:
                draws.append("Straight Draw (2 pontas / OESD)")
            elif straight_outs == 1:
                draws.append("Gutshot (Brotada)")

        # Overcards check
        if cat == 0 and all(hr > max_board_rank for hr in hero_ranks):
            draws.append("2 Overcards")
        elif cat == 0 and any(hr > max_board_rank for hr in hero_ranks):
            draws.append("1 Overcard")

    label = f"{made_hand} + {' + '.join(draws)}" if draws else made_hand
    return {
        "label": label,
        "made_hand": made_hand,
        "category": cat,
        "draws": draws,
    }


def _describe_out_improvement(
    h_ids: List[int],
    b_ids: List[int],
    next_card: int,
    old_cat: int,
) -> str:
    new_score = evaluate_7cards(h_ids + b_ids + [next_card])
    new_cat = evaluate_score_category(new_score)
    if new_cat == 5 and old_cat < 5:
        return "Flush"
    if new_cat == 4 and old_cat < 4:
        return "Sequência"
    if new_cat == 8:
        return "Straight Flush"
    if new_cat == 7:
        return "Quadra"
    if new_cat == 6 and old_cat < 6:
        return "Full House"
    if new_cat == 3 and old_cat < 3:
        return "Trinca"
    if new_cat == 2 and old_cat < 2:
        return "Dois Pares"
    if new_cat == 1 and old_cat < 1:
        r = next_card >> 2
        return f"Par ({RANKS[r]})"
    return CATEGORY_NAMES_PT.get(new_cat, "Melhora")


def calculate_outs(
    hero_cards: Sequence[Union[str, int]],
    board_cards: Sequence[Union[str, int]],
    villain_hand_or_range: Optional[Union[str, Sequence[Union[str, Tuple[int, int]]]]] = None,
) -> Dict[str, object]:
    """Calcula as cartas exatas (outs) que melhoram a mão do Herói contra mão/range do vilão."""
    h_ids = parse_cards(hero_cards)
    b_ids = parse_cards(board_cards)
    if len(h_ids) != 2 or len(b_ids) not in (3, 4):
        return {"outs": [], "total_outs": 0, "by_category": {}, "summary": "Disponível no Flop e Turn."}

    dead = set(h_ids) | set(b_ids)
    remaining = [c for c in ALL_CARD_IDS if c not in dead]

    old_hero_score = evaluate_7cards(h_ids + b_ids)
    old_cat = evaluate_score_category(old_hero_score)

    combos: List[Tuple[int, int]] = []
    if villain_hand_or_range:
        combos = parse_range_to_combos(villain_hand_or_range, dead_cards=list(dead))

    # Se for range grande, amostra até 60 combos representativos de forma determinística
    if len(combos) > 60:
        step = max(1, len(combos) // 60)
        eval_combos = combos[::step][:60]
    else:
        eval_combos = combos

    # Determinar combos contra os quais o Herói está atualmente atrás ou empatado
    behind_combos: List[Tuple[int, int]] = []
    if eval_combos:
        for vc1, vc2 in eval_combos:
            if vc1 in dead or vc2 in dead:
                continue
            v_score = evaluate_7cards([vc1, vc2] + b_ids)
            if old_hero_score <= v_score:
                behind_combos.append((vc1, vc2))

    out_entries: List[Dict[str, str]] = []
    by_category: Dict[str, int] = {}

    if behind_combos:
        for nc in remaining:
            wins_now = 0
            valid = 0
            h_new = evaluate_7cards(h_ids + b_ids + [nc])
            for vc1, vc2 in behind_combos:
                if nc == vc1 or nc == vc2:
                    continue
                valid += 1
                v_new = evaluate_7cards([vc1, vc2] + b_ids + [nc])
                if h_new > v_new:
                    wins_now += 1
            if valid == 0:
                continue
            # Mão exata: vira vitória; range: melhora contra >= 50% dos combos à frente
            threshold = 1.0 if len(eval_combos) == 1 else 0.5
            if (wins_now / valid) >= threshold:
                cat_label = _describe_out_improvement(h_ids, b_ids, nc, old_cat)
                cs = id_to_card(nc)
                out_entries.append({
                    "card": cs,
                    "rank": cs[0],
                    "suit": cs[1],
                    "category": cat_label,
                })
                by_category[cat_label] = by_category.get(cat_label, 0) + 1
    else:
        # Sem vilão à frente ou sem range: lista cartas que sobem a categoria da mão ou completam overcard
        hero_ranks = set(c >> 2 for c in h_ids)
        for nc in remaining:
            new_score = evaluate_7cards(h_ids + b_ids + [nc])
            new_cat = evaluate_score_category(new_score)
            if new_cat > old_cat and (new_cat >= 2 or (nc >> 2) in hero_ranks):
                cat_label = _describe_out_improvement(h_ids, b_ids, nc, old_cat)
                cs = id_to_card(nc)
                out_entries.append({
                    "card": cs,
                    "rank": cs[0],
                    "suit": cs[1],
                    "category": cat_label,
                })
                by_category[cat_label] = by_category.get(cat_label, 0) + 1

    parts = [f"{cnt}× {cat}" for cat, cnt in sorted(by_category.items(), key=lambda x: -x[1])]
    summary = f"{len(out_entries)} outs ({', '.join(parts)})" if out_entries else "0 outs limpos detectados"

    return {
        "outs": out_entries,
        "total_outs": len(out_entries),
        "by_category": by_category,
        "summary": summary,
    }


# ---------------------------------------------------------------------------
# Street-Accurate Equity Calculator
# ---------------------------------------------------------------------------

def calculate_equity(
    hero_cards: Sequence[Union[str, int]],
    villain_range: Union[str, Sequence[Union[str, Tuple[int, int]]]],
    board_cards: Optional[Sequence[Union[str, int]]] = None,
    iterations: int = 6000,
    seed: Optional[int] = None,
) -> Dict[str, object]:
    """Calcula equidade real de Herói vs Range explícito do Vilão com card removal."""
    t0 = time.perf_counter()
    h_ids = parse_cards(hero_cards)
    b_ids = parse_cards(board_cards or [])
    if len(h_ids) != 2:
        raise ValueError("Herói deve ter exatamente 2 cartas.")
    if len(b_ids) not in (0, 3, 4, 5):
        raise ValueError("Bordo deve ter 0, 3, 4 ou 5 cartas.")

    dead_set = set(h_ids) | set(b_ids)
    if len(dead_set) != len(h_ids) + len(b_ids):
        raise ValueError("Cartas duplicadas entre Herói e Bordo.")

    combos = parse_range_to_combos(villain_range, dead_cards=list(dead_set))
    if not combos:
        raise ValueError("Range do vilão vazio após card removal.")

    rng = random.Random(seed)
    wins = 0.0
    ties = 0.0
    losses = 0.0
    samples = 0
    category_counts: Dict[str, int] = {}

    street = {0: "preflop", 3: "flop", 4: "turn", 5: "river"}[len(b_ids)]

    if len(b_ids) == 5:
        # RIVER: 100% exato contra cada combo válido do range do vilão
        method = "exact_river"
        h_score = evaluate_7cards(h_ids + b_ids)
        h_cat = CATEGORY_NAMES_PT[evaluate_score_category(h_score)]
        for vc1, vc2 in combos:
            v_score = evaluate_7cards([vc1, vc2] + b_ids)
            if h_score > v_score:
                wins += 1
            elif h_score < v_score:
                losses += 1
            else:
                ties += 1
            samples += 1
        category_counts[h_cat] = samples

    elif len(b_ids) == 4:
        # TURN: enumeração exata quando combos * 44 <= 15.000; caso contrário MC estratificado >= 5.000
        if len(combos) * 44 <= 15000:
            method = "exact_turn"
            for vc1, vc2 in combos:
                combo_dead = dead_set | {vc1, vc2}
                for rc in ALL_CARD_IDS:
                    if rc in combo_dead:
                        continue
                    board5 = b_ids + [rc]
                    h_score = evaluate_7cards(h_ids + board5)
                    v_score = evaluate_7cards([vc1, vc2] + board5)
                    if h_score > v_score:
                        wins += 1
                    elif h_score < v_score:
                        losses += 1
                    else:
                        ties += 1
                    cat_name = CATEGORY_NAMES_PT[evaluate_score_category(h_score)]
                    category_counts[cat_name] = category_counts.get(cat_name, 0) + 1
                    samples += 1
        else:
            method = "stratified_mc_turn"
            n_runs = max(5000, iterations)
            for i in range(n_runs):
                vc1, vc2 = combos[i % len(combos)] if i < len(combos) else combos[rng.randrange(len(combos))]
                while True:
                    rc = ALL_CARD_IDS[rng.randrange(52)]
                    if rc not in dead_set and rc != vc1 and rc != vc2:
                        break
                board5 = b_ids + [rc]
                h_score = evaluate_7cards(h_ids + board5)
                v_score = evaluate_7cards([vc1, vc2] + board5)
                if h_score > v_score:
                    wins += 1
                elif h_score < v_score:
                    losses += 1
                else:
                    ties += 1
                cat_name = CATEGORY_NAMES_PT[evaluate_score_category(h_score)]
                category_counts[cat_name] = category_counts.get(cat_name, 0) + 1
                samples += 1

    else:
        # FLOP (3) / PREFLOP (0): Monte Carlo otimizado (5.000–10.000 iterações) com card removal
        method = "monte_carlo"
        n_runs = max(5000, min(10000, iterations))
        need = 5 - len(b_ids)
        base_rem = [c for c in ALL_CARD_IDS if c not in dead_set]
        n_combos = len(combos)
        for _ in range(n_runs):
            vc1, vc2 = combos[rng.randrange(n_combos)]
            # Amostra `need` cartas sem colisão com vc1/vc2
            drawn: List[int] = []
            used_v1, used_v2 = vc1, vc2
            while len(drawn) < need:
                rc = base_rem[rng.randrange(len(base_rem))]
                if rc != used_v1 and rc != used_v2 and rc not in drawn:
                    drawn.append(rc)
            board5 = b_ids + drawn
            h_score = evaluate_7cards(h_ids + board5)
            v_score = evaluate_7cards([vc1, vc2] + board5)
            if h_score > v_score:
                wins += 1
            elif h_score < v_score:
                losses += 1
            else:
                ties += 1
            cat_name = CATEGORY_NAMES_PT[evaluate_score_category(h_score)]
            category_counts[cat_name] = category_counts.get(cat_name, 0) + 1
            samples += 1

    hero_eq = ((wins + 0.5 * ties) / samples) * 100.0
    villain_eq = ((losses + 0.5 * ties) / samples) * 100.0
    tie_pct = (ties / samples) * 100.0
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    distribution = [
        {"category": k, "pct": round((v / samples) * 100.0, 1)}
        for k, v in sorted(category_counts.items(), key=lambda x: -x[1])
    ]

    return {
        "hero_equity_pct": round(hero_eq, 2),
        "villain_equity_pct": round(villain_eq, 2),
        "tie_pct": round(tie_pct, 2),
        "method": method,
        "street": street,
        "samples": samples,
        "villain_combos_count": len(combos),
        "elapsed_ms": elapsed_ms,
        "showdown_distribution": distribution,
        "current_strength": classify_hand_strength(h_ids, b_ids),
    }


# ---------------------------------------------------------------------------
# Fórmulas Fundamentais
# ---------------------------------------------------------------------------

def calculate_spr(effective_stack_current: float, current_pot: float) -> float:
    """SPR = stack efetivo atual / pote atual."""
    if current_pot <= 0:
        raise ValueError("Pote atual deve ser maior que zero.")
    return round(float(effective_stack_current) / float(current_pot), 2)


def calculate_pot_odds(pot: float, call_amount: float) -> float:
    """Equidade mínima necessária (%) para pagar uma aposta no breakeven."""
    total = float(pot) + float(call_amount)
    if total <= 0:
        return 0.0
    return round((float(call_amount) / total) * 100.0, 2)


def calculate_mdf(pot: float, bet_size: float) -> float:
    """Minimum Defense Frequency (%) = pot / (pot + bet_size)."""
    total = float(pot) + float(bet_size)
    if total <= 0:
        return 100.0
    return round((float(pot) / total) * 100.0, 2)


def calculate_ev_call(equity_pct: float, pot: float, call_amount: float) -> float:
    """EV do call em fichas/bb: (eq * (pot + call)) - call."""
    eq = float(equity_pct) / 100.0
    return round(eq * (float(pot) + float(call_amount)) - float(call_amount), 2)
