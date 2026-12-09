import sqlite3
from pathlib import Path

from app.core.config import get_settings


def get_db_path(db_path: str | None = None) -> Path:
    """Resolve the SQLite database file path from settings."""
    return Path(db_path or get_settings().SQLITE_DB_PATH)


def get_db_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with row access by column name."""
    path = get_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str | None = None) -> Path:
    """Initialize SQLite schema on application startup."""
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
