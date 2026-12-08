
from pydantic import BaseModel, Field


class ApplicationEmail(BaseModel):
    recipient: str = ""
    subject: str = ""
    email_body: str = ""
    key_highlights: list[str] = Field(default_factory=list)
