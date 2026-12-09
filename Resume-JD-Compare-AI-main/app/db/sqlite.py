import sqlite3
from pathlib import Path

from app.core.config import get_settings


def get_db_path(db_path: str | None = None) -> Path:
    """Resolve the SQLite database file path from settings."""
    return Path(db_path or get_settings().SQLITE_DB_PATH)


def get_db_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys enabled and row access by column name."""
    path = get_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str | None = None) -> Path:
    """Initialize SQLite tables on application startup."""
    path = get_db_path(db_path)
    conn = get_db_connection(str(path))
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id TEXT PRIMARY KEY,
                candidate_id TEXT,
                job_title TEXT,
                match_score INTEGER,
                result_json TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS applications (
                id TEXT PRIMARY KEY,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                jd_text TEXT NOT NULL DEFAULT '',
                match_score INTEGER,
                scam_risk INTEGER,
                deadline TEXT,
                status TEXT NOT NULL DEFAULT 'Saved'
                    CHECK (
                        status IN (
                            'Saved',
                            'Applied',
                            'OA Pending',
                            'OA Done',
                            'Interview',
                            'Offer',
                            'Rejected'
                        )
                    ),
                notes TEXT NOT NULL DEFAULT '',
                source_url TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS status_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id TEXT NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
                from_status TEXT,
                to_status TEXT NOT NULL,
                changed_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()
    return path


def check_db_health(db_path: str | None = None) -> bool:
    """Verify the SQLite database is reachable."""
    conn = get_db_connection(db_path)
    try:
        conn.execute("SELECT 1").fetchone()
        return True
    finally:
        conn.close()
