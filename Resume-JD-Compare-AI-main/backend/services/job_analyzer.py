
import json
import os

from dotenv import load_dotenv
from groq import Groq

from backend.schemas.job import JobProfile
from backend.services.usage_tracker import get_usage_metrics

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = os.getenv("GROQ_MODEL")


def analyze_job_description(job_text: str) -> dict:
    if not os.getenv("GROQ_API_KEY"):
        raise ValueError("GROQ_API_KEY is missing from .env")

    if not job_text.strip():
        raise ValueError("Job description cannot be empty.")

    schema = JobProfile.model_json_schema()

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": f"""
You are an expert job description analyzer.

Extract structured information from the job description.

Return JSON matching this schema:
{json.dumps(schema)}

RULES:
- Extract the job title and company if available.
- Identify required skills separately from preferred skills.
- Extract responsibilities and qualifications.
- Extract experience and education requirements.
- Do not invent missing information.
- Use empty strings for missing text fields.
- Use empty arrays for missing lists.
- Do not confuse responsibilities with skills.
- Preserve the meaning of the original job posting.
"""
            },
            {
                "role": "user",
                "content": f"Analyze this job description:\n\n{job_text}"
            }
        ],
        response_format={"type": "json_object"},
        temperature=0
    )

    result = response.choices[0].message.content

    if not result:
        raise ValueError("Job analysis returned an empty response.")

    job_data = json.loads(result)
    job = JobProfile.model_validate(job_data)

    return {
        "profile": job,
        "usage": get_usage_metrics(response),
    }
