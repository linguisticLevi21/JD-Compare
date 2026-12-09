from datetime import UTC, datetime
import json

from pydantic import BaseModel

from app.core.llm import get_llm_client, get_llm_model
from app.schemas.email import ApplicationEmail
from app.services.tracker import get_application
from app.services.usage_tracker import get_usage_metrics


class FollowupEmailDraft(BaseModel):
    subject: str = ""
    email_body: str = ""


def generate_application_email(
    recipient: str,
    candidate_profile: dict,
    job_profile: dict,
    matching_result: dict,
) -> dict:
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
        client = get_llm_client()
        response = client.chat.completions.create(
            model=get_llm_model(),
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


def draft_followup_email(
    application_id: str,
    db_path: str | None = None,
) -> dict:
    """Draft a short polite follow-up email for a tracked application without inventing facts."""
    clean_id = (application_id or "").strip()
    if not clean_id:
        raise ValueError("application_id is required.")

    application = get_application(clean_id, db_path=db_path)

    updated_raw = application.get("updated_at") or application.get("created_at")
    days_since_update = 0
    if updated_raw:
        try:
            updated_dt = datetime.fromisoformat(updated_raw.replace("Z", "+00:00"))
            if updated_dt.tzinfo is None:
                updated_dt = updated_dt.replace(tzinfo=UTC)
            days_since_update = max(0, (datetime.now(UTC) - updated_dt).days)
        except ValueError:
            days_since_update = 0

    context = {
        "company": application["company"],
        "role": application["role"],
        "status": application["status"],
        "deadline": application.get("deadline"),
        "days_since_last_update": days_since_update,
        "notes": application.get("notes", ""),
    }

    system_prompt = """
You draft short, polite, professional job-application follow-up emails.

STRICT RULES:
1. Use ONLY the provided company, role, status, deadline, notes, and days_since_last_update.
2. NEVER invent interview dates, recruiter names, metrics, projects, or skills not present in the context.
3. Keep the email concise (under 150 words).
4. Return valid JSON with exactly these fields:
{
  "subject": "concise follow-up subject",
  "email_body": "polite follow-up email body"
}
"""
    user_prompt = f"APPLICATION CONTEXT:\n{json.dumps(context, indent=2)}"

    client = get_llm_client()
    response = client.chat.completions.create(
        model=get_llm_model(),
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )

    content = response.choices[0].message.content or "{}"
    draft = FollowupEmailDraft.model_validate(json.loads(content))

    return {
        "application_id": clean_id,
        "company": application["company"],
        "role": application["role"],
        "status": application["status"],
        "days_since_last_update": days_since_update,
        "subject": draft.subject,
        "email_body": draft.email_body,
        "usage": get_usage_metrics(response),
    }
