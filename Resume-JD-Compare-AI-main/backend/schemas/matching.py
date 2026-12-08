
from pydantic import BaseModel, Field


class MatchingResult(BaseModel):
    match_score: int = Field(ge=0, le=100)

    matched_skills: list[str] = Field(default_factory=list)
    partially_matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)

    experience_analysis: str = ""
    education_analysis: str = ""

    strengths: list[str] = Field(default_factory=list)
    concerns: list[str] = Field(default_factory=list)

    overall_analysis: str = ""
    recommendation: str = ""
