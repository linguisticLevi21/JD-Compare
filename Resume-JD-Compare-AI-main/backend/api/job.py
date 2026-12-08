
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.services.job_analyzer import analyze_job_description

router = APIRouter(prefix="/job", tags=["Job Analysis"])


class JobAnalysisRequest(BaseModel):
    job_description: str


@router.post("/analyze")
async def analyze_job(request: JobAnalysisRequest):
    try:
        analysis = analyze_job_description(request.job_description)

        job_profile = analysis["profile"]
        usage = analysis["usage"]

        return {
            "success": True,
            "job_profile": job_profile.model_dump(),
            "usage": usage,
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))
