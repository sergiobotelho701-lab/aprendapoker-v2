"""API FastAPI do AprendaPoker v2.0."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()

from backend.ai_coach import analyze_hand, analyze_spot, list_available_models
from backend.curriculum import get_module, get_modules
from backend.database import (
    delete_mistake,
    get_lab_hand,
    get_progress,
    init_db,
    list_lab_hands,
    list_mistakes,
    mark_lesson_complete,
    save_ai_settings,
    save_lab_hands,
    save_spot_attempt,
)
from backend.hand_parser import parse_ggpoker_file
from backend.math_engine import (
    calculate_equity,
    calculate_ev_call,
    calculate_outs,
    calculate_pot_odds,
)
from backend.ranges import get_catalog, get_matrix_payload, get_presets
from backend.spot_generator import generate_spot

SAMPLE_GGPOKER_PATH = Path(__file__).resolve().parent.parent / "sample_data" / "ggpoker_sample.txt"

app = FastAPI(title="AprendaPoker v2.0 API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    init_db()


# ---------------------------------------------------------------------------
# Request Schemas
# ---------------------------------------------------------------------------

class SpotSubmitRequest(BaseModel):
    spot: Dict[str, object]
    chosen_action: str


class SimulateRequest(BaseModel):
    hero_cards: List[str]
    board_cards: List[str] = []
    villain_range: str
    iterations: int = 6000
    pot_bb: Optional[float] = None
    call_bb: Optional[float] = None


class AISettingsRequest(BaseModel):
    primary_model: str = ""
    fallback_model: str = ""


class CoachSpotRequest(BaseModel):
    spot: Dict[str, object]
    chosen_action: Optional[str] = None


# ---------------------------------------------------------------------------
# Health & Curriculum
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "version": "2.0.0"}


@app.get("/api/curriculum")
def curriculum() -> Dict[str, object]:
    progress = get_progress()
    modules_out = []
    for m in get_modules():
        mid = str(m["id"])
        p = progress.get(mid, {"attempts": 0, "correct": 0, "lesson_done": False})
        modules_out.append({
            **m,
            "progress": {
                "lesson_done": bool(p.get("lesson_done", False)),
                "attempts": int(p.get("attempts", 0)),
                "correct": int(p.get("correct", 0)),
                "target": int(m.get("practice_target", 8)),
            },
        })
    return {"modules": modules_out}


@app.post("/api/curriculum/{module_id}/lesson-complete")
def complete_lesson(module_id: str) -> Dict[str, object]:
    try:
        get_module(module_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    mark_lesson_complete(module_id)
    return {"ok": True, "module_id": module_id}


# ---------------------------------------------------------------------------
# Spots & Treino Infinito (Drill)
# ---------------------------------------------------------------------------

@app.get("/api/spots/next")
def next_spot(
    module_id: str = Query(...),
    exclude: Optional[str] = Query(None, description="Lista separada por vírgula de dedup_keys recentes"),
) -> Dict[str, object]:
    try:
        get_module(module_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    exclude_keys = {k.strip() for k in exclude.split(",") if k.strip()} if exclude else set()
    spot = generate_spot(module_id=module_id, exclude_keys=exclude_keys)
    # Remove spoilers (concept_tag e explanation) antes do clique?
    # Enviamos sem exibir no cabeçalho da UI; no submit retornamos completo + matriz.
    return {
        **spot,
        "concept_tag_hidden": True,
    }


@app.get("/api/drill/spot")
def drill_spot(
    module_id: str = Query("mod1_rfi"),
    position: Optional[str] = Query(None),
    format: Optional[str] = Query(None),
    exclude: Optional[str] = Query(None),
) -> Dict[str, object]:
    try:
        get_module(module_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    exclude_keys = {k.strip() for k in exclude.split(",") if k.strip()} if exclude else set()
    spot = generate_spot(
        module_id=module_id,
        position_filter=position,
        format_filter=format,
        exclude_keys=exclude_keys,
    )
    return spot


@app.post("/api/spots/submit")
def submit_spot(req: SpotSubmitRequest) -> Dict[str, object]:
    spot = req.spot
    correct_action = str(spot.get("correct_action", ""))
    chosen_action = req.chosen_action.strip()
    is_correct = chosen_action == correct_action

    attempt_id = save_spot_attempt(
        spot_id=str(spot.get("spot_id", "")),
        module_id=str(spot.get("module_id", "")),
        dedup_key=str(spot.get("dedup_key", "")),
        chosen_action=chosen_action,
        correct_action=correct_action,
        is_correct=is_correct,
        spot_payload=spot,
    )

    matrix_payload = None
    mm = spot.get("matrix_meta")
    if isinstance(mm, dict) and mm.get("format") and mm.get("scenario") and mm.get("position"):
        try:
            matrix_payload = {
                **get_matrix_payload(str(mm["format"]), str(mm["scenario"]), str(mm["position"])),
                "highlight_hand": mm.get("hero_hand_class"),
            }
        except KeyError:
            matrix_payload = None

    return {
        "attempt_id": attempt_id,
        "is_correct": is_correct,
        "chosen_action": chosen_action,
        "correct_action": correct_action,
        "concept_tag": spot.get("concept_tag", ""),
        "explanation": spot.get("explanation", ""),
        "math_metrics": spot.get("math_metrics", {}),
        "outs": spot.get("outs", {"outs": [], "total_outs": 0, "summary": ""}),
        "matrix_review": matrix_payload,
    }


@app.get("/api/mistakes")
def get_mistakes() -> Dict[str, object]:
    return {"mistakes": list_mistakes()}


@app.delete("/api/mistakes/{attempt_id}")
def remove_mistake(attempt_id: int) -> Dict[str, object]:
    deleted = delete_mistake(attempt_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Erro não encontrado.")
    return {"ok": True, "attempt_id": attempt_id}


# ---------------------------------------------------------------------------
# Ranges 13×13 & Explorador Monte Carlo
# ---------------------------------------------------------------------------

@app.get("/api/ranges/catalog")
def ranges_catalog() -> Dict[str, object]:
    return {"catalog": get_catalog()}


@app.get("/api/ranges/matrix")
def ranges_matrix(
    format: str = Query("6max_100bb"),
    scenario: str = Query("RFI"),
    position: str = Query("BTN"),
) -> Dict[str, object]:
    try:
        return get_matrix_payload(format, scenario, position)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/explorer/presets")
def explorer_presets() -> Dict[str, object]:
    return {"presets": get_presets()}


@app.post("/api/explorer/simulate")
def explorer_simulate(req: SimulateRequest) -> Dict[str, object]:
    try:
        eq = calculate_equity(
            hero_cards=req.hero_cards,
            villain_range=req.villain_range,
            board_cards=req.board_cards,
            iterations=max(5000, min(10000, req.iterations)),
        )
        outs = calculate_outs(req.hero_cards, req.board_cards, req.villain_range) if len(req.board_cards) in (3, 4) else {
            "outs": [],
            "total_outs": 0,
            "by_category": {},
            "summary": "Adicione 3 (Flop) ou 4 (Turn) cartas no bordo para ver os outs visuais.",
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    pot_odds_eval = None
    if req.pot_bb is not None and req.call_bb is not None and req.call_bb > 0 and req.pot_bb >= 0:
        req_eq = calculate_pot_odds(req.pot_bb, req.call_bb)
        ev_bb = calculate_ev_call(float(eq["hero_equity_pct"]), req.pot_bb, req.call_bb)
        pot_odds_eval = {
            "pot_bb": req.pot_bb,
            "call_bb": req.call_bb,
            "required_equity_pct": req_eq,
            "ev_bb": ev_bb,
            "is_plus_ev": ev_bb >= 0,
        }

    return {
        **eq,
        "outs": outs,
        "pot_odds_eval": pot_odds_eval,
    }


# ---------------------------------------------------------------------------
# Coach IA Dinâmico
# ---------------------------------------------------------------------------

@app.get("/api/ai/models")
def ai_models() -> Dict[str, object]:
    return list_available_models()


@app.post("/api/ai/models")
def save_models(req: AISettingsRequest) -> Dict[str, object]:
    saved = save_ai_settings(req.primary_model, req.fallback_model)
    return {"ok": True, **saved}


@app.post("/api/ai/coach")
def coach_spot(req: CoachSpotRequest) -> Dict[str, object]:
    return analyze_spot(req.spot, chosen_action=req.chosen_action)


# ---------------------------------------------------------------------------
# Laboratório GGPoker (.txt)
# ---------------------------------------------------------------------------

@app.post("/api/lab/import")
async def lab_import(file: UploadFile = File(...)) -> Dict[str, object]:
    raw = await file.read()
    text = raw.decode("utf-8", errors="ignore")
    hands = parse_ggpoker_file(text)
    if not hands:
        raise HTTPException(status_code=400, detail="Nenhuma mão GGPoker válida encontrada no arquivo .txt.")
    saved = save_lab_hands(hands)
    return {"ok": True, "imported": saved, "hands": hands}


@app.post("/api/lab/import-sample")
def lab_import_sample() -> Dict[str, object]:
    if not SAMPLE_GGPOKER_PATH.exists():
        raise HTTPException(status_code=404, detail="Arquivo de exemplo não encontrado.")
    text = SAMPLE_GGPOKER_PATH.read_text(encoding="utf-8")
    hands = parse_ggpoker_file(text)
    saved = save_lab_hands(hands)
    return {"ok": True, "imported": saved, "hands": hands}


@app.get("/api/lab/hands")
def lab_hands() -> Dict[str, object]:
    return {"hands": list_lab_hands()}


@app.post("/api/lab/hands/{hand_id}/coach")
def lab_hand_coach(hand_id: str) -> Dict[str, object]:
    hand = get_lab_hand(hand_id)
    if not hand:
        raise HTTPException(status_code=404, detail="Mão não encontrada.")
    return analyze_hand(hand)
