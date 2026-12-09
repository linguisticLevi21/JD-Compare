from datetime import UTC, date, datetime, timedelta
import re
from uuid import uuid4

from app.db.sqlite import get_db_connection, init_db
from app.rag.master_store import search_master_profile

VALID_STATUSES: tuple[str, ...] = (
    "Saved",
    "Applied",
    "OA Pending",
    "OA Done",
    "Interview",
    "Offer",
    "Rejected",
)

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ApplicationNotFoundError(LookupError):
    """Raised when a requested application ID does not exist."""


def _now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def validate_status(status: str) -> str:
    """Validate status against the supported application lifecycle enum."""
    cleaned = (status or "").strip()
    if cleaned not in VALID_STATUSES:
        raise ValueError(
            f"Invalid status '{status}'. Must be one of: {', '.join(VALID_STATUSES)}."
        )
    return cleaned


def validate_iso_date(deadline: str | None) -> str | None:
    """Validate optional deadline as strict ISO date YYYY-MM-DD."""
    if deadline is None:
        return None
    cleaned = deadline.strip()
    if not cleaned:
        return None
    if not ISO_DATE_RE.match(cleaned):
        raise ValueError(
            f"Invalid deadline '{deadline}'. Expected ISO date format YYYY-MM-DD."
        )
    try:
        date.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError(
            f"Invalid deadline '{deadline}'. Expected valid calendar date YYYY-MM-DD."
        ) from exc
    return cleaned


def validate_optional_score(value: int | None, field_name: str) -> int | None:
    if value is None:
        return None
    if not 0 <= int(value) <= 100:
        raise ValueError(f"{field_name} must be between 0 and 100.")
    return int(value)


def _row_to_dict(row, history: list[dict] | None = None) -> dict:
    return {
        "id": row["id"],
        "company": row["company"],
        "role": row["role"],
        "jd_text": row["jd_text"],
        "match_score": row["match_score"],
        "scam_risk": row["scam_risk"],
        "deadline": row["deadline"],
        "status": row["status"],
        "notes": row["notes"],
        "source_url": row["source_url"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "history": history if history is not None else [],
    }


def _fetch_history(conn, application_id: str) -> list[dict]:
    rows = conn.execute(
        """
        SELECT id, application_id, from_status, to_status, changed_at
        FROM status_history
        WHERE application_id = ?
        ORDER BY id ASC
        """,
        (application_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def add_application(
    company: str,
    role: str,
    jd_text: str = "",
    match_score: int | None = None,
    scam_risk: int | None = None,
    deadline: str | None = None,
    status: str = "Saved",
    notes: str = "",
    source_url: str = "",
    db_path: str | None = None,
) -> dict:
    """Create a new tracked application and record its initial status history."""
    clean_company = (company or "").strip()
    clean_role = (role or "").strip()
    if not clean_company:
        raise ValueError("Company name is required.")
    if not clean_role:
        raise ValueError("Role title is required.")

    clean_status = validate_status(status)
    clean_deadline = validate_iso_date(deadline)
    clean_match = validate_optional_score(match_score, "match_score")
    clean_scam = validate_optional_score(scam_risk, "scam_risk")

    init_db(db_path)
    app_id = str(uuid4())
    now = _now_iso()

    conn = get_db_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO applications (
                id, company, role, jd_text, match_score, scam_risk,
                deadline, status, notes, source_url, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                app_id,
                clean_company,
                clean_role,
                jd_text or "",
                clean_match,
                clean_scam,
                clean_deadline,
                clean_status,
                notes or "",
                source_url or "",
                now,
                now,
            ),
        )
        conn.execute(
            """
            INSERT INTO status_history (application_id, from_status, to_status, changed_at)
            VALUES (?, ?, ?, ?)
            """,
            (app_id, None, clean_status, now),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM applications WHERE id = ?",
            (app_id,),
        ).fetchone()
        history = _fetch_history(conn, app_id)
        return _row_to_dict(row, history)
    finally:
        conn.close()


def get_application(application_id: str, db_path: str | None = None) -> dict:
    """Fetch one application along with its status history."""
    init_db(db_path)
    conn = get_db_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM applications WHERE id = ?",
            (application_id,),
        ).fetchone()
        if row is None:
            raise ApplicationNotFoundError(
                f"Application '{application_id}' not found."
            )
        history = _fetch_history(conn, application_id)
        return _row_to_dict(row, history)
    finally:
        conn.close()


def update_status(
    application_id: str,
    new_status: str,
    db_path: str | None = None,
) -> dict:
    """Transition an application's status and append a status_history entry."""
    clean_status = validate_status(new_status)
    init_db(db_path)

    conn = get_db_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM applications WHERE id = ?",
            (application_id,),
        ).fetchone()
        if row is None:
            raise ApplicationNotFoundError(
                f"Application '{application_id}' not found."
            )

        old_status = row["status"]
        now = _now_iso()

        if old_status != clean_status:
            conn.execute(
                """
                UPDATE applications
                SET status = ?, updated_at = ?
                WHERE id = ?
                """,
                (clean_status, now, application_id),
            )
            conn.execute(
                """
                INSERT INTO status_history (application_id, from_status, to_status, changed_at)
                VALUES (?, ?, ?, ?)
                """,
                (application_id, old_status, clean_status, now),
            )
            conn.commit()

        updated_row = conn.execute(
            "SELECT * FROM applications WHERE id = ?",
            (application_id,),
        ).fetchone()
        history = _fetch_history(conn, application_id)
        return _row_to_dict(updated_row, history)
    finally:
        conn.close()


