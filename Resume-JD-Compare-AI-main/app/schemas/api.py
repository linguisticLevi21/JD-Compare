from typing import Any

from pydantic import BaseModel, EmailStr, Field

from app.schemas.email import ApplicationEmail
from app.schemas.job import JobProfile
from app.schemas.matching import MatchingResult
from app.schemas.resume import CandidateProfile
from app.schemas.suggestions import ResumeSuggestions


class ErrorResponse(BaseModel):
    error: str
    detail: str


class HealthResponse(BaseModel):
    status: str
    llm_model: str
    llm_base_url: str
    qdrant_mode: str
    qdrant_ready: bool
    sqlite_ready: bool


class AnalyzeResponse(BaseModel):
    success: bool = True
    candidate_id: str | None = None
    candidate: CandidateProfile
    job: JobProfile
    matching: MatchingResult
    suggestions: ResumeSuggestions
    resume_evidence: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)
    metrics: dict[str, Any] = Field(default_factory=dict)


class EmailRequest(BaseModel):
    recipient: EmailStr
    candidate_profile: dict[str, Any]
    job_profile: dict[str, Any]
    matching_result: dict[str, Any]


class EmailResponse(BaseModel):
    success: bool = True
    application_email: ApplicationEmail
    usage: dict[str, Any] = Field(default_factory=dict)
