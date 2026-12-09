import json

from app.core.llm import get_llm_client, get_llm_model
from app.schemas.job import JobProfile
from app.services.usage_tracker import get_usage_metrics


def analyze_job_description(job_text: str) -> dict:
    client = get_llm_client()

    if not job_text.strip():
        raise ValueError("Job description cannot be empty.")

    schema = JobProfile.model_json_schema()

    response = client.chat.completions.create(
        model=get_llm_model(),
        messages=[
            {
                "role": "system",
                "content": f"""
You are an expert job description analyzer.

Extract structured information from the job description.

Return JSON matching this schema:
{json.dumps(schema)}

RULES:
- Extract required skills separately from preferred skills.
- Extract responsibilities clearly.
- Extract experience and education requirements accurately.
- Never invent requirements not present in the job description.
- Use empty strings when fields are not mentioned.
- Use empty arrays when lists are not mentioned.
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
