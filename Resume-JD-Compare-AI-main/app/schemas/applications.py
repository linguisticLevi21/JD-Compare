from typing import Literal

from pydantic import BaseModel, Field

ApplicationStatus = Literal[
    "Saved",
    "Applied",
    "OA Pending",
    "OA Done",
    "Interview",
    "Offer",
    "Rejected",
]


class StatusHistoryEntry(BaseModel):
    id: int
    application_id: str
    from_status: str | None = None
    to_status: ApplicationStatus
    changed_at: str


class ApplicationCreateRequest(BaseModel):
    company: str = Field(min_length=1, max_length=200)
    role: str = Field(min_length=1, max_length=200)
    jd_text: str = ""
    match_score: int | None = Field(default=None, ge=0, le=100)
    scam_risk: int | None = Field(default=None, ge=0, le=100)
    deadline: str | None = None
    status: str = "Saved"
    notes: str = ""
    source_url: str = ""


class ApplicationUpdateRequest(BaseModel):
    status: str | None = None
    company: str | None = None
    role: str | None = None
    jd_text: str | None = None
    match_score: int | None = Field(default=None, ge=0, le=100)
    scam_risk: int | None = Field(default=None, ge=0, le=100)
    deadline: str | None = None
    notes: str | None = None
    source_url: str | None = None


class ApplicationRecord(BaseModel):
    id: str
    company: str
    role: str
    jd_text: str = ""
    match_score: int | None = None
    scam_risk: int | None = None
    deadline: str | None = None
    status: ApplicationStatus
    notes: str = ""
    source_url: str = ""
    created_at: str
    updated_at: str
    history: list[StatusHistoryEntry] = Field(default_factory=list)


class DeadlineApplication(ApplicationRecord):
    days_remaining: int
    is_overdue: bool


class ApplicationListResponse(BaseModel):
    applications: list[ApplicationRecord] = Field(default_factory=list)


class DeadlinesListResponse(BaseModel):
    deadlines: list[DeadlineApplication] = Field(default_factory=list)


class ApplicationDeleteResponse(BaseModel):
    success: bool = True
    deleted_id: str
