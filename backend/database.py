"""Persistência SQLite local do AprendaPoker v2.0."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "aprendapoker.db"


def get_conn(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[Path] = None) -> None:
    conn = get_conn(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS module_lessons_done (
                module_id TEXT PRIMARY KEY,
                completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS spot_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                spot_id TEXT NOT NULL,
                module_id TEXT NOT NULL,
                dedup_key TEXT DEFAULT '',
                chosen_action TEXT NOT NULL,
                correct_action TEXT NOT NULL,
                is_correct INTEGER NOT NULL,
                spot_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS ai_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                primary_model TEXT DEFAULT '',
                fallback_model TEXT DEFAULT '',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS lab_hands (
                hand_id TEXT PRIMARY KEY,
                stakes TEXT DEFAULT '',
                hero_cards TEXT DEFAULT '',
                board_cards TEXT DEFAULT '',
                all_in_street TEXT DEFAULT '',
                all_in_equity_pct REAL,
                net_bb REAL DEFAULT 0,
                ev_diff_bb REAL,
                leak_tags_json TEXT DEFAULT '[]',
                hand_json TEXT NOT NULL,
                imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        conn.execute(
            "INSERT OR IGNORE INTO ai_settings (id, primary_model, fallback_model) VALUES (1, '', '')"
        )
        conn.commit()
    finally:
        conn.close()


def mark_lesson_complete(module_id: str, db_path: Optional[Path] = None) -> None:
    conn = get_conn(db_path)
    try:
        conn.execute(
            "INSERT OR REPLACE INTO module_lessons_done (module_id, completed_at) VALUES (?, CURRENT_TIMESTAMP)",
            (module_id,),
        )
        conn.commit()
    finally:
        conn.close()


def get_progress(db_path: Optional[Path] = None) -> Dict[str, Dict[str, object]]:
    conn = get_conn(db_path)
    try:
        lessons = {row["module_id"] for row in conn.execute("SELECT module_id FROM module_lessons_done")}
        rows = conn.execute(
            """
            SELECT module_id,
                   COUNT(*) AS total,
                   SUM(is_correct) AS correct
            FROM spot_attempts
            GROUP BY module_id
            """
        ).fetchall()
        stats: Dict[str, Dict[str, object]] = {}
        for r in rows:
            stats[r["module_id"]] = {
                "attempts": int(r["total"]),
                "correct": int(r["correct"] or 0),
                "lesson_done": r["module_id"] in lessons,
            }
        for mid in lessons:
            if mid not in stats:
                stats[mid] = {"attempts": 0, "correct": 0, "lesson_done": True}
        return stats
    finally:
        conn.close()


def save_spot_attempt(
    spot_id: str,
    module_id: str,
    dedup_key: str,
    chosen_action: str,
    correct_action: str,
    is_correct: bool,
    spot_payload: Dict[str, object],
    db_path: Optional[Path] = None,
) -> int:
    conn = get_conn(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO spot_attempts
            (spot_id, module_id, dedup_key, chosen_action, correct_action, is_correct, spot_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                spot_id,
                module_id,
                dedup_key,
                chosen_action,
                correct_action,
                1 if is_correct else 0,
                json.dumps(spot_payload, ensure_ascii=False),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_mistakes(limit: int = 50, db_path: Optional[Path] = None) -> List[Dict[str, object]]:
    conn = get_conn(db_path)
    try:
        rows = conn.execute(
            """
            SELECT id, spot_id, module_id, chosen_action, correct_action, spot_json, created_at
            FROM spot_attempts
            WHERE is_correct = 0
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        out = []
        for r in rows:
            spot = json.loads(r["spot_json"])
            out.append({
                "attempt_id": r["id"],
                "spot_id": r["spot_id"],
                "module_id": r["module_id"],
                "chosen_action": r["chosen_action"],
                "correct_action": r["correct_action"],
                "created_at": r["created_at"],
                "spot": spot,
            })
        return out
    finally:
        conn.close()


def delete_mistake(attempt_id: int, db_path: Optional[Path] = None) -> bool:
    conn = get_conn(db_path)
    try:
        cur = conn.execute("DELETE FROM spot_attempts WHERE id = ?", (attempt_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def get_ai_settings(db_path: Optional[Path] = None) -> Dict[str, str]:
    conn = get_conn(db_path)
    try:
        row = conn.execute("SELECT primary_model, fallback_model FROM ai_settings WHERE id = 1").fetchone()
        if not row:
            return {"primary_model": "", "fallback_model": ""}
        return {
            "primary_model": row["primary_model"] or "",
            "fallback_model": row["fallback_model"] or "",
        }
    finally:
        conn.close()


def save_ai_settings(primary_model: str, fallback_model: str, db_path: Optional[Path] = None) -> Dict[str, str]:
    conn = get_conn(db_path)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO ai_settings (id, primary_model, fallback_model, updated_at)
            VALUES (1, ?, ?, CURRENT_TIMESTAMP)
            """,
            (primary_model.strip(), fallback_model.strip()),
        )
        conn.commit()
        return {"primary_model": primary_model.strip(), "fallback_model": fallback_model.strip()}
    finally:
        conn.close()


def save_lab_hands(hands: List[Dict[str, object]], db_path: Optional[Path] = None) -> int:
    conn = get_conn(db_path)
    try:
        count = 0
        for h in hands:
            conn.execute(
                """
                INSERT OR REPLACE INTO lab_hands
                (hand_id, stakes, hero_cards, board_cards, all_in_street, all_in_equity_pct, net_bb, ev_diff_bb, leak_tags_json, hand_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(h["hand_id"]),
                    str(h.get("stakes", "")),
                    " ".join(h.get("hero_cards", [])),  # type: ignore[arg-type]
                    " ".join(h.get("board_cards", [])),  # type: ignore[arg-type]
                    str(h.get("all_in_street", "")),
                    h.get("all_in_equity_pct"),
                    float(h.get("net_bb", 0.0)),
                    h.get("ev_diff_bb"),
                    json.dumps(h.get("leak_tags", []), ensure_ascii=False),
                    json.dumps(h, ensure_ascii=False),
                ),
            )
            count += 1
        conn.commit()
        return count
    finally:
        conn.close()


def list_lab_hands(limit: int = 100, db_path: Optional[Path] = None) -> List[Dict[str, object]]:
    conn = get_conn(db_path)
    try:
        rows = conn.execute(
            "SELECT hand_json FROM lab_hands ORDER BY imported_at DESC, rowid DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [json.loads(r["hand_json"]) for r in rows]
    finally:
        conn.close()


def get_lab_hand(hand_id: str, db_path: Optional[Path] = None) -> Optional[Dict[str, object]]:
    conn = get_conn(db_path)
    try:
        row = conn.execute("SELECT hand_json FROM lab_hands WHERE hand_id = ?", (hand_id,)).fetchone()
        return json.loads(row["hand_json"]) if row else None
    finally:
        conn.close()