def update_application(
    application_id: str,
    fields: dict,
    db_path: str | None = None,
) -> dict:
    """Update an application's status (recording history) and/or metadata fields."""
    init_db(db_path)
    payload = dict(fields)

    if "status" in payload and payload["status"] is not None:
        update_status(application_id, payload.pop("status"), db_path=db_path)
    else:
        payload.pop("status", None)

    updates: dict = {}
    if "company" in payload and payload["company"] is not None:
        cleaned = payload["company"].strip()
        if not cleaned:
            raise ValueError("Company name cannot be empty.")
        updates["company"] = cleaned
    if "role" in payload and payload["role"] is not None:
        cleaned = payload["role"].strip()
        if not cleaned:
            raise ValueError("Role title cannot be empty.")
        updates["role"] = cleaned
    if "jd_text" in payload and payload["jd_text"] is not None:
        updates["jd_text"] = payload["jd_text"]
    if "match_score" in payload:
        updates["match_score"] = validate_optional_score(
            payload["match_score"], "match_score"
        )
    if "scam_risk" in payload:
        updates["scam_risk"] = validate_optional_score(
            payload["scam_risk"], "scam_risk"
        )
    if "deadline" in payload:
        updates["deadline"] = validate_iso_date(payload["deadline"])
    if "notes" in payload and payload["notes"] is not None:
        updates["notes"] = payload["notes"]
    if "source_url" in payload and payload["source_url"] is not None:
        updates["source_url"] = payload["source_url"]

    if updates:
        updates["updated_at"] = _now_iso()
        conn = get_db_connection(db_path)
        try:
            exists = conn.execute(
                "SELECT 1 FROM applications WHERE id = ?",
                (application_id,),
            ).fetchone()
            if exists is None:
                raise ApplicationNotFoundError(
                    f"Application '{application_id}' not found."
                )
            set_clause = ", ".join(f"{col} = ?" for col in updates)
            params = list(updates.values()) + [application_id]
            conn.execute(
                f"UPDATE applications SET {set_clause} WHERE id = ?",
                params,
            )
            conn.commit()
        finally:
            conn.close()

    return get_application(application_id, db_path=db_path)


