
from pydantic import BaseModel, Field, field_validator


class ResumeSuggestions(BaseModel):

    summary_suggestion: str = ""

    skills_to_highlight: list[str] = Field(default_factory=list)

    experience_improvements: list[str] = Field(default_factory=list)

    project_suggestions: list[str] = Field(default_factory=list)

    missing_requirements: list[str] = Field(default_factory=list)

    general_recommendations: list[str] = Field(default_factory=list)

    important_note: str = ""

    @field_validator(
        "skills_to_highlight",
        "experience_improvements",
        "project_suggestions",
        "missing_requirements",
        "general_recommendations",
        mode="before",
    )
    @classmethod
    def normalize_list(cls, value):

        if value is None:
            return []

        if isinstance(value, str):
            return [value] if value.strip() else []

        if not isinstance(value, list):
            return []

        normalized = []

        for item in value:

            if isinstance(item, str):
                if item.strip():
                    normalized.append(item.strip())

            elif isinstance(item, list):
                normalized.extend(
                    str(subitem).strip()
                    for subitem in item
                    if subitem is not None and str(subitem).strip()
                )

            elif isinstance(item, dict):
                # Extract readable text rather than displaying
                # a Python dictionary representation.
                text = (
                    item.get("suggestion")
                    or item.get("description")
                    or item.get("text")
                    or item.get("name")
                )

                if text:
                    normalized.append(str(text).strip())

        return normalized
