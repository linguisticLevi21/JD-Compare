
import json
import os

from dotenv import load_dotenv
from groq import Groq

from backend.schemas.resume import CandidateProfile
from backend.services.usage_tracker import get_usage_metrics

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = os.getenv("GROQ_MODEL")


def extract_candidate_profile(resume_text: str) -> dict:
    if not os.getenv("GROQ_API_KEY"):
        raise ValueError("GROQ_API_KEY is missing from .env")

    if not resume_text.strip():
        raise ValueError("Resume text cannot be empty.")

    schema = CandidateProfile.model_json_schema()

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": f"""
You are an expert resume parser.

Extract ALL available information from the supplied resume.

Return a valid JSON object matching this schema:
{json.dumps(schema)}

EXTRACTION RULES:

1. PERSONAL INFORMATION
Extract name, email, phone and location.

2. PROFESSIONAL SUMMARY
Extract the professional profile or summary exactly in meaning.
Do not leave it empty if the resume contains one.

3. SKILLS
Extract every technical and professional skill listed.
Include programming languages, frameworks, APIs, tools,
libraries and AI technologies.

4. EDUCATION
Extract degree, institution, graduation year and grade.
For example, "2021-2025" belongs in graduation_year
and "7.5/10" belongs in grade.

5. EXPERIENCE
For EVERY job:
- company: Company name
- role: Exact job title
- duration: Employment dates
- responsibilities: List of responsibilities

Do not skip job titles or dates when they are present.

6. PROJECTS
Extract all projects and their descriptions and technologies.

7. CERTIFICATIONS
Extract all listed certifications.

IMPORTANT:
- Never invent information.
- Never omit information that is clearly present.
- Use empty strings only when information is genuinely absent.
- Use empty arrays only when no relevant information exists.
- Preserve the original meaning.
- Do not confuse company names with job titles.
- Extract information from the entire resume.
"""
            },
            {
                "role": "user",
                "content": f"Parse this complete resume:\n\n{resume_text}"
            }
        ],
        response_format={"type": "json_object"},
        temperature=0
    )

    result = response.choices[0].message.content

    if not result:
        raise ValueError("Profile extraction returned an empty response.")

    profile_data = json.loads(result)
    profile = CandidateProfile.model_validate(profile_data)

    return {
        "profile": profile,
        "usage": get_usage_metrics(response),
    }
