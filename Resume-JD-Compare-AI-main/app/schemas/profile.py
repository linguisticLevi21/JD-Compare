from typing import Literal

from pydantic import BaseModel, Field

DocType = Literal[
    "project_readme",
    "internship_note",
    "certificate",
    "achievement",
    "general",
]


class ProfileDocumentInfo(BaseModel):
    source_file: str
    doc_type: str = "general"
    chunk_count: int = 0


class ProfileDocumentListResponse(BaseModel):
    documents: list[ProfileDocumentInfo] = Field(default_factory=list)


class ProfileUploadResponse(BaseModel):
    success: bool = True
    uploaded: list[ProfileDocumentInfo] = Field(default_factory=list)


class ProfileDeleteResponse(BaseModel):
    success: bool = True
    deleted_file: str


class TailorRequest(BaseModel):
    jd_text: str = Field(min_length=1, max_length=25_000)


class BulletSource(BaseModel):
    file: str
    section: str
    snippet: str


class TailoredBullet(BaseModel):
    requirement: str
    text: str
    sources: list[BulletSource] = Field(default_factory=list)


class RequirementGap(BaseModel):
    requirement: str


class TailorResponse(BaseModel):
    bullets: list[TailoredBullet] = Field(default_factory=list)
    gaps: list[RequirementGap] = Field(default_factory=list)
