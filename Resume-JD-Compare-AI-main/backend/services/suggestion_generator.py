
import json
import os
import re

from dotenv import load_dotenv
from groq import Groq

from backend.schemas.resume import CandidateProfile
from backend.schemas.job import JobProfile
from backend.schemas.matching import MatchingResult
from backend.schemas.suggestions import ResumeSuggestions
from backend.services.usage_tracker import get_usage_metrics

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = os.getenv("GROQ_MODEL")


# Words that add grammatical structure rather than new factual claims.
STOP_WORDS = {
    "a", "an", "the", "and", "or", "of", "to", "in", "on",
    "for", "with", "by", "as", "at", "from", "using", "through",
    "their", "his", "her", "its", "into", "that", "which",
    "while", "who", "was", "were", "is", "are", "be", "been",
    "being", "this", "these", "those", "it",
}

# Conservative equivalences for simple resume rephrasing.
SAFE_SYNONYMS = {
    "developed": "built",
    "created": "built",
    "implemented": "built",
    "designed": "built",
    "restful": "rest",
    "apis": "api",
    "applications": "application",
    "services": "service",
}


def normalize_claim(text: str) -> set[str]:
    """Normalize a sentence into meaningful factual terms."""

    words = re.findall(r"[a-zA-Z0-9+#.]+", text.lower())

    normalized = set()

    for word in words:
        if word in STOP_WORDS:
            continue

        word = SAFE_SYNONYMS.get(word, word)
        normalized.add(word)

    return normalized


def get_original_responsibilities(candidate: CandidateProfile) -> list[str]:
    """Collect original responsibilities from candidate experience."""

    responsibilities = []

    for experience in candidate.experience:
        for responsibility in experience.responsibilities:
            if responsibility and responsibility.strip():
                responsibilities.append(responsibility.strip())

    return responsibilities


def validate_experience_improvements(
    suggestions: list[str],
    original_responsibilities: list[str],
) -> tuple[list[str], list[str]]:
    """
    Retain only suggestions whose meaningful terms are supported
    by at least one original responsibility.

    Returns:
        accepted_suggestions, rejected_suggestions
    """

    accepted = []
    rejected = []

    source_claims = [
        normalize_claim(item)
        for item in original_responsibilities
    ]

    for suggestion in suggestions:

        suggestion_claim = normalize_claim(suggestion)

        if not suggestion_claim:
            rejected.append(suggestion)
            continue

        # A generated bullet must be supported by one original
        # responsibility, rather than combining unrelated facts.
        supported = any(
            suggestion_claim.issubset(source_claim)
            for source_claim in source_claims
        )

        if supported:
            accepted.append(suggestion)
        else:
            rejected.append(suggestion)

    return accepted, rejected


def generate_resume_suggestions(
    candidate: CandidateProfile | dict,
    job: JobProfile | dict,
    matching: MatchingResult | dict,
    resume_evidence: dict | None = None,
) -> ResumeSuggestions:

    if not os.getenv("GROQ_API_KEY"):
        raise ValueError("GROQ_API_KEY is missing from .env")

    # Normalize inputs.
    if isinstance(candidate, dict):
        candidate = CandidateProfile.model_validate(candidate)

    if isinstance(job, dict):
        job = JobProfile.model_validate(job)

    if isinstance(matching, dict):
        matching = MatchingResult.model_validate(matching)

    resume_evidence = resume_evidence or {}

    candidate_data = candidate.model_dump()
    job_data = job.model_dump()
    matching_data = matching.model_dump()

    # Prepare RAG evidence.
    evidence_data = {}

    for requirement, evidence_list in resume_evidence.items():
        evidence_data[requirement] = [
            {
                "section": item.get("section", "general"),
                "content": item.get("content", ""),
                "similarity_score": round(
                    float(item.get("score", 0)), 4
                ),
            }
            for item in evidence_list
        ]

    schema = ResumeSuggestions.model_json_schema()

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": f"""
You are a conservative, evidence-based resume improvement consultant.

Return JSON matching this schema:

{json.dumps(schema)}

STRICT RULES:

1. SUMMARY
- Use only qualifications supported by the candidate profile.
- Distinguish listed skills from demonstrated experience.
- Never invent achievements or years of experience.

2. SKILLS
- Only highlight skills already present in the candidate profile.
- Never add job requirements as candidate skills without evidence.

3. EXPERIENCE
- Rephrase existing responsibilities only.
- Preserve the original meaning and scope.
- Do not introduce tools, technologies, deployment, testing,
  documentation, optimization, leadership or business impact
  unless explicitly documented.
- Do not invent metrics or achievements.
- Prefer simple, faithful wording over impressive wording.
- If a responsibility cannot be safely improved, omit it.

4. PROJECTS
- Suggest future projects the candidate could build.
- Clearly identify them as future project ideas.
- Never present them as completed projects.

5. MISSING REQUIREMENTS
- Identify requirements without sufficient resume evidence.
- Missing evidence does not prove the candidate lacks a skill.

6. RECOMMENDATIONS
- Give practical advice.
- Ask the candidate to confirm missing details.
- Never invent measurable achievements.

7. RAG
- Use retrieved evidence as supporting context.
- Skills-section evidence does not prove hands-on experience.
- Similarity scores indicate relevance, not proficiency.
- Never infer experience from semantic similarity alone.

8. FINAL RULE
Factual accuracy is more important than impressive wording.
The original resume must remain unchanged.
"""
            },
            {
                "role": "user",
                "content": f"""
CANDIDATE PROFILE:
{json.dumps(candidate_data, ensure_ascii=False, indent=2)}

JOB PROFILE:
{json.dumps(job_data, ensure_ascii=False, indent=2)}

MATCHING ANALYSIS:
{json.dumps(matching_data, ensure_ascii=False, indent=2)}

RETRIEVED RESUME EVIDENCE:
{json.dumps(evidence_data, ensure_ascii=False, indent=2)}

Generate personalized, factual resume suggestions.
"""
            }
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )

    result = response.choices[0].message.content

    if not result:
        raise ValueError(
            "The suggestion model returned an empty response."
        )

    result_data = json.loads(result)

    suggestions = ResumeSuggestions.model_validate(result_data)

    # -------------------------------------------------
    # DETERMINISTIC GROUNDING VALIDATION
    # -------------------------------------------------

    original_responsibilities = get_original_responsibilities(
        candidate
    )

    accepted, rejected = validate_experience_improvements(
        suggestions.experience_improvements,
        original_responsibilities,
    )

    # Keep only verified experience improvements.
    suggestions.experience_improvements = accepted

    # Ensure skills are genuinely present in the candidate profile.
    candidate_skills = {
        skill.strip().lower()
        for skill in candidate.skills
        if skill.strip()
    }

    suggestions.skills_to_highlight = [
        skill
        for skill in suggestions.skills_to_highlight
        if skill.strip().lower() in candidate_skills
    ]

    # Add an advisory note when suggestions were rejected.
    if rejected:
        suggestions.important_note = (
            suggestions.important_note.rstrip()
            + " Some proposed experience rewrites were removed "
            "because they contained details not explicitly supported "
            "by the original resume. Provide additional verified "
            "details if you want to include those claims."
        ).strip()

    return {
    "result": suggestions,
    "usage": get_usage_metrics(response),
    }
