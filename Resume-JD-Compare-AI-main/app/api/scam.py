from fastapi import APIRouter, Depends, HTTPException
from openai import APITimeoutError

from app.core.config import get_settings
from app.core.rate_limit import enforce_llm_rate_limit
from app.schemas.api import ErrorResponse
from app.schemas.scam import ScamCheckRequest, ScamCheckResponse
from app.services.scam import analyze_scam_jd

router = APIRouter(tags=["Scam Check"])


@router.post(
    "/scam-check",
    response_model=ScamCheckResponse,
    dependencies=[Depends(enforce_llm_rate_limit)],
    responses={
        400: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def scam_check_endpoint(request: ScamCheckRequest) -> ScamCheckResponse:
    """Analyze a job description for recruitment scam indicators."""
    max_len = get_settings().MAX_JD_TEXT_LENGTH
    if len(request.jd_text) > max_len:
        raise HTTPException(
            status_code=400,
            detail=f"Job description exceeds maximum length of {max_len:,} characters.",
        )

    try:
        return analyze_scam_jd(request.jd_text)
    except (APITimeoutError, TimeoutError) as exc:
        raise HTTPException(
            status_code=504,
            detail="The AI provider timed out while checking this job description. Please try again.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
