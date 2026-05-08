"""
Database layer using SQLite via Python's built-in sqlite3.
Tables: resumes, ats_results, improvements
"""
import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.utils.logger import get_logger

logger = get_logger(__name__)

DB_PATH = Path(__file__).resolve().parent.parent / "ats_resume.db"


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    with _get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS resumes (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                file_name   TEXT    NOT NULL,
                file_path   TEXT    NOT NULL,
                parsed_json TEXT,
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS ats_results (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                resume_id   INTEGER NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
                score       REAL    NOT NULL,
                breakdown   TEXT,
                reasons     TEXT,
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS improvements (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                resume_id         INTEGER NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
                suggestions       TEXT,
                rewritten_content TEXT,
                created_at        DATETIME DEFAULT CURRENT_TIMESTAMP
            );
        """)
    logger.info(f"Database initialized at {DB_PATH}")


# ── Resume operations ───────────────────────────────────────────────────────

def save_resume(file_name: str, file_path: str, parsed_json: Dict) -> int:
    with _get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO resumes (file_name, file_path, parsed_json) VALUES (?, ?, ?)",
            (file_name, file_path, json.dumps(parsed_json)),
        )
        return cur.lastrowid


def get_resume_by_id(resume_id: int) -> Optional[Dict[str, Any]]:
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM resumes WHERE id = ?", (resume_id,)
        ).fetchone()
    if not row:
        return None
    data = dict(row)
    if data.get("parsed_json"):
        data["parsed_json"] = json.loads(data["parsed_json"])
    return data


def list_resumes(limit: int = 50) -> List[Dict[str, Any]]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT id, file_name, created_at FROM resumes ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


# ── ATS results ─────────────────────────────────────────────────────────────

def save_ats_result(
    resume_id: int,
    score: float,
    breakdown,
    reasons: Dict = None,
    grade: str = "C",
) -> int:
    strengths  = json.dumps((reasons or {}).get("strengths",  []))
    weaknesses = json.dumps((reasons or {}).get("weaknesses", []))
    breakdown_json = json.dumps(breakdown) if not isinstance(breakdown, str) else breakdown
    with _get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO ats_results "
            "(resume_id, score, grade, breakdown, strengths, weaknesses) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (resume_id, score, grade, breakdown_json, strengths, weaknesses),
        )
        return cur.lastrowid


def get_ats_result_by_resume(resume_id: int) -> Optional[Dict[str, Any]]:
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM ats_results WHERE resume_id = ? ORDER BY created_at DESC LIMIT 1",
            (resume_id,),
        ).fetchone()
    if not row:
        return None
    data = dict(row)
    for key in ("breakdown", "reasons"):
        if data.get(key):
            data[key] = json.loads(data[key])
    return data


# ── Improvements ────────────────────────────────────────────────────────────

def save_improvement(
    resume_id: int, suggestions: List, rewritten_content: Dict
) -> int:
    with _get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO improvements (resume_id, suggestions, rewritten_content) VALUES (?, ?, ?)",
            (resume_id, json.dumps(suggestions), json.dumps(rewritten_content)),
        )
        return cur.lastrowid


def get_improvement_by_resume(resume_id: int) -> Optional[Dict[str, Any]]:
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM improvements WHERE resume_id = ? ORDER BY created_at DESC LIMIT 1",
            (resume_id,),
        ).fetchone()
    if not row:
        return None
    data = dict(row)
    for key in ("suggestions", "rewritten_content"):
        if data.get(key):
            data[key] = json.loads(data[key])
    return data
