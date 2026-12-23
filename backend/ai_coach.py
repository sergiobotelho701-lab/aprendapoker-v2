"""Coach IA Resiliente v2.0 — Descoberta Dinâmica de Modelos + Cadeia de Fallback + Offline Determinístico.

NUNCA fixa versão de modelo (como gemini-2.5-flash) no código.
Lê `GEMINI_MODELS` do .env e as preferências salvas no SQLite (`ai_settings`).
"""

from __future__ import annotations

import os
import time
from typing import Callable, Dict, List, Optional, Tuple

from backend.database import get_ai_settings

try:
    from google import genai
except Exception:  # pragma: no cover
    genai = None  # type: ignore[assignment]


def _get_api_key() -> str:
    return (os.getenv("GEMINI_API_KEY") or "").strip()


def _parse_env_models() -> List[str]:
    raw = (os.getenv("GEMINI_MODELS") or "").strip()
    if not raw:
        return []
    return [m.strip() for m in raw.split(",") if m.strip()]


def build_model_queue() -> List[str]:
    """Constrói a fila ordenada: primary_model (DB) -> fallback_model (DB) -> GEMINI_MODELS (.env)."""
    settings = get_ai_settings()
    candidates: List[str] = []
    for m in (settings.get("primary_model", ""), settings.get("fallback_model", ""), *_parse_env_models()):
        cleaned = m.strip()
        if cleaned and cleaned not in candidates:
            candidates.append(cleaned)
    return candidates


def list_available_models(client_factory: Optional[Callable[[str], object]] = None) -> Dict[str, object]:
    """Consulta `client.models.list()` e retorna apenas modelos compatíveis com `generateContent`."""
    api_key = _get_api_key()
    settings = get_ai_settings()
    env_models = _parse_env_models()

    if not api_key:
        return {
            "configured": False,
            "models": [],
            "primary_model": settings.get("primary_model", ""),
            "fallback_model": settings.get("fallback_model", ""),
            "env_models": env_models,
            "message": "GEMINI_API_KEY não configurada — usando Modo Offline Determinístico.",
        }

    try:
        if client_factory is not None:
            client = client_factory(api_key)
        elif genai is not None:
            client = genai.Client(api_key=api_key)
        else:
            raise RuntimeError("Biblioteca google-genai não disponível.")

        discovered: List[Dict[str, str]] = []
        for model in client.models.list():  # type: ignore[attr-defined]
            name = getattr(model, "name", "") or ""
            # Remove prefixo 'models/' se presente
            model_id = name.replace("models/", "")
            supported = getattr(model, "supported_actions", None) or getattr(
                model, "supported_generation_methods", None
            )
            if supported is not None:
                supported_lower = [str(s).lower() for s in supported]
                if not any("generatecontent" in s for s in supported_lower):
                    continue
            if not model_id or "embedding" in model_id.lower() or "imagen" in model_id.lower():
                continue
            discovered.append({
                "id": model_id,
                "display_name": getattr(model, "display_name", "") or model_id,
            })

        return {
            "configured": True,
            "models": discovered,
            "primary_model": settings.get("primary_model", ""),
            "fallback_model": settings.get("fallback_model", ""),
            "env_models": env_models,
            "message": f"{len(discovered)} modelos compatíveis encontrados.",
        }
    except Exception as exc:
        return {
            "configured": True,
            "models": [],
            "primary_model": settings.get("primary_model", ""),
            "fallback_model": settings.get("fallback_model", ""),
            "env_models": env_models,
            "message": f"Não foi possível listar modelos da API agora ({type(exc).__name__}).",
        }


def _extract_status_code(exc: Exception) -> Optional[int]:
    for attr in ("code", "status_code"):
        val = getattr(exc, attr, None)
        if isinstance(val, int):
            return val
    msg = str(exc)
    for code in (503, 429, 404, 403, 401, 500):
        if str(code) in msg:
            return code
    return None


