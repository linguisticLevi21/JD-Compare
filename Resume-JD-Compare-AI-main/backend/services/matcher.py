
import json
import os

from dotenv import load_dotenv
from groq import Groq

from backend.schemas.resume import CandidateProfile
from backend.schemas.job import JobProfile
from backend.schemas.matching import MatchingResult
from backend.services.usage_tracker import get_usage_metrics

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = os.getenv("GROQ_MODEL")




def classify_skill_evidence(
    candidate: CandidateProfile,
    job: JobProfile,
    resume_evidence: dict,
) -> dict:

    candidate_data = candidate.model_dump()

    practical_sections = {"experience", "projects"}

    def contains_skill(text: str, skill: str) -> bool:
        import re

        # Match the complete skill phrase, not a substring.
        pattern = (
            r"(?<![a-zA-Z0-9])"
            + re.escape(skill)
            + r"(?![a-zA-Z0-9])"
        )

        return bool(re.search(pattern, text, re.IGNORECASE))

    skills_section = candidate_data.get("skills", [])

    classifications = {}

    all_requirements = list(dict.fromkeys(
        job.required_skills + job.preferred_skills
    ))

    experience_text = " ".join(
        responsibility
        for experience in candidate.experience
        for responsibility in experience.responsibilities
    )

    project_text = " ".join(
        f"{project.name} {project.description} "
        f"{' '.join(project.technologies)}"
        for project in candidate.projects
    )

    practical_text = experience_text + " " + project_text

    for skill in all_requirements:

        evidence_items = resume_evidence.get(skill, [])

        practical_evidence = []
        listed_evidence = []
        academic_evidence = []

        for item in evidence_items:

            section = item.get("section", "general")
            content = item.get("content", "").strip()

            if not content:
                continue

            # A retrieved chunk counts only when it explicitly
            # contains the skill being evaluated.
            if not contains_skill(content, skill):
                continue

            if section in practical_sections:
                practical_evidence.append(content)

            elif section == "skills":
                listed_evidence.append(content)

            elif section == "education":
                academic_evidence.append(content)

        # Independently inspect structured candidate information.
        if contains_skill(practical_text, skill):
            practical_evidence.append(
                "Explicit mention in structured experience/projects."
            )

        if any(
            contains_skill(item, skill)
            for item in skills_section
        ):
            listed_evidence.append(
                "Explicit mention in candidate skills."
            )

        if practical_evidence:
            status = "demonstrated"

        elif listed_evidence:
            status = "listed"

        elif academic_evidence:
            status = "academic"

        else:
            status = "missing"

        classifications[skill] = {
            "status": status,
            "practical_evidence": list(dict.fromkeys(
                practical_evidence
            )),
            "listed_evidence": list(dict.fromkeys(
                listed_evidence
            )),
            "academic_evidence": list(dict.fromkeys(
                academic_evidence
            )),
        }

    return classifications


def enforce_skill_classifications(
    result_data: dict,
    classifications: dict,
) -> dict:
    """
    Enforce deterministic evidence classifications
    on the LLM's matching result.
    """

    matched = []
    partial = []
    missing = []

    for skill, evidence in classifications.items():
        status = evidence["status"]

        if status == "demonstrated":
            matched.append(skill)

        elif status in {"listed", "academic"}:
            partial.append(skill)

        else:
            missing.append(skill)

    result_data["matched_skills"] = matched
    result_data["partially_matched_skills"] = partial
    result_data["missing_skills"] = missing

    return result_data


