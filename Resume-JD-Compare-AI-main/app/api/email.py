from fastapi import APIRouter, HTTPException

from app.schemas.api import EmailRequest, EmailResponse, ErrorResponse
from app.services.email_generator import generate_application_email

router = APIRouter(tags=["Email"])


@router.post(
    "/email",
    response_model=EmailResponse,
    responses={
        400: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
def generate_email_endpoint(request: EmailRequest) -> EmailResponse:
    """Generate a personalized job application email draft."""
    try:
        generated = generate_application_email(
            recipient=str(request.recipient),
            candidate_profile=request.candidate_profile,
            job_profile=request.job_profile,
            matching_result=request.matching_result,
        )
        return EmailResponse(
            success=True,
            application_email=generated["result"],
            usage=generated["usage"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
