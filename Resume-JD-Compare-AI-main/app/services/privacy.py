from pathlib import Path
import shutil

from app.db.sqlite import get_db_connection, init_db
from app.rag.master_store import MASTER_COLLECTION_NAME
from app.rag.vector_store import COLLECTION_NAME, get_qdrant_client


def delete_all_user_data(db_path: str | None = None) -> dict:
    """Clear SQLite tracker/analysis rows, Qdrant collections, and candidate JSON files."""
    init_db(db_path)

    conn = get_db_connection(db_path)
    try:
        apps_deleted = conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
        conn.execute("DELETE FROM status_history")
        conn.execute("DELETE FROM applications")
        conn.execute("DELETE FROM analyses")
        conn.commit()
    finally:
        conn.close()

    qdrant_cleared: list[str] = []
    qdrant_warning: str | None = None
    try:
        client = get_qdrant_client()
        for col_name in (COLLECTION_NAME, MASTER_COLLECTION_NAME):
            if client.collection_exists(col_name):
                client.delete_collection(col_name)
                qdrant_cleared.append(col_name)
    except Exception as exc:
        qdrant_warning = f"Qdrant collections could not be cleared: {exc}"

    candidates_dir = Path("data/candidates")
    files_removed = 0
    if candidates_dir.exists():
        for item in candidates_dir.glob("*.json"):
            item.unlink(missing_ok=True)
            files_removed += 1
        if not any(candidates_dir.iterdir()):
            shutil.rmtree(candidates_dir, ignore_errors=True)

    return {
        "applications_deleted": int(apps_deleted),
        "qdrant_collections_cleared": qdrant_cleared,
        "candidate_files_removed": files_removed,
        "qdrant_warning": qdrant_warning,
    }
