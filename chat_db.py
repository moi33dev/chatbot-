from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Dict, List, Optional


DEFAULT_CHAT_DB_PATH = os.path.join(os.path.dirname(__file__), "chatbot.db")


def _utcnow_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


@contextmanager
def get_conn(db_path: str = DEFAULT_CHAT_DB_PATH):
    conn = sqlite3.connect(db_path)
    try:
        conn.row_factory = sqlite3.Row
        yield conn
    finally:
        conn.commit()
        conn.close()


def init_chat_db(db_path: str = DEFAULT_CHAT_DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                message TEXT NOT NULL,
                intent TEXT NOT NULL,
                response TEXT NOT NULL,
                analysis_json TEXT NOT NULL
            );
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_chat_user_id ON chat_history(user_id);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_chat_created_at ON chat_history(created_at);")


def add_message(
    *,
    user_id: str,
    message: str,
    intent: str,
    response: str,
    analysis: Dict[str, Any],
    db_path: str = DEFAULT_CHAT_DB_PATH,
) -> int:
    init_chat_db(db_path)
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO chat_history(user_id, created_at, message, intent, response, analysis_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, _utcnow_iso(), message, intent, response, json.dumps(analysis, ensure_ascii=False)),
        )
        return int(cur.lastrowid)


def list_history(
    *,
    user_id: str,
    limit: int = 30,
    db_path: str = DEFAULT_CHAT_DB_PATH,
) -> List[Dict[str, Any]]:
    init_chat_db(db_path)
    limit = max(1, min(int(limit), 200))

    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, created_at, message, intent, response, analysis_json
            FROM chat_history
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()

    out: List[Dict[str, Any]] = []
    for r in rows:
        analysis = {}
        try:
            analysis = json.loads(r["analysis_json"])
        except Exception:
            analysis = {"raw": r["analysis_json"]}

        out.append(
            {
                "id": r["id"],
                "created_at": r["created_at"],
                "message": r["message"],
                "intent": r["intent"],
                "response": r["response"],
                "analysis": analysis,
            }
        )

    # Devolver en orden cronológico ascendente
    return list(reversed(out))

