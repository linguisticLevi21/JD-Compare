import json

from pydantic import BaseModel, Field

from app.core.llm import get_llm_client, get_llm_model
from app.schemas.scam import SeverityLevel


class LLMScamFlag(BaseModel):
    rule: str
    severity: SeverityLevel
    quote: str
    explanation: str


class LLMScamCheckOutput(BaseModel):
    flags: list[LLMScamFlag] = Field(default_factory=list)


def run_llm_scam_check(jd_text: str) -> list[LLMScamFlag]:
    """Run an LLM pass for subtle scam/red-flag patterns with verbatim quote verification."""
    if not jd_text or not jd_text.strip():
        raise ValueError("Job description text (jd_text) cannot be empty.")

    client = get_llm_client()
    schema = LLMScamCheckOutput.model_json_schema()

    response = client.chat.completions.create(
        model=get_llm_model(),
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": f"""
You are a job-posting fraud and recruitment scam analyst.

Inspect the job description for red flags such as advance-fee requests, off-platform contact pressure, identity harvesting, unrealistic compensation, MLM/pyramid phrasing, fake urgency, or deceptive job claims.

Return valid JSON matching this schema:
{json.dumps(schema)}

STRICT RULES:
1. Only report genuine red flags supported by the text. If the job description looks legitimate, return {{"flags": []}}.
2. Every flag's "quote" MUST be copied verbatim (exact character-for-character substring) from the job description.
3. Keep "rule" short snake_case (e.g. "mlm_commission_only", "off_platform_payment").
4. Keep "explanation" concise (1 sentence).
""",
            },
            {
                "role": "user",
                "content": f"Analyze this job description for scam red flags:\n\n{jd_text}",
            },
        ],
    )

    content = response.choices[0].message.content
    if not content:
        return []

    parsed = LLMScamCheckOutput.model_validate(json.loads(content))

    # Drop any flag whose quote is not an exact verbatim substring of jd_text.
    return [
        flag
        for flag in parsed.flags
        if flag.quote and flag.quote in jd_text
    ]
