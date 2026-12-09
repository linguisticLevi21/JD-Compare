from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.core.config import get_settings
from app.core.rate_limit import enforce_llm_rate_limit
from app.schemas.api import AnalyzeResponse, ErrorResponse
from app.services.analyzer import (
    ResumeTooLargeError,
    WorkflowExecutionError,
    analyze_resume_upload,
)

router = APIRouter(tags=["Analysis"])


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    dependencies=[Depends(enforce_llm_rate_limit)],
    responses={
        400: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def analyze_resume_endpoint(
    resume: UploadFile = File(...),
    jd_text: str = Form(...),
) -> AnalyzeResponse:
    """Analyze an uploaded PDF/DOCX resume against a job description."""
    max_bytes = get_settings().max_upload_bytes
    file_bytes = await resume.read(max_bytes + 1)

    try:
        result = analyze_resume_upload(
            file_bytes=file_bytes,
            filename=resume.filename,
            jd_text=jd_text,
        )
        return AnalyzeResponse.model_validate(result)
    except ResumeTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except WorkflowExecutionError as exc:
        msg = str(exc)
        lowered = msg.lower()
        if "timed out" in lowered or "timeout" in lowered:
            raise HTTPException(
                status_code=504,
                detail="The AI provider timed out while analyzing your resume. Please retry in a moment.",
            ) from exc
        if "qdrant" in lowered or "resume indexing failed" in lowered or "evidence retrieval failed" in lowered:
            raise HTTPException(
                status_code=503,
                detail="Vector database (Qdrant) is currently unavailable. SQL tracker features remain operational.",
            ) from exc
        raise HTTPException(status_code=500, detail=msg) from exc
