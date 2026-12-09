import asyncio
from datetime import date, timedelta
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.mcp import server as mcp_server


def test_mcp_sql_tools_lifecycle_and_errors(monkeypatch, tmp_path):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "mcp_tracker.db"))
    monkeypatch.setenv("QDRANT_PATH", str(tmp_path / "qdrant"))

    due_date = (date.today() + timedelta(days=3)).isoformat()

    # 1. add_application
    added = mcp_server.add_application(
        company="Acme Cloud",
        role="Backend Engineer",
        deadline=due_date,
        status="Saved",
        notes="Applied via careers page",
    )
    assert added["ok"] is True
    app_id = added["application"]["id"]
    assert added["application"]["company"] == "Acme Cloud"

    # 2. update_application_status
    updated = mcp_server.update_application_status(
        application_id=app_id,
        status="OA Pending",
        notes="OA link received",
    )
    assert updated["ok"] is True
    assert updated["application"]["status"] == "OA Pending"
    assert updated["application"]["notes"] == "OA link received"
    assert len(updated["application"]["history"]) == 2

    # 3. list_applications
    listed = mcp_server.list_applications(status="OA Pending", company="acme")
    assert listed["ok"] is True
    assert listed["total"] == 1
    assert listed["applications"][0]["id"] == app_id

    # 4. list_upcoming_deadlines
    deadlines = mcp_server.list_upcoming_deadlines(days=7)
    assert deadlines["ok"] is True
    assert deadlines["total"] == 1
    assert deadlines["deadlines"][0]["company"] == "Acme Cloud"

    # 5. get_company_brief (SQL row + mocked master_profile RAG chunks)
    monkeypatch.setattr(
        "app.services.tracker.service.search_master_profile",
        lambda query, limit=3: [
            {
                "source_file": "ownexa.md",
                "section": "architecture",
                "chunk_index": 0,
                "doc_type": "project_readme",
                "content": "Built FastAPI REST services for Acme-style workloads.",
                "score": 0.71,
            }
        ],
    )
    brief = mcp_server.get_company_brief("Acme")
    assert brief["ok"] is True
    assert len(brief["applications"]) == 1
    assert brief["applications"][0]["status"] == "OA Pending"
    assert brief["master_profile_evidence"][0]["file"] == "ownexa.md"

    # 6. draft_followup_email (mocked LLM)
    fake_email_json = json.dumps({
        "subject": "Follow-up on Backend Engineer application at Acme Cloud",
        "email_body": "Hello Acme Cloud team, following up politely on my Backend Engineer application.",
    })
    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **_kw: SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content=fake_email_json))],
                    usage=SimpleNamespace(prompt_tokens=40, completion_tokens=20, total_tokens=60),
                )
            )
        )
    )
    monkeypatch.setattr("app.services.email_generator.get_llm_client", lambda: fake_client)

    draft = mcp_server.draft_followup_email(app_id)
    assert draft["ok"] is True
    assert draft["company"] == "Acme Cloud"
    assert "Backend Engineer" in draft["subject"]

    # 7. Validation errors return clean {ok: False, error} instead of raising
    bad_date = mcp_server.add_application(
        company="Acme", role="Dev", deadline="not-a-date"
    )
    assert bad_date["ok"] is False
    assert "YYYY-MM-DD" in bad_date["error"]

    missing_app = mcp_server.update_application_status(
        application_id="non-existent-id", status="Applied"
    )
    assert missing_app["ok"] is False
    assert "not found" in missing_app["error"].lower()


def test_mcp_stdio_protocol_lists_all_nine_tools(tmp_path):
    env = dict(os.environ)
    env["SQLITE_DB_PATH"] = str(tmp_path / "stdio_tracker.db")
    env["QDRANT_PATH"] = str(tmp_path / "stdio_qdrant")

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp.server"],
        cwd=str(Path(__file__).resolve().parent.parent),
        env=env,
    )

    async def _discover_tools():
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools_resp = await session.list_tools()
                tool_names = {t.name for t in tools_resp.tools}
                res = await session.call_tool("list_upcoming_deadlines", arguments={"days": 7})
                return tool_names, res

    tool_names, deadline_res = asyncio.run(_discover_tools())
    expected = {
        "add_application",
        "update_application_status",
        "list_upcoming_deadlines",
        "list_applications",
        "check_jd_scam",
        "search_master_profile",
        "tailor_bullets",
        "draft_followup_email",
        "get_company_brief",
    }
    assert expected.issubset(tool_names)
    assert deadline_res.isError is False
