
from backend.services.matcher import (
    classify_skill_evidence,
    enforce_skill_classifications,
)
from backend.schemas.resume import CandidateProfile
from backend.schemas.job import JobProfile


def test_skill_evidence_classification():

    candidate = CandidateProfile(
        name="Alex Johnson",
        skills=["Python", "FastAPI", "LangChain", "SQL"],
        experience=[
            {
                "company": "ABC Technologies",
                "role": "Python Developer",
                "responsibilities": [
                    "Built REST APIs and worked with Python applications."
                ],
            }
        ],
        projects=[
            {
                "name": "RAG Document Search",
                "description": "Built a RAG application using LangChain.",
                "technologies": ["Python", "LangChain", "Qdrant"],
            }
        ],
    )

    job = JobProfile(
        job_title="Junior AI Engineer",
        required_skills=[
            "Python",
            "FastAPI",
            "LangChain",
            "SQL",
            "Qdrant",
            "Vector Databases",
            "REST APIs",
        ],
    )

    evidence = {
        "Python": [
            {
                "section": "experience",
                "content": "Worked with Python applications.",
            }
        ],
        "FastAPI": [
            {
                "section": "experience",
                "content": "Built REST APIs using Python.",
            }
        ],
        "LangChain": [
            {
                "section": "projects",
                "content": "Built a RAG application using LangChain.",
            }
        ],
        "SQL": [
            {
                "section": "skills",
                "content": "Python, FastAPI, LangChain, SQL",
            }
        ],
        "Qdrant": [],
        "Vector Databases": [],
        "REST APIs": [
            {
                "section": "experience",
                "content": "Built REST APIs.",
            }
        ],
    }

    result = classify_skill_evidence(
        candidate,
        job,
        evidence,
    )

    assert result["Python"]["status"] == "demonstrated"
    assert result["FastAPI"]["status"] == "listed"
    assert result["LangChain"]["status"] == "demonstrated"
    assert result["SQL"]["status"] == "listed"
    assert result["Qdrant"]["status"] == "demonstrated"
    assert result["Vector Databases"]["status"] == "missing"
    assert result["REST APIs"]["status"] == "demonstrated"

    print("Skill classification tests passed!")


def test_final_classification_enforcement():

    classifications = {
        "Python": {"status": "demonstrated"},
        "FastAPI": {"status": "listed"},
        "Vector Databases": {"status": "missing"},
    }

    fake_llm_result = {
        "matched_skills": [
            "Python",
            "FastAPI",
            "Vector Databases",
        ],
        "partially_matched_skills": [],
        "missing_skills": [],
    }

    corrected = enforce_skill_classifications(
        fake_llm_result,
        classifications,
    )

    assert corrected["matched_skills"] == ["Python"]
    assert corrected["partially_matched_skills"] == ["FastAPI"]
    assert corrected["missing_skills"] == ["Vector Databases"]

    print("Final classification enforcement tests passed!")


if __name__ == "__main__":
    test_skill_evidence_classification()
    test_final_classification_enforcement()
