from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

DB_PATH = Path(__file__).resolve().parents[2] / "prompt_doctor_2.db"


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                analysis_type TEXT NOT NULL,
                input_text TEXT,
                result_json TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS powerbi_dashboards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                config_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        default_dashboard = {
            "title": "Prompt Doctor 2.0 Dashboard",
            "cards": [
                {"label": "Positive sentiment", "value": 78, "tone": "positive"},
                {"label": "Resume match score", "value": 87, "tone": "success"},
                {"label": "Active users", "value": 1240, "tone": "info"},
                {"label": "Avg analysis time", "value": "2.4m", "tone": "neutral"},
            ],
            "trend": [42, 48, 58, 61, 70, 78],
        }
        existing = conn.execute(
            "SELECT COUNT(*) AS count FROM powerbi_dashboards WHERE name = ?",
            ("default",),
        ).fetchone()
        if existing["count"] == 0:
            conn.execute(
                "INSERT INTO powerbi_dashboards (name, config_json, created_at) VALUES (?, ?, ?)",
                ("default", json.dumps(default_dashboard), datetime.now(timezone.utc).isoformat()),
            )
        conn.commit()


def save_analysis_log(user_id: str, analysis_type: str, input_text: str, result: Dict[str, Any]) -> Dict[str, Any]:
    with get_connection() as conn:
        payload = json.dumps(result, default=str)
        cursor = conn.execute(
            "INSERT INTO analysis_logs (user_id, analysis_type, input_text, result_json, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id or "anon", analysis_type, input_text or "", payload, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        log_id = cursor.lastrowid
    return {"id": log_id, "status": "saved"}


def get_dashboard_snapshot() -> Dict[str, Any]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT config_json FROM powerbi_dashboards WHERE name = 'default' ORDER BY id DESC LIMIT 1"
        ).fetchone()
    if row is None:
        return {"title": "Prompt Doctor 2.0 Dashboard", "cards": [], "trend": []}
    return json.loads(row["config_json"])


def get_recent_logs(limit: int = 10) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM analysis_logs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]
