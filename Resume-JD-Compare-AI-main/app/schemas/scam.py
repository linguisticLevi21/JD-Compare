from typing import Any, Literal

from pydantic import BaseModel, Field


SeverityLevel = Literal["low", "medium", "high"]
ScamVerdict = Literal["Looks OK", "Be careful", "Likely scam"]
FlagSource = Literal["rule", "llm"]


class ScamCheckRequest(BaseModel):
    jd_text: str = Field(min_length=1, max_length=25_000)


class ScamFlag(BaseModel):
    rule: str
    severity: SeverityLevel
    quote: str
    explanation: str
    source: FlagSource


class ScamCheckResponse(BaseModel):
    risk_score: int = Field(ge=0, le=100)
    verdict: ScamVerdict
    flags: list[ScamFlag] = Field(default_factory=list)
    breakdown: dict[str, Any] = Field(default_factory=dict)