def list_applications(
    status: str | None = None,
    company: str | None = None,
    db_path: str | None = None,
) -> list[dict]:
    """List applications optionally filtered by status and/or company substring."""
    init_db(db_path)
    clauses: list[str] = []
    params: list[str] = []

    if status is not None and status.strip():
        clauses.append("status = ?")
        params.append(validate_status(status))

    if company is not None and company.strip():
        clauses.append("LOWER(company) LIKE ?")
        params.append(f"%{company.strip().lower()}%")

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    conn = get_db_connection(db_path)
    try:
        rows = conn.execute(
            f"""
            SELECT * FROM applications
            {where_sql}
            ORDER BY updated_at DESC, created_at DESC
            """,
            params,
        ).fetchall()
        return [
            _row_to_dict(row, _fetch_history(conn, row["id"]))
            for row in rows
        ]
    finally:
        conn.close()


def list_upcoming_deadlines(
    days: int = 7,
    include_overdue: bool = True,
    db_path: str | None = None,
) -> list[dict]:
    """Return active applications with deadlines within `days` (and optional overdue items)."""
    if days < 0:
        raise ValueError("days must be a non-negative integer.")

    init_db(db_path)
    today = date.today()
    cutoff = (today + timedelta(days=days)).isoformat()
    today_iso = today.isoformat()

    lower_bound_sql = "" if include_overdue else "AND deadline >= ?"
    params: list[str] = [cutoff]
    if not include_overdue:
        params.append(today_iso)

    conn = get_db_connection(db_path)
    try:
        rows = conn.execute(
            f"""
            SELECT * FROM applications
            WHERE deadline IS NOT NULL
              AND deadline != ''
              AND status NOT IN ('Offer', 'Rejected')
              AND deadline <= ?
              {lower_bound_sql}
            ORDER BY deadline ASC
            """,
            params,
        ).fetchall()

        results: list[dict] = []
        for row in rows:
            deadline_date = date.fromisoformat(row["deadline"])
            delta_days = (deadline_date - today).days
            item = _row_to_dict(row, _fetch_history(conn, row["id"]))
            item["days_remaining"] = delta_days
            item["is_overdue"] = delta_days < 0
            results.append(item)
        return results
    finally:
        conn.close()


def delete_application(application_id: str, db_path: str | None = None) -> str:
    """Delete an application (and cascade its status history)."""
    init_db(db_path)
    conn = get_db_connection(db_path)
    try:
        cursor = conn.execute(
            "DELETE FROM applications WHERE id = ?",
            (application_id,),
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise ApplicationNotFoundError(
                f"Application '{application_id}' not found."
            )
        return application_id
    finally:
        conn.close()


def get_company_brief(
    company: str,
    top_k: int = 3,
    db_path: str | None = None,
) -> dict:
    """Combine SQL tracker rows for a company with top RAG chunks from master_profile."""
    clean_company = (company or "").strip()
    if not clean_company:
        raise ValueError("company name is required.")
    if not 1 <= top_k <= 10:
        raise ValueError("top_k must be between 1 and 10.")

    matched_apps = list_applications(company=clean_company, db_path=db_path)
    qdrant_warning: str | None = None
    try:
        rag_chunks = search_master_profile(query=clean_company, limit=top_k)
    except Exception:
        rag_chunks = []
        qdrant_warning = "Vector store unavailable; showing SQL tracker data only."

    applications_summary = [
        {
            "id": app["id"],
            "company": app["company"],
            "role": app["role"],
            "status": app["status"],
            "deadline": app["deadline"],
            "match_score": app["match_score"],
            "scam_risk": app["scam_risk"],
            "notes": app["notes"],
            "updated_at": app["updated_at"],
        }
        for app in matched_apps
    ]

    citations = [
        {
            "file": chunk["source_file"],
            "section": chunk["section"],
            "score": round(float(chunk["score"]), 4),
            "snippet": chunk["content"],
        }
        for chunk in rag_chunks
    ]

    result = {
        "company": clean_company,
        "applications": applications_summary,
        "master_profile_evidence": citations,
    }
    if qdrant_warning:
        result["qdrant_warning"] = qdrant_warning
    return result
