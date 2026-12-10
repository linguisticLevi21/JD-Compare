from io import BytesIO
import json
from types import SimpleNamespace

from docx import Document
from fastapi.testclient import TestClient

from app.main import create_app


def _make_sample_docx_bytes() -> bytes:
    doc = Document()
    doc.add_paragraph("Name: Alex Johnson")
    doc.add_paragraph("Skills:")
    doc.add_paragraph("Python, FastAPI, SQL, Git")
    doc.add_paragraph("Experience:")
    doc.add_paragraph("Python Developer at ABC Technologies.")
    doc.add_paragraph("Built REST APIs using FastAPI and Python.")
    doc.add_paragraph("Education:")
    doc.add_paragraph("B.Tech in Computer Science, 2024")
    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


class _FakeCompletions:
    def __init__(self, responses: list[str]):
        self._responses = list(responses)
        self._index = 0

    def create(self, **_kwargs):
        content = self._responses[self._index]
        self._index += 1
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            usage=SimpleNamespace(
                prompt_tokens=100,
                completion_tokens=50,
                total_tokens=150,
            ),
        )


class _FakeLLMClient:
    def __init__(self, responses: list[str]):
        self.chat = SimpleNamespace(completions=_FakeCompletions(responses))


def test_api_health(monkeypatch, tmp_path):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("FRONTEND_ORIGIN", "http://localhost:5173")
    monkeypatch.setenv("GROQ_API_KEY", "secret-should-not-leak")
    monkeypatch.setenv("LLM_MODEL", "openai/gpt-oss-20b")

    app = create_app()
    with TestClient(app) as client:
        response = client.get(
            "/api/health",
            headers={"Origin": "http://localhost:5173"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["sqlite_ready"] is True
    assert data["llm_model"] == "openai/gpt-oss-20b"
    assert data["qdrant_mode"] == "local"
    assert "secret-should-not-leak" not in response.text
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_api_analyze_success_with_mocked_llm(monkeypatch, tmp_path):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("QDRANT_PATH", str(tmp_path / "qdrant"))
    monkeypatch.setenv("GROQ_API_KEY", "test-key")

    profile_json = json.dumps({
        "name": "Alex Johnson",
        "email": "alex@example.com",
        "phone": "",
        "location": "Remote",
        "professional_summary": "Python backend developer.",
        "skills": ["Python", "FastAPI", "SQL", "Git"],
        "education": [
            {
                "degree": "B.Tech in Computer Science",
                "institution": "ABC University",
                "graduation_year": "2024",
                "grade": "",
            }
        ],
        "experience": [
            {
                "company": "ABC Technologies",
                "role": "Python Developer",
                "duration": "2024-Present",
                "responsibilities": ["Built REST APIs using FastAPI and Python."],
            }
        ],
        "projects": [],
        "certifications": [],
    })

    job_json = json.dumps({
        "job_title": "Python Backend Engineer",
        "company": "Acme Corp",
        "location": "Remote",
        "employment_type": "Full-time",
        "experience_required": "1 year",
        "education_required": "Bachelor's degree",
        "required_skills": ["Python", "FastAPI"],
        "preferred_skills": ["SQL"],
        "responsibilities": ["Build REST APIs"],
        "qualifications": ["Python experience"],
    })

    matching_json = json.dumps({
        "match_score": 82,
        "matched_skills": ["Python", "FastAPI"],
        "partially_matched_skills": ["SQL"],
        "missing_skills": [],
        "experience_analysis": "Demonstrated Python and FastAPI experience.",
        "education_analysis": "Meets Bachelor's degree requirement.",
        "strengths": ["FastAPI REST API development"],
        "concerns": ["SQL is listed without project details."],
        "overall_analysis": "Strong match for the backend role.",
        "recommendation": "Recommended to apply.",
    })

    suggestions_json = json.dumps({
        "summary_suggestion": "Python backend developer experienced with FastAPI.",
        "skills_to_highlight": ["Python", "FastAPI"],
        "experience_improvements": ["Built REST APIs using FastAPI and Python."],
        "project_suggestions": ["Future project idea: Build a SQL-backed FastAPI service."],
        "missing_requirements": [],
        "general_recommendations": ["Add database usage details to experience bullets."],
        "important_note": "",
    })

    fake_client = _FakeLLMClient(
        [profile_json, job_json, matching_json, suggestions_json]
    )

    monkeypatch.setattr("app.services.profile_extractor.get_llm_client", lambda: fake_client)
    monkeypatch.setattr("app.services.job_analyzer.get_llm_client", lambda: fake_client)
    monkeypatch.setattr("app.services.matcher.get_llm_client", lambda: fake_client)
    monkeypatch.setattr("app.services.suggestion_generator.get_llm_client", lambda: fake_client)
    monkeypatch.setattr(
        "app.workflows.nodes.index_resume",
        lambda resume_text, candidate_id: {"total_chunks": 3, "status": "indexed"},
    )
    monkeypatch.setattr(
        "app.workflows.nodes.analyze_resume_evidence",
        lambda job_requirements, candidate_id, limit=1: {
            "Python": [{"section": "experience", "content": "Built REST APIs using FastAPI and Python.", "score": 0.9}],
            "FastAPI": [{"section": "experience", "content": "Built REST APIs using FastAPI and Python.", "score": 0.9}],
            "SQL": [{"section": "skills", "content": "Python, FastAPI, SQL, Git", "score": 0.7}],
        },
    )
    monkeypatch.setattr("app.workflows.nodes.save_candidate_profile", lambda **_kw: None)

    app = create_app()
    with TestClient(app) as client:
        response = client.post(
            "/api/analyze",
            files={
                "resume": (
                    "resume.docx",
                    _make_sample_docx_bytes(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
            data={"jd_text": "Looking for a Python and FastAPI backend engineer with SQL."},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["candidate"]["name"] == "Alex Johnson"
    assert payload["job"]["job_title"] == "Python Backend Engineer"
    assert payload["matching"]["match_score"] == 82
    assert payload["matching"]["matched_skills"] == ["Python", "FastAPI"]
    assert payload["matching"]["partially_matched_skills"] == ["SQL"]
    assert payload["suggestions"]["skills_to_highlight"] == ["Python", "FastAPI"]
    assert payload["metrics"]["usage_summary"]["llm_calls"] == 4


def test_api_analyze_error_shape_for_invalid_file(monkeypatch, tmp_path):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "test.db"))
    app = create_app()
    with TestClient(app) as client:
        response = client.post(
            "/api/analyze",
            files={"resume": ("resume.txt", b"hello", "text/plain")},
            data={"jd_text": "Python engineer"},
        )

    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "http_400"
    assert "PDF and DOCX" in body["detail"]


def test_api_email_with_mocked_llm(monkeypatch, tmp_path):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "test.db"))
    email_json = json.dumps({
        "recipient": "careers@acme.com",
        "subject": "Application for Python Backend Engineer",
        "email_body": "Hello team, I am applying for the Python Backend Engineer role.",
        "key_highlights": ["FastAPI REST API development"],
    })
    fake_client = _FakeLLMClient([email_json])
    monkeypatch.setattr("app.services.email_generator.get_llm_client", lambda: fake_client)

    app = create_app()
    with TestClient(app) as client:
        response = client.post(
            "/api/email",
            json={
                "recipient": "careers@acme.com",
                "candidate_profile": {"name": "Alex Johnson"},
                "job_profile": {"job_title": "Python Backend Engineer"},
                "matching_result": {"match_score": 82},
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["application_email"]["recipient"] == "careers@acme.com"


def test_cors_normalizes_trailing_slash_and_path(monkeypatch, tmp_path):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv(
        "FRONTEND_ORIGIN",
        "https://jd-compare-h3ab.vercel.app/analyze, https://jd-compare.vercel.app/",
    )

    app = create_app()
    with TestClient(app) as client:
        resp1 = client.options(
            "/api/analyze",
            headers={
                "Origin": "https://jd-compare-h3ab.vercel.app",
                "Access-Control-Request-Method": "POST",
            },
        )
        resp2 = client.options(
            "/api/analyze",
            headers={
                "Origin": "https://jd-compare.vercel.app",
                "Access-Control-Request-Method": "POST",
            },
        )

    assert resp1.status_code == 200
    assert resp1.headers.get("access-control-allow-origin") == "https://jd-compare-h3ab.vercel.app"
    assert resp2.status_code == 200
    assert resp2.headers.get("access-control-allow-origin") == "https://jd-compare.vercel.app"
