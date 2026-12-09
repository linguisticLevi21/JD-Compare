from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from openai import APITimeoutError

from app.core.config import get_settings
from app.core.rate_limit import enforce_llm_rate_limit
from app.schemas.api import ErrorResponse
from app.schemas.profile import (
    DocType,
    ProfileDeleteResponse,
    ProfileDocumentListResponse,
    ProfileUploadResponse,
    TailorRequest,
    TailorResponse,
)
from app.services.profile import (
    get_master_documents,
    ingest_master_documents,
    remove_master_document,
    tailor_profile_to_jd,
)

router = APIRouter(prefix="/profile", tags=["Master Profile"])


@router.post(
    "/documents",
    response_model=ProfileUploadResponse,
    responses={
        400: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
async def upload_profile_documents(
    files: list[UploadFile] = File(...),
    doc_type: DocType = Form("project_readme"),
) -> ProfileUploadResponse:
    """Upload one or more PDF/MD/TXT/DOCX files into the master_profile collection."""
    max_bytes = get_settings().max_upload_bytes
    file_payloads: list[tuple[str, bytes]] = []
    for upload in files:
        content = await upload.read(max_bytes + 1)
        file_payloads.append((upload.filename or "", content))

    try:
        uploaded = ingest_master_documents(file_payloads, doc_type=doc_type)
        return ProfileUploadResponse(success=True, uploaded=uploaded)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Vector database (Qdrant) is currently unavailable: {exc}",
        ) from exc


@router.get(
    "/documents",
    response_model=ProfileDocumentListResponse,
    responses={503: {"model": ErrorResponse}},
)
def list_profile_documents_endpoint() -> ProfileDocumentListResponse:
    """List all uploaded documents currently indexed in master_profile."""
    try:
        return get_master_documents()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Vector database (Qdrant) is currently unavailable: {exc}",
        ) from exc


@router.delete(
    "/documents/{file_name}",
    response_model=ProfileDeleteResponse,
    responses={400: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
)
def delete_profile_document_endpoint(file_name: str) -> ProfileDeleteResponse:
    """Delete all indexed chunks belonging to file_name from master_profile."""
    try:
        deleted = remove_master_document(file_name)
        return ProfileDeleteResponse(success=True, deleted_file=deleted)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Vector database (Qdrant) is currently unavailable: {exc}",
        ) from exc


@router.post(
    "/tailor",
    response_model=TailorResponse,
    dependencies=[Depends(enforce_llm_rate_limit)],
    responses={
        400: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def tailor_profile_endpoint(request: TailorRequest) -> TailorResponse:
    """Tailor grounded resume bullets to a JD from master_profile evidence."""
    max_len = get_settings().MAX_JD_TEXT_LENGTH
    if len(request.jd_text) > max_len:
        raise HTTPException(
            status_code=400,
            detail=f"Job description exceeds maximum length of {max_len:,} characters.",
        )

    try:
        return tailor_profile_to_jd(request.jd_text)
    except (APITimeoutError, TimeoutError) as exc:
        raise HTTPException(
            status_code=504,
            detail="The AI provider timed out while tailoring bullets. Please try again.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        if "qdrant" in str(exc).lower() or "connection" in str(exc).lower():
            raise HTTPException(
                status_code=503,
                detail="Vector database (Qdrant) is currently unavailable. SQL tracker features remain operational.",
            ) from exc
        raise HTTPException(status_code=500, detail=str(exc)) from exc
