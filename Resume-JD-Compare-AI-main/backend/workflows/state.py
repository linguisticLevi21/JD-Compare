
from typing import TypedDict


class ResumePilotState(TypedDict, total=False):

    # Resume input
    resume_text: str
    candidate_id: str

    # Candidate information
    candidate_profile: dict

    # Job information
    job_description: str
    job_profile: dict

    # RAG evidence
    resume_evidence: dict

    # Analysis results
    matching_result: dict
    suggestions: dict

    # Application email
    recipient: str
    application_email: dict

    # Technical analysis and observability
    metrics: dict

    # Workflow tracking
    errors: list[str]
