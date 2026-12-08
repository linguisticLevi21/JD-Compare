
from pydantic import BaseModel, Field, EmailStr
from fastapi import APIRouter, HTTPException

from backend.services.email_generator import generate_application_email

router = APIRouter(prefix="/email", tags=["Application Email"])


class EmailGenerationRequest(BaseModel):
    recipient: EmailStr
    candidate_profile: dict = Field(...)
    job_profile: dict = Field(...)
    matching_result: dict = Field(...)


@router.post("/generate")
def generate_email(request: EmailGenerationRequest):
    try:
        generated = generate_application_email(
            recipient=str(request.recipient),
            candidate_profile=request.candidate_profile,
            job_profile=request.job_profile,
            matching_result=request.matching_result,
        )

        email = generated["result"]
        usage = generated["usage"]

        return {
            "success": True,
            "application_email": email.model_dump(),
            "usage": usage,
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )
