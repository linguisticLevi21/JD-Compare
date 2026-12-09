from datetime import UTC, datetime
import json
import logging
from pathlib import Path
import sys
import time
from typing import Any, Callable

from mcp.server.fastmcp import FastMCP

from app.db.sqlite import init_db
from app.rag.master_store import search_master_profile as rag_search_master_profile
from app.rag.vector_store import close_vector_store
from app.services.email_generator import (
    draft_followup_email as service_draft_followup_email,
)
from app.services.profile import tailor_profile_to_jd
from app.services.scam import analyze_scam_jd
from app.services.tracker import (
    ApplicationNotFoundError,
    add_application as service_add_application,
    get_company_brief as service_get_company_brief,
    list_applications as service_list_applications,
    list_upcoming_deadlines as service_list_upcoming_deadlines,
    update_application as service_update_application,
)


def _configure_logger() -> logging.Logger:
    """Configure structured MCP tool logger writing only to stderr and a log file."""
    logger = logging.getLogger("prepops.mcp")
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False
    formatter = logging.Formatter("%(message)s")

    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setFormatter(formatter)
    logger.addHandler(stderr_handler)

    log_path = Path("data/mcp_server.log")
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError:
        # Keep running with stderr logging if file creation fails.
        pass

    return logger


logger = _configure_logger()
mcp = FastMCP("PrepOps")


def _summarize_args(args: dict[str, Any]) -> dict[str, Any]:
    summarized: dict[str, Any] = {}
    for key, value in args.items():
        if isinstance(value, str) and len(value) > 120:
            summarized[key] = f"{value[:120]}... ({len(value)} chars)"
        else:
            summarized[key] = value
    return summarized


def _execute_tool(
    tool_name: str,
    args: dict[str, Any],
    fn: Callable[[], dict[str, Any]],
) -> dict[str, Any]:
    """Execute a tool handler with latency tracking, structured logging, and safe errors."""
    start = time.perf_counter()
    ok = True
    error_message: str | None = None

    try:
        result = fn()
        return {"ok": True, **result}
    except (ValueError, ApplicationNotFoundError) as exc:
        ok = False
        error_message = str(exc)
        return {"ok": False, "error": error_message}
    except Exception as exc:
        ok = False
        error_message = f"Unexpected error in {tool_name}: {exc}"
        return {"ok": False, "error": error_message}
    finally:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        log_record = {
            "timestamp": datetime.now(UTC).isoformat(),
            "event": "mcp_tool_call",
            "tool": tool_name,
            "args": _summarize_args(args),
            "latency_ms": latency_ms,
            "ok": ok,
        }
        if error_message:
            log_record["error"] = error_message
        logger.info(json.dumps(log_record, default=str))


@mcp.tool()
def add_application(
    company: str,
    role: str,
    deadline: str | None = None,
    status: str = "Saved",
    notes: str = "",
) -> dict[str, Any]:
    """
    Add a job application to the SQLite application tracker.

    Args:
        company: Employer or company name (required).
        role: Job title or role name (required).
        deadline: Optional ISO calendar date (YYYY-MM-DD).
        status: One of Saved, Applied, OA Pending, OA Done, Interview, Offer, Rejected.
        notes: Optional notes about the application.
    """
    return _execute_tool(
        "add_application",
        {
            "company": company,
            "role": role,
            "deadline": deadline,
            "status": status,
            "notes": notes,
        },
        lambda: {
            "application": service_add_application(
                company=company,
                role=role,
                deadline=deadline,
                status=status,
                notes=notes,
            )
        },
    )


@mcp.tool()
def update_application_status(
    application_id: str,
    status: str,
    notes: str | None = None,
) -> dict[str, Any]:
    """
    Update an application's status (recording status_history) and optional notes.

    Args:
        application_id: UUID of the tracked application.
        status: New status (Saved, Applied, OA Pending, OA Done, Interview, Offer, Rejected).
        notes: Optional updated notes to save alongside the status change.
    """
    def _run() -> dict[str, Any]:
        if not (application_id or "").strip():
            raise ValueError("application_id is required.")
        payload: dict[str, Any] = {"status": status}
        if notes is not None:
            payload["notes"] = notes
        updated = service_update_application(application_id.strip(), payload)
        return {"application": updated}

    return _execute_tool(
        "update_application_status",
        {"application_id": application_id, "status": status, "notes": notes},
        _run,
    )