def _build_offline_markdown_spot(
    spot: Dict[str, object],
    chosen_action: Optional[str] = None,
) -> str:
    """Fallback determinístico local em 3 blocos Markdown (sem asteriscos crus fora de sintaxe válida)."""
    correct = str(spot.get("correct_action", ""))
    concept = str(spot.get("concept_tag", "Conceito da mão"))
    header = str(spot.get("context_header", ""))
    metrics = spot.get("math_metrics") or {}
    outs = spot.get("outs") or {}
    hero_cards = " ".join(spot.get("hero_cards") or [])  # type: ignore[arg-type]
    board_cards = " ".join(spot.get("board_cards") or [])  # type: ignore[arg-type]
    explanation = str(spot.get("explanation", ""))

    spr = metrics.get("spr")
    pot_odds = metrics.get("pot_odds_pct")
    eq = metrics.get("equity_pct")
    mdf = metrics.get("mdf_pct")
    ev_call = metrics.get("ev_call_bb")

    math_lines = [f"- **Contexto:** {header} | Mão: `{hero_cards}`" + (f" | Bordo: `{board_cards}`" if board_cards else "")]
    if spr is not None:
        math_lines.append(f"- **SPR:** {spr}")
    if eq is not None:
        math_lines.append(f"- **Equidade vs. Range:** {eq}%")
    if pot_odds is not None:
        math_lines.append(f"- **Pot Odds Necessárias:** {pot_odds}%")
    if mdf is not None:
        math_lines.append(f"- **MDF:** {mdf}%")
    if ev_call is not None:
        sign = "+" if float(ev_call) >= 0 else ""
        math_lines.append(f"- **EV do Call:** {sign}{ev_call} bb")
    if outs and outs.get("total_outs"):
        math_lines.append(f"- **Outs Detectados:** {outs.get('summary')}")

    status_line = ""
    if chosen_action:
        if chosen_action == correct:
            status_line = f"Você escolheu **{chosen_action}** e acertou a linha recomendada."
        else:
            status_line = f"Você escolheu **{chosen_action}**, mas a linha matematicamente superior é **{correct}**."
    else:
        status_line = f"A linha recomendada para este spot é **{correct}**."

    return "\n".join([
        "### 1. Diagnóstico Matemático",
        *math_lines,
        "",
        "### 2. Leitura Estratégica & Conceito",
        f"- **Conceito-chave:** {concept}",
        f"- {status_line}",
        f"- {explanation}",
        "",
        "### 3. Ajuste Prático",
        f"- Priorize comparar **Pot Odds vs. Equidade** (no pós-flop) ou **posição e fronteira do range 13×13** (no pré-flop) antes de clicar.",
        f"- Repita este conceito no modo **Treino Infinito (Drill)** para fixar a frequência correta.",
    ])


def _build_offline_markdown_hand(hand: Dict[str, object]) -> str:
    """Fallback determinístico em 3 blocos para análise de mão importada no Laboratório."""
    hand_id = hand.get("hand_id", "")
    hero_cards = " ".join(hand.get("hero_cards") or [])  # type: ignore[arg-type]
    board_cards = " ".join(hand.get("board_cards") or [])  # type: ignore[arg-type]
    all_in_street = hand.get("all_in_street") or "Sem all-in"
    all_in_eq = hand.get("all_in_equity_pct")
    ev_diff = hand.get("ev_diff_bb")
    net_bb = hand.get("net_bb", 0)
    tags = hand.get("leak_tags") or []

    math_lines = [
        f"- **Mão #{hand_id}** | Herói: `{hero_cards}` | Bordo: `{board_cards or 'Pré-Flop'}`",
        f"- **Resultado líquido:** {net_bb:+.2f} bb",
        f"- **Rua do All-in:** {all_in_street}",
    ]
    if all_in_eq is not None:
        math_lines.append(f"- **Equidade exata no All-in:** {all_in_eq}%")
    if ev_diff is not None:
        math_lines.append(f"- **Diferença vs. EV (All-in):** {ev_diff:+.2f} bb")

    if tags:
        leak_lines = [f"- **{t}** detectado automaticamente pelo analisador local." for t in tags]
        advice = "- Revise o sizing e a força relativa da mão em bordos perigosos antes de comprometer o stack."
    else:
        leak_lines = ["- Nenhum leak estrutural automático foi detectado nesta mão."]
        advice = "- Continue monitorando o sizing de 3-bet, defesa OOP e controle de pote em bordos dobrados/trincados."

    return "\n".join([
        "### 1. Diagnóstico Matemático",
        *math_lines,
        "",
        "### 2. Leitura Estratégica & Leaks",
        *leak_lines,
        "",
        "### 3. Ajuste Prático",
        advice,
    ])


