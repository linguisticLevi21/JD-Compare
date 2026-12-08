
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.workflows.graph import run_resume_pilot


router = APIRouter(prefix="/workflow", tags=["ResumePilot Workflow"])


class WorkflowRequest(BaseModel):
    resume_text: str = Field(min_length=1, max_length=20_000)
    job_description: str = Field(min_length=1, max_length=15_000)


@router.post("/analyze")
def analyze_with_workflow(request: WorkflowRequest):
    try:
        result = run_resume_pilot(
            resume_text=request.resume_text,
            job_description=request.job_description,
        )

        if result.get("errors"):
            raise HTTPException(
                status_code=500,
                detail=result["errors"],
            )

        return {
            "success": True,
            "candidate_profile": result.get("candidate_profile"),
            "job_profile": result.get("job_profile"),
            "matching_result": result.get("matching_result"),
            "suggestions": result.get("suggestions"),
            "resume_evidence": result.get("resume_evidence"),
            "metrics": result.get("metrics", {}),
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )
