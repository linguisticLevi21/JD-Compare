from fastapi.testclient import TestClient

from app.core.rate_limit import reset_rate_limiter
from app.main import create_app


def test_rate_limit_per_ip_and_daily_cap(monkeypatch, tmp_path):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "rl.db"))
    monkeypatch.setenv("RATE_LIMIT_PER_IP_PER_MINUTE", "2")
    monkeypatch.setenv("DAILY_GLOBAL_LLM_CAP", "10")
    reset_rate_limiter()

    monkeypatch.setattr(
        "app.api.scam.analyze_scam_jd",
        lambda jd_text: {
            "risk_score": 0,
            "verdict": "Looks OK",
            "flags": [],
            "breakdown": {},
        },
    )

    with TestClient(create_app()) as client:
        assert client.post("/api/scam-check", json={"jd_text": "Normal JD 1"}).status_code == 200
        assert client.post("/api/scam-check", json={"jd_text": "Normal JD 2"}).status_code == 200
        blocked = client.post("/api/scam-check", json={"jd_text": "Normal JD 3"})
        assert blocked.status_code == 429
        assert blocked.json()["error"] == "http_429"

    # Daily cap check
    monkeypatch.setenv("RATE_LIMIT_PER_IP_PER_MINUTE", "20")
    monkeypatch.setenv("DAILY_GLOBAL_LLM_CAP", "1")
    reset_rate_limiter()
    with TestClient(create_app()) as client:
        assert client.post("/api/scam-check", json={"jd_text": "Normal JD 1"}).status_code == 200
        cap_resp = client.post("/api/scam-check", json={"jd_text": "Normal JD 2"})
        assert cap_resp.status_code == 429
        assert "Daily global AI request cap" in cap_resp.json()["detail"]

    reset_rate_limiter()


def test_scanned_pdf_and_jd_length_cap(monkeypatch, tmp_path):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "cap.db"))
    monkeypatch.setenv("MAX_JD_TEXT_LENGTH", "50")
    reset_rate_limiter()

    with TestClient(create_app()) as client:
        too_long = client.post("/api/scam-check", json={"jd_text": "x" * 51})
        assert too_long.status_code == 400
        assert "maximum length" in too_long.json()["detail"]

        # Invalid/empty PDF bytes -> friendly 400 error
        bad_pdf = client.post(
            "/api/analyze",
            files={"resume": ("empty.pdf", b"", "application/pdf")},
            data={"jd_text": "Short JD"},
        )
        assert bad_pdf.status_code == 400
        assert bad_pdf.json()["error"] == "http_400"


def test_sql_works_when_qdrant_is_down(monkeypatch, tmp_path):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "sql_ok.db"))
    reset_rate_limiter()

    def _boom(*_args, **_kwargs):
        raise ConnectionError("Qdrant connection refused")

    monkeypatch.setattr("app.rag.vector_store.get_qdrant_client", _boom)
    monkeypatch.setattr("app.rag.master_store.get_qdrant_client", _boom)
    monkeypatch.setattr("app.services.tracker.service.search_master_profile", _boom)

    with TestClient(create_app()) as client:
        # /health still returns 200 with sqlite_ready=True, qdrant_ready=False
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["sqlite_ready"] is True
        assert health.json()["qdrant_ready"] is False

        # SQL tracker CRUD still works
        created = client.post(
            "/api/applications",
            json={"company": "SqlSafe Corp", "role": "Engineer"},
        )
        assert created.status_code == 201
        listed = client.get("/api/applications")
        assert listed.status_code == 200
        assert len(listed.json()["applications"]) == 1

        # Qdrant-dependent endpoint returns friendly 503
        docs_resp = client.get("/api/profile/documents")
        assert docs_resp.status_code == 503
        assert "Qdrant" in docs_resp.json()["detail"]


def test_delete_all_my_data_endpoint(monkeypatch, tmp_path):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "wipe.db"))
    monkeypatch.setenv("QDRANT_PATH", str(tmp_path / "qdrant"))
    reset_rate_limiter()

    with TestClient(create_app()) as client:
        client.post("/api/applications", json={"company": "Acme", "role": "Dev"})
        client.post(
            "/api/profile/documents",
            files=[("files", ("readme.md", b"# Project\nBuilt Python APIs.", "text/markdown"))],
            data={"doc_type": "project_readme"},
        )
        assert len(client.get("/api/applications").json()["applications"]) == 1
        assert len(client.get("/api/profile/documents").json()["documents"]) == 1

        wipe = client.delete("/api/data")
        assert wipe.status_code == 200
        body = wipe.json()
        assert body["success"] is True
        assert body["cleared"]["applications_deleted"] == 1
        assert client.get("/api/applications").json()["applications"] == []
        assert client.get("/api/profile/documents").json()["documents"] == []
