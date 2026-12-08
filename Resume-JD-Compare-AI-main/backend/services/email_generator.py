
import json
import os

from groq import Groq

from backend.schemas.email import ApplicationEmail
from backend.services.usage_tracker import get_usage_metrics


client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = os.getenv("GROQ_MODEL")


def generate_application_email(
    recipient: str,
    candidate_profile: dict,
    job_profile: dict,
    matching_result: dict,
) -> ApplicationEmail:

    system_prompt = """
    You are an expert technical recruiter and professional email writer.

    Generate a personalized job application email using the provided
    candidate profile, job profile, and matching analysis.

    STRICT RULES:
    1. Never invent skills, experience, achievements, projects, or qualifications.
    2. Only mention information supported by the candidate profile.
    3. Select relevant strengths that align with the job requirements.
    4. Do not claim the candidate has a skill simply because the job requires it.
    5. Do not mention missing skills or weaknesses in the application email.
    6. Keep the email professional, concise, and natural.
    7. Do not exaggerate the candidate's experience.
    8. If information is unavailable, simply omit it.

    Return valid JSON with exactly these fields:
    {
        "recipient": "recruitment email",
        "subject": "email subject",
        "email_body": "complete email body",
        "key_highlights": ["highlight 1", "highlight 2"]
    }
    """

    user_prompt = f"""
    RECRUITMENT EMAIL:
    {recipient}

    CANDIDATE PROFILE:
    {json.dumps(candidate_profile, indent=2)}

    JOB PROFILE:
    {json.dumps(job_profile, indent=2)}

    MATCHING ANALYSIS:
    {json.dumps(matching_result, indent=2)}

    Write a personalized application email for this position.
    """

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
        )

        result = json.loads(response.choices[0].message.content)

        email = ApplicationEmail.model_validate(result)

        return {
            "result": email,
            "usage": get_usage_metrics(response),
        }
        
    except Exception as e:
        raise RuntimeError(f"Email generation failed: {str(e)}") from e
