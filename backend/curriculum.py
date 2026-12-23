"""Currículo Pedagógico v2.0 — 6 Módulos com Fluxo 'Aprender → Praticar' e Micro-Aulas."""

from __future__ import annotations

from typing import Dict, List

MODULES: List[Dict[str, object]] = [
    {
        "id": "mod1_rfi",
        "number": 1,
        "title": "Posição & Abertura Pré-Flop (RFI 6-Max 100bb)",
        "short_title": "RFI Pré-Flop",
        "category": "preflop",
        "practice_target": 8,
        "description": "Domine quais mãos abrir em cada posição (UTG, HJ, CO, BTN, SB) em mesas 6-Max 100bb.",
        "lesson": {
            "duration": "2 min",
            "type": "matrix",
            "headline": "A regra de ouro da posição: quanto mais perto do Botão, mais mãos você abre.",
            "bullets": [
                "No UTG você enfrenta 5 jogadores ainda por agir — abra ~16% (pares, broadways fortes, suited aces e suited connectors altos).",
                "No CO e BTN a posição em todas as ruas pós-flop permite abrir 28% a 44% das mãos com lucro.",
                "Mãos suited (mesmo naipe) realizam muito mais equidade do que mãos offsuit fracas como K5o ou Q7o.",
            ],
            "matrix_ref": {"format": "6max_100bb", "scenario": "RFI", "position": "CO"},
            "worked_example": {
                "title": "Exemplo Comentado — A8o no CO (6-Max 100bb)",
                "cards": ["Ah", "8d"],
                "board": [],
                "context": "Todos foldam até você no Cutoff (CO) com 100bb.",
                "math_notes": [
                    "Combos: A8o tem 12 combinações (bloqueia AA e AK/AQ/AJ).",
                    "Frequência de RFI no CO ≈ 29% (contra ~16% no UTG).",
                    "Veredito: Fold em UTG/HJ, mas Raise (2.5bb) lucrativo no CO, BTN e SB.",
                ],
                "conclusion": "Ação recomendada: Raise (2.5bb)",
            },
        },
    },
    {
        "id": "mod2_blinds",
        "number": 2,
        "title": "Defesa de Blinds & Jogo vs Open",
        "short_title": "Defesa de Blinds",
        "category": "preflop",
        "practice_target": 8,
        "description": "Aprenda a defender o Big Blind e jogar em posição contra aberturas de UTG, CO e BTN.",
        "lesson": {
            "duration": "2 min",
            "type": "matrix",
            "headline": "O BB já investiu 1bb e fecha a ação pré-flop: suas Pot Odds são ótimas.",
            "bullets": [
                "Vs BTN open de 2.5bb, o BB precisa pagar 1.5bb para disputar ~5.5bb (~27% de equidade bruta).",
                "Defenda amplo com suited hands e pares pequenos; evite dar call fora de posição com offsuit fracas (ex.: J6o, Q4o).",
                "Misture 3-bets polarizadas com mãos como A5s-A2s e 76s/65s para proteger seu range.",
            ],
            "matrix_ref": {"format": "6max_100bb", "scenario": "vs_open", "position": "BB_vs_BTN"},
            "worked_example": {
                "title": "Exemplo Comentado — K9s no BB vs BTN Open",
                "cards": ["Ks", "9s"],
                "board": [],
                "context": "BTN abre para 2.5bb, SB folda, você está no BB com 100bb.",
                "math_notes": [
                    "Pot Odds: pagar 1.5bb para pote final de 5.5bb = 27.3% necessários.",
                    "K9s tem excelente jogabilidade pós-flop (top pairs e flush draws).",
                    "Veredito: Call padrão (ou 3-bet em frequência baixa).",
                ],
                "conclusion": "Ação recomendada: Call",
            },
        },
    },
    {
        "id": "mod3_3bet",
        "number": 3,
        "title": "3-Bet, 4-Bet e Sizing (IP vs OOP)",
        "short_title": "3-Bet & 4-Bet",
        "category": "preflop",
        "practice_target": 8,
        "description": "Construa ranges coerentes de 3-bet e 4-bet usando blockers e posição (IP vs OOP).",
        "lesson": {
            "duration": "2 min",
            "type": "matrix",
            "headline": "Tamanho da 3-bet: ~3x em posição (IP) e ~4x fora de posição (OOP).",
            "bullets": [
                "Evite min-3-bets (< 2.5x): elas dão odds baratas demais para o abridor pagar com todo o range.",
                "Contra uma 3-bet, mãos com blocker de Ás (A5s-A4s) são excelentes 4-bet bluffs porque reduzem AA/AK do vilão.",
                "Pares médios e suited broadways geralmente preferem Call em posição contra 3-bets padrão.",
            ],
            "matrix_ref": {"format": "6max_100bb", "scenario": "vs_3bet", "position": "BTN_vs_BB_3bet"},
            "worked_example": {
                "title": "Exemplo Comentado — A5s no BTN vs BB 3-Bet",
                "cards": ["As", "5s"],
                "board": [],
                "context": "Você abre BTN 2.5bb e o BB faz 3-bet para 10bb.",
                "math_notes": [
                    "Seu Ás bloqueia 25% dos combos de AA e AK do BB.",
                    "Mesmo quando recebe call, A5s pode acertar nut flush e wheel straights.",
                    "Veredito: excelente candidata a 4-bet bluff (ou call misto).",
                ],
                "conclusion": "Ação recomendada: 4-Bet",
            },
        },
    },
    {
        "id": "mod4_postflop_math",
        "number": 4,
        "title": "Matemática Pós-Flop: Pot Odds, Outs e MDF",
        "short_title": "Matemática Pós-Flop",
        "category": "postflop",
        "practice_target": 8,
        "description": "Tome decisões +EV comparando Equidade Real, Pot Odds, Outs exatos e MDF.",
        "lesson": {
            "duration": "2 min",
            "type": "postflop_demo",
            "headline": "Se Equidade > Pot Odds, o call tem Valor Esperado positivo (+EV).",
            "bullets": [
                "Pot Odds = Aposta / (Pote Atual + Aposta). Pagar 6bb num pote de 12bb exige 33.3% de equidade.",
                "Regra rápida de Outs: no Turn, outs × 2 ≈ equidade para o River; no Flop, outs × 4 ≈ equidade até o River.",
                "MDF (Minimum Defense Frequency) = Pote / (Pote + Aposta). Contra aposta de 50% do pote, defenda ~66.7% do range.",
            ],
            "demo_cards": {
                "hero": ["As", "Js"],
                "board": ["Ks", "9h", "4d", "2s"],
                "pot_bb": 18,
                "bet_bb": 6,
                "outs_hint": "9 espadas (Flush) + 3 Ases (Top Pair) = 12 outs limpos",
                "formula_summary": "Pot Odds = 6 / (18 + 6) = 25.0%  |  Equidade no Turn ≈ 12/44 = 27.3%",
            },
            "worked_example": {
                "title": "Exemplo Comentado — Nut Flush Draw + Overcard no Turn",
                "cards": ["As", "Js"],
                "board": ["Ks", "9h", "4d", "2s"],
                "context": "Pote de 18bb no Turn. Vilão aposta 6bb (1/3 do pote).",
                "math_notes": [
                    "Você tem 9 outs de espadas (nut flush) + 3 Ases que podem dar top pair vencedor.",
                    "Pot Odds necessárias: 6 / 24 = 25.0%.",
                    "SPR restante permite ainda extrair implícitas quando acertar o nut flush no river.",
                ],
                "conclusion": "Ação recomendada: Call (+EV direto)",
            },
        },
    },
    {
        "id": "mod5_board_texture",
        "number": 5,
        "title": "Controle de Pote, C-Bet e Leitura de Bordos (Secos, Dobrados, Trincados)",
        "short_title": "Leitura de Bordos",
        "category": "postflop",
        "practice_target": 8,
        "description": "Adapte sua frequência de c-bet, pot control e fold em bordos secos, coordenados, dobrados e trincados.",
        "lesson": {
            "duration": "2 min",
            "type": "postflop_demo",
            "headline": "O SPR e a textura do bordo determinam se sua mão quer pote grande ou pequeno.",
            "bullets": [
                "SPR = Stack Efetivo Atual / Pote Atual. SPR baixo (< 3) favorece comprometer top pair; SPR alto (> 6) exige cuidado.",
                "Em bordos secos (ex.: K72r), quem abriu tem vantagem de range e pode c-betar pequeno (25–33% pote) com alta frequência.",
                "Em bordos trincados ou dobrados (ex.: 8883 ou QQ7), mãos de 1 par têm valor de showdown — prefira Check/Pot Control em vez de inflar o pote.",
            ],
            "demo_cards": {
                "hero": ["Ah", "Qd"],
                "board": ["7s", "7d", "7c", "2h"],
                "pot_bb": 14,
                "bet_bb": 0,
                "outs_hint": "Showdown value com Ás alto / Full House no bordo — evite transformar em blefe sem necessidade",
                "formula_summary": "Stack 86bb / Pote 14bb = SPR 6.14  |  Pot Control protege contra quadras/overpairs",
            },
            "worked_example": {
                "title": "Exemplo Comentado — Top Pair médio em Bordo Dobrado",
                "cards": ["Jd", "Td"],
                "board": ["9c", "9h", "4s", "2d"],
                "context": "Pote de 12bb, stack efetivo de 90bb (SPR 7.50). Vilão dá check.",
                "math_notes": [
                    "SPR = 90 / 12 = 7.50 (pote ainda raso frente ao stack restante).",
                    "Com 2 pares fracos ou overcards com draw, apostar grande isola você contra mãos que te dominam (9x e overpairs).",
                    "Dar Check controla o pote e permite realizar equidade grátis no river.",
                ],
                "conclusion": "Ação recomendada: Check (Pot Control)",
            },
        },
    },
    {
        "id": "mod6_short_stack",
        "number": 6,
        "title": "Short Stack 3-Max (≤15bb — Nash Push/Fold & Induce)",
        "short_title": "Short Stack 3-Max",
        "category": "preflop",
        "practice_target": 8,
        "description": "Maximize seu EV em Spin & Go / 3-Max com 10bb a 15bb usando equilíbrios Push/Fold de Nash.",
        "lesson": {
            "duration": "2 min",
            "type": "matrix",
            "headline": "Com ≤12bb a decisão pré-flop quase sempre é All-in ou Fold.",
            "bullets": [
                "No SB com 10bb você pode shovar mais de 60% do baralho porque há apenas 1 jogador (BB) para acordar com mão forte.",
                "Com 15bb no BTN, mãos premium (AA-JJ, AKs, AQs) podem abrir min-raise para induzir 3-bet all-in dos blinds.",
                "No BB vs All-in, seu call depende das Pot Odds + força de carta alta (Ax, Kx, pares).",
            ],
            "matrix_ref": {"format": "3max_10bb", "scenario": "Push/Fold", "position": "SB"},
            "worked_example": {
                "title": "Exemplo Comentado — K8o no SB com 10bb (3-Max)",
                "cards": ["Kh", "8c"],
                "board": [],
                "context": "3-Max 10bb. BTN folda. Você está no SB contra o BB.",
                "math_notes": [
                    "No push de 10bb você ganha 1.5bb imediatamente sempre que o BB folda.",
                    "K8o bloqueia combos fortes do BB (KK, AK, KQ) e tem ~42% vs range de call.",
                    "Veredito: All-in direto é claramente mais lucrativo que fold ou limp.",
                ],
                "conclusion": "Ação recomendada: All-in (10bb)",
            },
        },
    },
]

MODULES_BY_ID: Dict[str, Dict[str, object]] = {m["id"]: m for m in MODULES}  # type: ignore[misc]


def get_modules() -> List[Dict[str, object]]:
    return MODULES


def get_module(module_id: str) -> Dict[str, object]:
    if module_id not in MODULES_BY_ID:
        raise KeyError(f"Módulo desconhecido: {module_id}")
    return MODULES_BY_ID[module_id]
