from datetime import date, timedelta

from fastapi.testclient import TestClient
import pytest

from app.main import create_app
from app.services.tracker import (
    ApplicationNotFoundError,
    add_application,
    delete_application,
    list_applications,
    list_upcoming_deadlines,
    update_status,
)


def test_tracker_service_crud_history_and_deadlines(tmp_path):
    db_path = str(tmp_path / "tracker.db")
    today = date.today()
    overdue_date = (today - timedelta(days=2)).isoformat()
    soon_date = (today + timedelta(days=3)).isoformat()
    later_date = (today + timedelta(days=20)).isoformat()

    app1 = add_application(
        company="Acme Cloud",
        role="Backend Engineer",
        jd_text="Python + FastAPI",
        match_score=84,
        scam_risk=5,
        deadline=soon_date,
        status="Saved",
        notes="Found on career page",
        source_url="https://acmecloud.io/jobs/1",
        db_path=db_path,
    )
    app2 = add_application(
        company="Northstar Labs",
        role="Frontend Intern",
        deadline=overdue_date,
        status="Applied",
        db_path=db_path,
    )
    add_application(
        company="FarFuture AI",
        role="ML Engineer",
        deadline=later_date,
        status="Saved",
        db_path=db_path,
    )

    # Filter by status and company
    assert len(list_applications(status="Saved", db_path=db_path)) == 2
    acme_list = list_applications(company="acme", db_path=db_path)
    assert len(acme_list) == 1
    assert acme_list[0]["id"] == app1["id"]

    # Update status and verify status_history
    updated = update_status(app1["id"], "Applied", db_path=db_path)
    updated = update_status(app1["id"], "OA Pending", db_path=db_path)
    assert updated["status"] == "OA Pending"
    assert [(h["from_status"], h["to_status"]) for h in updated["history"]] == [
        (None, "Saved"),
        ("Saved", "Applied"),
        ("Applied", "OA Pending"),
    ]

    # Deadlines: 7-day window with overdue vs without overdue
    with_overdue = list_upcoming_deadlines(days=7, include_overdue=True, db_path=db_path)
    assert [d["company"] for d in with_overdue] == ["Northstar Labs", "Acme Cloud"]
    assert with_overdue[0]["is_overdue"] is True
    assert with_overdue[1]["is_overdue"] is False

    without_overdue = list_upcoming_deadlines(days=7, include_overdue=False, db_path=db_path)
    assert [d["company"] for d in without_overdue] == ["Acme Cloud"]

    # Delete cascades cleanly
    delete_application(app2["id"], db_path=db_path)
    with pytest.raises(ApplicationNotFoundError):
        update_status(app2["id"], "Interview", db_path=db_path)


def test_tracker_validation_errors(tmp_path):
    db_path = str(tmp_path / "tracker.db")

    with pytest.raises(ValueError, match="Invalid status"):
        add_application(company="Acme", role="Dev", status="BogusStatus", db_path=db_path)

    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        add_application(company="Acme", role="Dev", deadline="12/31/2026", db_path=db_path)


def test_applications_rest_endpoints_and_persistence(monkeypatch, tmp_path):
    db_file = tmp_path / "persisted.db"
    monkeypatch.setenv("SQLITE_DB_PATH", str(db_file))

    due_date = (date.today() + timedelta(days=2)).isoformat()

    # First app lifecycle: create and transition status
    with TestClient(create_app()) as client:
        create_resp = client.post(
            "/api/applications",
            json={
                "company": "FinLedger",
                "role": "Full-Stack Developer",
                "jd_text": "React and FastAPI",
                "match_score": 78,
                "scam_risk": 10,
                "deadline": due_date,
                "status": "Saved",
            },
        )
        assert create_resp.status_code == 201
        created = create_resp.json()
        app_id = created["id"]

        patch_resp = client.patch(
            f"/api/applications/{app_id}",
            json={"status": "Interview", "notes": "Technical round scheduled"},
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["status"] == "Interview"
        assert len(patch_resp.json()["history"]) == 2

        deadlines_resp = client.get("/api/applications/deadlines?days=7")
        assert deadlines_resp.status_code == 200
        assert len(deadlines_resp.json()["deadlines"]) == 1

        bad_resp = client.post(
            "/api/applications",
            json={"company": "FinLedger", "role": "Dev", "deadline": "bad-date"},
        )
        assert bad_resp.status_code == 400
        assert bad_resp.json()["error"] == "http_400"

    # Simulated server restart: fresh FastAPI app reading the same SQLite DB
    with TestClient(create_app()) as client2:
        listed = client2.get("/api/applications").json()["applications"]
        assert len(listed) == 1
        assert listed[0]["id"] == app_id
        assert listed[0]["status"] == "Interview"
        assert listed[0]["notes"] == "Technical round scheduled"

        del_resp = client2.delete(f"/api/applications/{app_id}")
        assert del_resp.status_code == 200
        assert client2.get("/api/applications").json()["applications"] == []