def match_resume_to_job(
    candidate: CandidateProfile,
    job: JobProfile,
    resume_evidence: dict | None = None,
) -> MatchingResult:

    if not os.getenv("GROQ_API_KEY"):
        raise ValueError("GROQ_API_KEY is missing from .env")

    if isinstance(candidate, dict):
        candidate = CandidateProfile.model_validate(candidate)

    if isinstance(job, dict):
        job = JobProfile.model_validate(job)

    candidate_data = {
        "professional_summary": candidate.professional_summary,
        "skills": candidate.skills,
        "education": [
            item.model_dump() for item in candidate.education
        ],
        "experience": [
            item.model_dump() for item in candidate.experience
        ],
        "projects": [
            item.model_dump() for item in candidate.projects
        ],
    }
    
    job_data = {
        "job_title": job.job_title,
        "experience_required": job.experience_required,
        "education_required": job.education_required,
        "required_skills": job.required_skills,
        "preferred_skills": job.preferred_skills,
        "responsibilities": job.responsibilities,
        "qualifications": job.qualifications,
    }

    resume_evidence = resume_evidence or {}


    # Keep the LLM context within a reasonable size.
    MAX_EVIDENCE_CHUNKS = 12
    MAX_CHARS_PER_CHUNK = 1000
    
    evidence_data = {}
    total_chunks = 0
    
    for requirement, evidence_list in resume_evidence.items():
    
        if total_chunks >= MAX_EVIDENCE_CHUNKS:
            break
    
        selected_evidence = []
    
        for item in evidence_list:
    
            if total_chunks >= MAX_EVIDENCE_CHUNKS:
                break
    
            content = item.get("content", "")
    
            selected_evidence.append({
                "section": item.get("section", "general"),
                "content": content[:MAX_CHARS_PER_CHUNK],
                "similarity_score": round(
                    float(item.get("score", 0)), 4
                ),
            })
    
            total_chunks += 1
    
        if selected_evidence:
            evidence_data[requirement] = selected_evidence
    

    # Deterministic evidence classification.
    skill_classifications = classify_skill_evidence(
        candidate,
        job,
        resume_evidence,
    )

    schema = MatchingResult.model_json_schema()

    response = client.chat.completions.create(
        model=MODEL,
        max_completion_tokens=8192,
        messages=[
            {
                "role": "system",
                "content": f"""
You are an evidence-based technical resume evaluator.

Compare the candidate profile with the job requirements.

Return JSON matching this schema:

{json.dumps(schema)}

SKILL EVIDENCE CLASSIFICATIONS:

Each job skill has already been classified by a deterministic
evidence-checking function.

You MUST respect these classifications:

1. demonstrated:
   Evidence exists in work experience or projects.

2. listed:
   The skill appears in the resume's skills section, but there
   is no verified practical evidence.

3. academic:
   The skill has academic evidence, but no verified practical
   evidence.

4. missing:
   No supporting evidence was found in the resume.

IMPORTANT CLASSIFICATION RULES:

- Do not describe a listed skill as professional experience.
- Do not describe an academic skill as workplace experience.
- Do not describe a skill as demonstrated unless its
  classification is demonstrated.
- A listed skill can count as a claimed skill match, but
  acknowledge that practical evidence is unavailable.
- A demonstrated skill has stronger evidence than a listed skill.
- A missing skill means no resume evidence was found, not that
  the candidate cannot perform it.
- Never invent evidence or experience.

MATCH SCORE:

Use these weights as a guide:

- Required skills: 50%
- Preferred skills: 15%
- Experience relevance: 20%
- Education: 15%

Consider evidence strength when evaluating skills.

Do not give a listed skill the same practical-evidence weight
as a demonstrated skill.

Do not inflate the score.

SKILL ANALYSIS:

- matched_skills: Skills with relevant supporting evidence.
  Listed skills may be included, but must be identified as
  listed-only in the analysis.
- partially_matched_skills: Related skills or academic evidence
  without sufficient direct evidence.
- missing_skills: Requirements with no relevant resume evidence.

EXPERIENCE ANALYSIS:

- Evaluate actual professional and project experience.
- Do not infer SQL experience from a skills list.
- Do not infer FastAPI experience from a Python role.
- Do not infer LangChain or RAG implementation from a skills list.
- Distinguish professional experience from personal projects.
- Do not invent years of experience.

EDUCATION:

Compare the candidate's education with job requirements.
Do not infer practical proficiency from a degree.

RAG RULES:

- Similarity scores indicate semantic relevance only.
- They are not proficiency or confidence scores.
- Check the actual content and section of every retrieved chunk.
- Do not treat irrelevant retrieved content as evidence.
- Do not assume a requirement is absent merely because retrieval
  did not return a relevant chunk.

STRENGTHS AND CONCERNS:

Explain demonstrated strengths separately from listed skills.
Clearly identify requirements that lack practical evidence.

RECOMMENDATION:

Give balanced application guidance.
Never automatically reject a candidate.
The user always decides whether to apply.

Be precise, honest and evidence-based.
"""
            },
            {
                "role": "user",
                "content": f"""
CANDIDATE PROFILE:

{json.dumps(candidate_data, ensure_ascii=False, indent=2)}

JOB PROFILE:

{json.dumps(job_data, ensure_ascii=False, indent=2)}

RETRIEVED RESUME EVIDENCE:

{json.dumps(evidence_data, ensure_ascii=False, indent=2)}

DETERMINISTIC SKILL CLASSIFICATIONS:

{json.dumps(skill_classifications, ensure_ascii=False, indent=2)}

Evaluate the candidate using all provided information.

Pay particular attention to the difference between
demonstrated, listed, academic and missing skills.

Return only valid JSON matching the requested schema.
"""
            }
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )

    result = response.choices[0].message.content

    if not result:
        raise ValueError(
            "The matching model returned an empty response."
        )

    result_data = json.loads(result)
    
    result_data = enforce_skill_classifications(
        result_data,
        skill_classifications,
    )
    
    matching_result = MatchingResult.model_validate(result_data)

    return {
        "result": matching_result,
        "usage": get_usage_metrics(response),
    }