@mcp.tool()
def list_upcoming_deadlines(days: int = 7) -> dict[str, Any]:
    """
    List active applications with upcoming deadlines within `days` (including overdue items).

    Args:
        days: Number of days ahead to include (default 7, must be >= 0).
    """
    def _run() -> dict[str, Any]:
        deadlines = service_list_upcoming_deadlines(days=days, include_overdue=True)
        return {"days": days, "total": len(deadlines), "deadlines": deadlines}

    return _execute_tool(
        "list_upcoming_deadlines",
        {"days": days},
        _run,
    )


@mcp.tool()
def list_applications(
    status: str | None = None,
    company: str | None = None,
) -> dict[str, Any]:
    """
    List tracked applications optionally filtered by status and/or company name.

    Args:
        status: Optional exact status filter.
        company: Optional case-insensitive company name substring filter.
    """
    def _run() -> dict[str, Any]:
        items = service_list_applications(status=status, company=company)
        return {"total": len(items), "applications": items}

    return _execute_tool(
        "list_applications",
        {"status": status, "company": company},
        _run,
    )


@mcp.tool()
def check_jd_scam(jd_text: str) -> dict[str, Any]:
    """
    Analyze a job description for scam indicators using deterministic rules and LLM checks.

    Args:
        jd_text: Full text of the job description to inspect.
    """
    def _run() -> dict[str, Any]:
        if not (jd_text or "").strip():
            raise ValueError("jd_text cannot be empty.")
        result = analyze_scam_jd(jd_text)
        return result.model_dump()

    return _execute_tool(
        "check_jd_scam",
        {"jd_text": jd_text},
        _run,
    )


@mcp.tool()
def search_master_profile(query: str, top_k: int = 3) -> dict[str, Any]:
    """
    Search the user's Master Profile documents in Qdrant and return cited snippets.

    Args:
        query: Skill, technology, or topic to search for.
        top_k: Number of top matching chunks to return (1-20, default 3).
    """
    def _run() -> dict[str, Any]:
        if not (query or "").strip():
            raise ValueError("query cannot be empty.")
        if not 1 <= top_k <= 20:
            raise ValueError("top_k must be between 1 and 20.")
        hits = rag_search_master_profile(query=query.strip(), limit=top_k)
        citations = [
            {
                "file": hit["source_file"],
                "section": hit["section"],
                "chunk_index": hit["chunk_index"],
                "doc_type": hit["doc_type"],
                "score": round(float(hit["score"]), 4),
                "snippet": hit["content"],
            }
            for hit in hits
        ]
        return {"query": query.strip(), "total": len(citations), "results": citations}

    return _execute_tool(
        "search_master_profile",
        {"query": query, "top_k": top_k},
        _run,
    )


@mcp.tool()
def tailor_bullets(jd_text: str) -> dict[str, Any]:
    """
    Extract JD requirements and generate grounded, source-cited resume bullets from Master Profile.

    Args:
        jd_text: Target job description text.
    """
    def _run() -> dict[str, Any]:
        if not (jd_text or "").strip():
            raise ValueError("jd_text cannot be empty.")
        return tailor_profile_to_jd(jd_text).model_dump()

    return _execute_tool(
        "tailor_bullets",
        {"jd_text": jd_text},
        _run,
    )


@mcp.tool()
def draft_followup_email(application_id: str) -> dict[str, Any]:
    """
    Draft a short polite follow-up email for a tracked application using its stored context.

    Args:
        application_id: UUID of the tracked application.
    """
    return _execute_tool(
        "draft_followup_email",
        {"application_id": application_id},
        lambda: service_draft_followup_email(application_id),
    )


@mcp.tool()
def get_company_brief(company: str) -> dict[str, Any]:
    """
    Return a company briefing combining SQLite tracker rows, saved notes, and Master Profile RAG citations.

    Args:
        company: Company name to look up.
    """
    return _execute_tool(
        "get_company_brief",
        {"company": company},
        lambda: service_get_company_brief(company),
    )


if __name__ == "__main__":
    try:
        init_db()
        mcp.run(transport="stdio")
    finally:
        close_vector_store()
