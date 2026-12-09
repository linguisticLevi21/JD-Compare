# MCP Test Prompts & Client Setup

This guide covers connecting the **PrepOps** FastMCP server (`app.mcp.server`) to Claude Desktop, Claude Code CLI, or MCP Inspector, plus 8 natural-language test prompts and their expected tool calls.

---

## 1. Claude Desktop Configuration (Windows)

Add this block to `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "prepops": {
      "command": "B:\\Jd Compare\\Resume-JD-Compare-AI-main\\.venv\\Scripts\\python.exe",
      "args": ["-m", "app.mcp.server"],
      "cwd": "B:\\Jd Compare\\Resume-JD-Compare-AI-main",
      "env": {
        "GROQ_API_KEY": "your_groq_api_key",
        "LLM_BASE_URL": "https://api.groq.com/openai/v1",
        "LLM_MODEL": "openai/gpt-oss-20b",
        "QDRANT_PATH": "./qdrant_data",
        "SQLITE_DB_PATH": "./data/resumepilot.db"
      }
    }
  }
}
```

## 2. Claude Code CLI (`claude mcp add`)

```powershell
claude mcp add prepops -- "B:\Jd Compare\Resume-JD-Compare-AI-main\.venv\Scripts\python.exe" -m app.mcp.server
```

*(Run from `B:\Jd Compare\Resume-JD-Compare-AI-main` or pass `-e GROQ_API_KEY=...` / rely on `.env` in the repo root.)*

## 3. MCP Inspector

```powershell
cd "B:\Jd Compare\Resume-JD-Compare-AI-main"
npx @modelcontextprotocol/inspector .\.venv\Scripts\python.exe -m app.mcp.server
```

---

## 4. Eight Natural-Language Test Prompts & Expected Tool Calls

| # | Natural-Language Prompt | Expected Tool Call(s) |
|---|---|---|
| 1 | *"What deadlines do I have this week?"* | `list_upcoming_deadlines(days=7)` |
| 2 | *"Save a Backend Engineer role at Acme Cloud with deadline 2026-12-20 and note 'Referred by alumni'."* | `add_application(company="Acme Cloud", role="Backend Engineer", deadline="2026-12-20", status="Saved", notes="Referred by alumni")` |
| 3 | *"Show me all my applications currently in OA Pending status."* | `list_applications(status="OA Pending")` |
| 4 | *"Move my Acme Cloud application to Interview and add note 'Technical round on Friday'."* | `list_applications(company="Acme Cloud")` → `update_application_status(application_id="<id>", status="Interview", notes="Technical round on Friday")` |
| 5 | *"Check if this job post is a scam: 'Pay Rs 2000 registration fee, contact on WhatsApp only'."* | `check_jd_scam(jd_text="Pay Rs 2000 registration fee, contact on WhatsApp only")` |
| 6 | *"Search my Master Profile for FastAPI and RAG projects."* | `search_master_profile(query="FastAPI RAG", top_k=3)` |
| 7 | *"Write tailored, source-backed resume bullets from my Master Profile for this JD: FastAPI, React, Docker."* | `tailor_bullets(jd_text="FastAPI, React, Docker")` |
| 8 | *"Give me a brief for Acme Cloud and draft a polite follow-up email for my application there."* | `get_company_brief(company="Acme Cloud")` → `draft_followup_email(application_id="<id>")` |
