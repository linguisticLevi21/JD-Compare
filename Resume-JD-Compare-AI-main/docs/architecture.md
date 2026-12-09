# ResumePilot AI Architecture

This document maps the original forked repository (`Resume-JD-Compare-AI`) and records how its components work as we transition to an API-first architecture (`app/` + React frontend).

## 1. Folder Map (Original Fork Layout vs. API-First Layout)

### Original Forked Repository Layout
```text
Resume-JD-Compare-AI-main/
├── backend/
│   ├── main.py                  # FastAPI app with CORS (*) and /health, /resume, /job, /matching, /suggestions, /email, /workflow
│   ├── api/                     # FastAPI routers wrapping services & workflow
│   ├── core/                    # Added llm.py helper for lazy Groq client initialization
│   ├── mcp_server/              # FastMCP stdio server (server.py), test client (client.py), repository test
│   ├── rag/                     # chunking.py, embeddings.py, vector_store.py, pipeline.py
│   ├── repositories/            # candidate_repository.py (stores JSON profiles under data/candidates/<uuid>.json)
│   ├── schemas/                 # Pydantic models (resume, job, matching, suggestions, email)
│   ├── services/                # Resume parsing, profile extraction, job analysis, matching, suggestions, email, usage tracker
│   └── workflows/               # LangGraph StateGraph (graph.py, nodes.py, state.py)
├── frontend/
│   └── app.py                   # Streamlit UI (imports backend directly in-process)
├── src/
│   └── resume_pilot/__init__.py # Package stub for pyproject.toml script entry
├── pyproject.toml / uv.lock     # Python 3.12+ dependencies managed via uv
├── DEPLOYMENT.md
└── README.md
```

### Refactored API-First Layout (`app/`)
```text
Resume-JD-Compare-AI-main/
├── app/
│   ├── main.py                  # FastAPI entry point, lifespan (SQLite init + Qdrant cleanup), CORS, error handlers
│   ├── core/
│   │   ├── config.py            # Pydantic BaseSettings loading .env / environment variables
│   │   └── llm.py               # OpenAI-compatible client factory (Groq default via LLM_BASE_URL)
│   ├── db/
│   │   └── sqlite.py            # SQLite initialization and connection helper
│   ├── api/                     # REST endpoints under /api (/api/health, /api/analyze, /api/email)
│   ├── schemas/                 # Domain & REST API Pydantic request/response models
│   ├── services/                # Pure business logic (no Streamlit or HTTP/FastAPI imports)
│   ├── rag/                     # Section-aware chunking, SentenceTransformers embeddings, Qdrant client
│   ├── workflows/               # LangGraph 6-node workflow orchestration
│   ├── repositories/            # Candidate profile JSON persistence
│   └── mcp_server/              # Standalone FastMCP stdio server
├── docs/
│   └── architecture.md          # This document
├── tests/                       # Automated pytest suite (API + service tests)
├── frontend/
│   └── app.py                   # Legacy Streamlit UI (kept temporarily, imports app.*)
└── .env.example
```

---

## 2. Where LLM (Groq) Calls Happen

All LLM calls use structured JSON mode (`response_format={"type": "json_object"}`) and are isolated to five service modules (plus token/cost tracking):

1. **Candidate Profile Extraction** — `services/profile_extractor.py` (`extract_candidate_profile`)
   - Converts raw resume text into `CandidateProfile`.
2. **Job Description Analysis** — `services/job_analyzer.py` (`analyze_job_description`)
   - Converts raw job description text into `JobProfile`.
3. **Resume-to-Job Matching** — `services/matcher.py` (`match_resume_to_job`)
   - Combines deterministic skill-evidence classification (`classify_skill_evidence` / `enforce_skill_classifications`) with Qdrant RAG evidence and calls the LLM to produce `MatchingResult`.
4. **Resume Improvement Suggestions** — `services/suggestion_generator.py` (`generate_resume_suggestions`)
   - Produces `ResumeSuggestions` grounded in candidate profile, matching result, and RAG evidence, followed by deterministic validation (`validate_experience_improvements`).
