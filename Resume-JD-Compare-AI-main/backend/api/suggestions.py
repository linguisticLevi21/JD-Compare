
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.schemas.resume import CandidateProfile
from backend.schemas.job import JobProfile
from backend.schemas.matching import MatchingResult

from backend.services.suggestion_generator import (
    generate_resume_suggestions
)

router = APIRouter(
    prefix="/suggestions",
    tags=["Resume Suggestions"]
)


class SuggestionRequest(BaseModel):
    candidate_profile: CandidateProfile
    job_profile: JobProfile
    matching_result: MatchingResult


@router.post("/generate")
async def generate_suggestions(request: SuggestionRequest):
    try:
        generated = generate_resume_suggestions(
            request.candidate_profile,
            request.job_profile,
            request.matching_result
        )

        suggestions = generated["result"]
        usage = generated["usage"]

        return {
            "success": True,
            "suggestions": suggestions.model_dump(),
            "usage": usage,
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))
