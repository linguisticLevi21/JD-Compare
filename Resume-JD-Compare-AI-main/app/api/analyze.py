from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.schemas.api import AnalyzeResponse, ErrorResponse
from app.services.analyzer import (
    MAX_RESUME_SIZE_BYTES,
    ResumeTooLargeError,
    WorkflowExecutionError,
    analyze_resume_upload,
)

router = APIRouter(tags=["Analysis"])


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    responses={
        400: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def analyze_resume_endpoint(
    resume: UploadFile = File(...),
    jd_text: str = Form(...),
) -> AnalyzeResponse:
    """Analyze an uploaded PDF/DOCX resume against a job description."""
    file_bytes = await resume.read(MAX_RESUME_SIZE_BYTES + 1)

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
        raise HTTPException(status_code=500, detail=str(exc)) from exc