5. **Application Email Drafting** — `services/email_generator.py` (`generate_application_email`)
   - Drafts `ApplicationEmail` from recipient address, candidate profile, job profile, and matching result.
6. **Usage & Cost Tracking** — `services/usage_tracker.py` (`get_usage_metrics`)
   - Reads `response.usage` (`prompt_tokens`, `completion_tokens`, `total_tokens`) and estimates cost for `openai/gpt-oss-20b`.

In the API-first refactor, all five services obtain their client from `app/core/llm.py` using an **OpenAI-compatible client** (`openai.OpenAI(api_key=..., base_url=...)`), defaulting to Groq (`https://api.groq.com/openai/v1` and `openai/gpt-oss-20b`) so providers can be swapped via `LLM_BASE_URL` and `LLM_MODEL`.

---

## 3. Where Qdrant Is Used

Qdrant is managed in `rag/vector_store.py` (`COLLECTION_NAME = "resume_evidence"`, `VECTOR_SIZE = 384`, cosine distance, payload index on `candidate_id`):

- **Connection mode:** Connects to **Qdrant Cloud** when both `QDRANT_URL` and `QDRANT_API_KEY` are set; otherwise falls back to **local persistent Qdrant** at `QDRANT_PATH` (default `./qdrant_data`).
- **Embeddings:** `rag/embeddings.py` uses `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions, normalized embeddings).
- **Pipeline (`rag/pipeline.py`):**
  - `index_resume`: section-aware chunking (`rag/chunking.py`) → deletes prior chunks for `candidate_id` → embeds and upserts chunks into Qdrant.
  - `retrieve_resume_evidence` / `analyze_resume_evidence`: embeds each job requirement and queries Qdrant filtered by `candidate_id`.
- **Workflow integration (`workflows/nodes.py`):**
  - `index_resume_node` calls `index_resume`.
  - `retrieve_evidence_node` calls `analyze_resume_evidence` for `required_skills + preferred_skills`.
- **MCP integration:** `mcp_server/server.py` exposes `search_resume_evidence` backed by `retrieve_resume_evidence`.

---

## 4. Is MCP Really Implemented or Only Mentioned?

**MCP is genuinely implemented, but standalone (not wired into Streamlit or FastAPI).**

- `mcp_server/server.py` creates a `FastMCP("ResumePilot")` server over `stdio` transport with:
  - **2 tools:** `search_resume_evidence` (semantic Qdrant search) and `get_candidate_profile_tool` (reads `data/candidates/<uuid>.json`).
  - **1 resource:** `resumepilot://architecture`.
  - **1 prompt:** `resume_evidence_analysis`.
- `mcp_server/client.py` implements an async `ClientSession` (`stdio_client`) that launches the server module and exercises `list_tools`, `list_resources`, `read_resource`, `call_tool`, `list_prompts`, and `get_prompt`.
- Neither the Streamlit UI nor the FastAPI server calls the MCP server at runtime; Streamlit only displays static descriptions of the MCP tools/resource/prompt in its Technical Overview tabs.

---

## 5. How Streamlit Interacts with the Backend

**Streamlit does NOT call FastAPI over HTTP — it imports Python functions directly in-process.**

- `frontend/app.py` inserts the repository root into `sys.path` and directly imports:
  - `parse_resume` (resume parser service)
  - `run_resume_pilot` (compiled LangGraph workflow)
  - `generate_application_email` (email generator service)
- Although `frontend/app.py` contains `except requests.exceptions.ConnectionError:` and `except requests.exceptions.HTTPError:` blocks (and static diagrams showing `Streamlit Frontend -> FastAPI Backend`), `requests` is never imported and those `except` blocks are unreachable dead code sitting after `except Exception as error:`.
- `backend/main.py` existed as a parallel local FastAPI wrapper, not used by `frontend/app.py`.