def _call_with_fallback(
    prompt: str,
    offline_markdown: str,
    client_factory: Optional[Callable[[str], object]] = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, object]:
    """Tenta a fila de modelos com backoff (1s, 2.5s) para 503/429 e cai para offline determinístico."""
    api_key = _get_api_key()
    models = build_model_queue()

    if not api_key or not models:
        return {
            "markdown": offline_markdown,
            "engine_used": "Modo Offline Determinístico",
            "fallback_triggered": True,
            "model_id": None,
        }

    try:
        if client_factory is not None:
            client = client_factory(api_key)
        elif genai is not None:
            client = genai.Client(api_key=api_key)
        else:
            raise RuntimeError("google-genai não instalado.")
    except Exception:
        return {
            "markdown": offline_markdown,
            "engine_used": "Modo Offline Determinístico",
            "fallback_triggered": True,
            "model_id": None,
        }

    backoffs = (1.0, 2.5)
    for model_id in models:
        for attempt in range(len(backoffs) + 1):
            try:
                resp = client.models.generate_content(  # type: ignore[attr-defined]
                    model=model_id,
                    contents=prompt,
                )
                text = (getattr(resp, "text", None) or "").strip()
                if text:
                    return {
                        "markdown": text,
                        "engine_used": f"Modelo usado: {model_id}",
                        "fallback_triggered": False,
                        "model_id": model_id,
                    }
                break
            except Exception as exc:
                status = _extract_status_code(exc)
                if status in (503, 429) and attempt < len(backoffs):
                    sleep_fn(backoffs[attempt])
                    continue
                # 404/403 ou erro persistente -> próximo modelo da fila
                break

    return {
        "markdown": offline_markdown,
        "engine_used": "Modo Offline Determinístico",
        "fallback_triggered": True,
        "model_id": None,
    }


def analyze_spot(
    spot: Dict[str, object],
    chosen_action: Optional[str] = None,
    client_factory: Optional[Callable[[str], object]] = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, object]:
    offline_md = _build_offline_markdown_spot(spot, chosen_action=chosen_action)
    prompt = (
        "Você é um coach profissional de Texas Hold'em. Responda em português do Brasil, de forma concisa, "
        "EXATAMENTE em 3 blocos Markdown:\n"
        "### 1. Diagnóstico Matemático\n"
        "### 2. Leitura Estratégica & Conceito\n"
        "### 3. Ajuste Prático\n\n"
        f"Spot: {spot.get('context_header')}\n"
        f"Conceito: {spot.get('concept_tag')}\n"
        f"Cartas do Herói: {spot.get('hero_cards')}\n"
        f"Bordo: {spot.get('board_cards')}\n"
        f"Métricas: {spot.get('math_metrics')}\n"
        f"Ação escolhida pelo aluno: {chosen_action}\n"
        f"Ação correta: {spot.get('correct_action')}\n"
        f"Explicação base: {spot.get('explanation')}\n"
    )
    return _call_with_fallback(prompt, offline_md, client_factory=client_factory, sleep_fn=sleep_fn)


def analyze_hand(
    hand: Dict[str, object],
    client_factory: Optional[Callable[[str], object]] = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, object]:
    offline_md = _build_offline_markdown_hand(hand)
    prompt = (
        "Você é um coach profissional de pôquer. Analise esta mão do GGPoker em português do Brasil, "
        "EXATAMENTE em 3 blocos Markdown:\n"
        "### 1. Diagnóstico Matemático\n"
        "### 2. Leitura Estratégica & Leaks\n"
        "### 3. Ajuste Prático\n\n"
        f"Mão: {hand.get('hand_id')} | Herói: {hand.get('hero_cards')} | Bordo: {hand.get('board_cards')}\n"
        f"Rua do all-in: {hand.get('all_in_street')} | Equidade: {hand.get('all_in_equity_pct')}%\n"
        f"Resultado: {hand.get('net_bb')} bb | EV diff: {hand.get('ev_diff_bb')} bb\n"
        f"Leak tags detectadas: {hand.get('leak_tags')}\n"
    )
    return _call_with_fallback(prompt, offline_md, client_factory=client_factory, sleep_fn=sleep_fn)
