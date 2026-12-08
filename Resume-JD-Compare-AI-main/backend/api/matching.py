
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.schemas.resume import CandidateProfile
from backend.schemas.job import JobProfile
from backend.services.matcher import match_resume_to_job

router = APIRouter(prefix="/matching", tags=["Resume Matching"])


class MatchingRequest(BaseModel):
    candidate_profile: CandidateProfile
    job_profile: JobProfile


@router.post("/analyze")
async def analyze_matching(request: MatchingRequest):
    try:
        matching = match_resume_to_job(
            request.candidate_profile,
            request.job_profile
        )

        result = matching["result"]
        usage = matching["usage"]

        return {
            "success": True,
            "matching_result": result.model_dump(),
            "usage": usage,
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))
