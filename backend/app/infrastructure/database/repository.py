"""
Repository pattern — all persistence in one place.

Why a repository instead of inline SQL:
  • Testable: swap in an in-memory store without touching business logic
  • Single responsibility: agents / services never touch the DB directly
  • Future-proof: replace SQLite with Postgres by changing only this file

Usage (via DI):
    repo = get_repository()        # FastAPI Depends
    resume_id = repo.save_analysis(result)
    record    = repo.get_analysis(resume_id)
"""
import json
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Generator, Optional

from app.core.exceptions import DatabaseError
from app.core.logging import get_logger
from app.pipeline.models import PipelineResult

logger = get_logger(__name__)


# ── Connection helper ─────────────────────────────────────────────────────────

@contextmanager
def _connect(db_path: str) -> Generator[sqlite3.Connection, None, None]:
    """
    Yield a configured SQLite connection and auto-commit / rollback.
    WAL mode is set once per connection for concurrent reads.
    """
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ── Schema ────────────────────────────────────────────────────────────────────

_SCHEMA = """
CREATE TABLE IF NOT EXISTS resumes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    file_name   TEXT    NOT NULL,
    file_path   TEXT,
    parsed_json TEXT    NOT NULL,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS ats_results (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    resume_id   INTEGER NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
    score       REAL    NOT NULL,
    grade       TEXT    NOT NULL,
    breakdown   TEXT    NOT NULL,
    strengths   TEXT    NOT NULL DEFAULT '[]',
    weaknesses  TEXT    NOT NULL DEFAULT '[]',
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS improvements (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    resume_id           INTEGER NOT NULL REFERENCES resumes(id) ON DELETE CASCADE,
    suggestions         TEXT    NOT NULL DEFAULT '[]',
    rewritten_content   TEXT    NOT NULL DEFAULT '{}',
    jd_analysis         TEXT    NOT NULL DEFAULT '{}',
    gap_analysis        TEXT    NOT NULL DEFAULT '{}',
    created_at          TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_ats_resume_id    ON ats_results(resume_id);
CREATE INDEX IF NOT EXISTS idx_impr_resume_id   ON improvements(resume_id);
"""


def init_db(db_path: str) -> None:
    """Create tables if they don't exist. Safe to call on every startup."""
    try:
        with _connect(db_path) as conn:
            conn.executescript(_SCHEMA)
        logger.info(f"Database ready: {db_path}")
    except Exception as exc:
        raise DatabaseError(f"Schema init failed: {exc}") from exc


# ── Repository ────────────────────────────────────────────────────────────────

class AnalysisRepository:
    """
    Persists and retrieves pipeline results.

    All methods raise DatabaseError on failure — callers can decide
    whether that's fatal or merely logged.
    """

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path

    # ── Write ─────────────────────────────────────────────────────────────────

    def save_analysis(
        self,
        result: PipelineResult,
        file_name: str,
        file_path: str,
    ) -> int:
        """
        Persist a complete pipeline result.
        Returns the auto-generated resume_id.
        """
        try:
            with _connect(self._db_path) as conn:
                # 1. Resume record
                parsed_dict = {}
                if hasattr(result, "parsed_resume"):   # optional attribute
                    parsed_dict = {}  # we don't persist raw text for space reasons
                cur = conn.execute(
                    "INSERT INTO resumes (file_name, file_path, parsed_json) VALUES (?,?,?)",
                    (file_name, file_path, "{}"),
                )
                resume_id = cur.lastrowid

                # 2. ATS result
                s = result.ats_score
                conn.execute(
                    """INSERT INTO ats_results
                       (resume_id, score, grade, breakdown, strengths, weaknesses)
                       VALUES (?,?,?,?,?,?)""",
                    (
                        resume_id,
                        s.overall_score,
                        s.grade,
                        json.dumps(s.breakdown.model_dump()),
                        json.dumps(s.strengths),
                        json.dumps(s.weaknesses),
                    ),
                )

                # 3. Improvement + gap/jd data
                conn.execute(
                    """INSERT INTO improvements
                       (resume_id, suggestions, rewritten_content, jd_analysis, gap_analysis)
                       VALUES (?,?,?,?,?)""",
                    (
                        resume_id,
                        json.dumps([s.model_dump() for s in result.improvement.suggestions]),
                        "{}",
                        json.dumps(result.jd_analysis.model_dump()  if result.jd_analysis  else {}),
                        json.dumps(result.gap_analysis.model_dump() if result.gap_analysis else {}),
                    ),
                )

            logger.debug(f"Saved analysis: resume_id={resume_id}")
            return resume_id

        except DatabaseError:
            raise
        except Exception as exc:
            raise DatabaseError(f"save_analysis failed: {exc}") from exc

    # ── Read ──────────────────────────────────────────────────────────────────

    def get_ats_result(self, resume_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve the latest ATS result for a resume."""
        try:
            with _connect(self._db_path) as conn:
                row = conn.execute(
                    """SELECT * FROM ats_results
                       WHERE resume_id = ?
                       ORDER BY created_at DESC LIMIT 1""",
                    (resume_id,),
                ).fetchone()
            if not row:
                return None
            return {
                "id":         row["id"],
                "resume_id":  row["resume_id"],
                "score":      row["score"],
                "grade":      row["grade"],
                "breakdown":  json.loads(row["breakdown"]),
                "strengths":  json.loads(row["strengths"]),
                "weaknesses": json.loads(row["weaknesses"]),
                "created_at": row["created_at"],
            }
        except Exception as exc:
            raise DatabaseError(f"get_ats_result failed: {exc}") from exc

    def get_improvement(self, resume_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve the latest improvement record for a resume."""
        try:
            with _connect(self._db_path) as conn:
                row = conn.execute(
                    """SELECT * FROM improvements
                       WHERE resume_id = ?
                       ORDER BY created_at DESC LIMIT 1""",
                    (resume_id,),
                ).fetchone()
            if not row:
                return None
            return {
                "id":               row["id"],
                "resume_id":        row["resume_id"],
                "suggestions":      json.loads(row["suggestions"]),
                "jd_analysis":      json.loads(row["jd_analysis"]),
                "gap_analysis":     json.loads(row["gap_analysis"]),
                "created_at":       row["created_at"],
            }
        except Exception as exc:
            raise DatabaseError(f"get_improvement failed: {exc}") from exc
