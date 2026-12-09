import os
import tempfile

from app.core.config import get_settings
from app.services.resume_parser import parse_resume
from app.workflows.graph import run_resume_pilot

MAX_RESUME_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB
SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


class ResumeTooLargeError(ValueError):
    """Raised when an uploaded resume exceeds the allowed file size."""


class WorkflowExecutionError(RuntimeError):
    """Raised when the analysis workflow terminates with errors."""


def analyze_resume_upload(
    file_bytes: bytes,
    filename: str | None,
    jd_text: str,
) -> dict:
    """Validate an uploaded resume + JD, parse text, and run the analysis workflow."""
    settings = get_settings()

    if not filename:
        raise ValueError("Resume filename is required.")

    extension = os.path.splitext(filename)[1].lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Only PDF and DOCX files are supported.")

    if not file_bytes:
        raise ValueError("Uploaded resume file is empty.")

    if len(file_bytes) > settings.max_upload_bytes:
        raise ResumeTooLargeError(
            f"Resume file must be smaller than {settings.MAX_UPLOAD_MB} MB."
        )

    if not jd_text or not jd_text.strip():
        raise ValueError("Job description text (jd_text) cannot be empty.")

    if len(jd_text) > settings.MAX_JD_TEXT_LENGTH:
        raise ValueError(
            f"Job description exceeds maximum length of {settings.MAX_JD_TEXT_LENGTH:,} characters."
        )

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=extension) as temp_file:
            temp_file.write(file_bytes)
            temp_path = temp_file.name

        resume_text = parse_resume(temp_path)
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

    workflow_result = run_resume_pilot(
        resume_text=resume_text,
        job_description=jd_text.strip(),
    )

    if workflow_result.get("errors"):
        raise WorkflowExecutionError("; ".join(workflow_result["errors"]))

    return {
        "success": True,
        "candidate_id": workflow_result.get("candidate_id"),
        "candidate": workflow_result.get("candidate_profile"),
        "job": workflow_result.get("job_profile"),
        "matching": workflow_result.get("matching_result"),
        "suggestions": workflow_result.get("suggestions"),
        "resume_evidence": workflow_result.get("resume_evidence", {}),
        "metrics": workflow_result.get("metrics", {}),
    }
