# PrepOps — Evidence-Based Resume Intelligence, Scam Detector & Application Tracker

**An API-first career workbench that pairs evidence-grounded resume matching and zero-fabrication bullet tailoring with recruitment scam detection, an application tracker, and a 9-tool MCP server.**

---

## The Problem: Placement & Job-Hunt Chaos

Campus placements and job hunts break down in four predictable ways:
1. **Generic AI tools fabricate skills:** Paste a JD into a standard LLM and it happily invents metrics or claims you know Kubernetes when you never touched it.
2. **Skills-only resumes underperform:** Listing a keyword in a "Skills" section isn't proof—recruiters look for project and work evidence.
3. **Fake recruitment scams:** Freshers constantly get hit with WhatsApp-only recruiters, "guaranteed placement" promises, and Rs 2,000 registration fees.
4. **Deadline chaos:** Deadlines, OA links, and status updates get scattered across spreadsheets, browser tabs, and emails.

PrepOps solves all four in one local-first or cloud-deployable workspace backed by **FastAPI**, **React**, **Groq (OpenAI-compatible)**, **Qdrant**, **SQLite**, and **MCP**.

---

## Architecture

```mermaid
flowchart LR
    React["React + Tailwind + TanStack Query"] -->|HTTPS / REST /api/*| FastAPI["FastAPI Backend (app/main.py)"]
    Claude["Claude Desktop / MCP Inspector"] -->|stdio MCP| MCP["FastMCP Server (app/mcp/server.py)"]

    FastAPI --> Services["Pure Service Layer (app/services/*)"]
    MCP --> Services

    Services --> Groq["Groq / OpenAI-Compatible LLM"]
    Services --> Qdrant["Qdrant (resume_evidence & master_profile)"]
    Services --> SQLite["SQLite (applications & status_history)"]
```

### Why SQL for State, Vector DB for Knowledge

- **SQLite (`app/db/sqlite.py`) for state:** Tracked applications (`applications`) and lifecycle transitions (`status_history`) require ACID transactions, strict `status` enum constraints, foreign-key cascades, and exact date range queries (`GET /api/applications/deadlines?days=7`). Keeping state in SQLite also ensures the Application Tracker stays **100% functional even when Qdrant is down**.
- **Qdrant (`app/rag/`) for knowledge:** Resume sections (`resume_evidence`) and project READMEs, internship notes, and certificates (`master_profile`) require semantic similarity search (`sentence-transformers/all-MiniLM-L6-v2`, 384 dimensions) with metadata filtering (`candidate_id`, `source_file`) and deterministic UUIDv5 IDs so re-uploads never duplicate chunks.

---

## Quick Start (Under 5 Commands)

```powershell
# 1. Configure server environment
cp .env.example .env   # add your GROQ_API_KEY

# 2. Install & start backend (port 8000)
uv sync && uv run uvicorn app.main:app --reload

# 3. Install & start React frontend (port 5173, in a second terminal)
cd frontend && npm install && npm run dev
```

Open **http://localhost:5173** (Frontend) and **http://localhost:8000/docs** (Swagger API docs).

For Docker Compose (`backend` + `qdrant`) or cloud deployment (Render/Railway + Vercel + Qdrant Cloud), see [docs/DEPLOY.md](docs/DEPLOY.md).

---

## Screenshots

| Analyze & Compatibility | Scam Check |
|---|---|
| ![Analyze Screenshot](docs/screenshots/analyze.png) | ![Scam Check Screenshot](docs/screenshots/scam-check.png) |

| Master Profile & Sourced Bullets | Applications Kanban & Deadlines |
|---|---|
| ![Master Profile Screenshot](docs/screenshots/master-profile.png) | ![Applications Screenshot](docs/screenshots/applications.png) |

*(Add captured screenshots under `docs/screenshots/` before publishing.)*

---

## Evaluation: Match Score Variance & Zero-Fabrication Audit

Evaluated via `scripts/run_eval.py` across 10 resume/JD pairs (`data/eval/pairs.json`), running the matcher **3 times per pair** (`temperature=0`), plus a sourcing check on `tailor_profile_to_jd`:

| ID | Pair | Expected | Run 1 | Run 2 | Run 3 | Mean | StdDev | Spread |
|---|---|---|---:|---:|---:|---:|---:|---:|
| P01 | Python FastAPI Strong Match | High | 93% | 80% | 88% | 87.0% | 5.35 | 13 |
| P02 | MERN Stack Strong Match | High | 80% | 76% | 76% | 77.3% | 1.89 | 4 |
| P03 | Skills-Only Listed vs Practical | Medium | 40% | 40% | 35% | 38.3% | 2.36 | 5 |
| P04 | AI RAG Engineer Match | High | 96% | 96% | 81% | 91.0% | 7.07 | 15 |
| P05 | Domain Mismatch (Frontend -> Embedded C) | Low | 0% | 0% | 0% | 0.0% | 0.00 | 0 |
| P06 | Data Analyst Match | High | 93% | 85% | 93% | 90.3% | 3.77 | 8 |
| P07 | Java Spring vs Python FastAPI | Low-Medium | 15% | 15% | 15% | 15.0% | 0.00 | 0 |
| P08–P10 | Remaining pairs in `data/eval/pairs.json` | — | — | — | — | — | — | — |

- **Average run-to-run StdDev (`P01`–`P07`):** `2.92` (`P08`–`P10` hit Groq's 200k tokens-per-day free-tier cap during the live run; re-run `python scripts/run_eval.py` once daily quota resets).
- **Tailor sourcing audit:** Both the live Master Profile run (`FastAPI` → `ownexa.md`, `React` → `bloodlink.md`, `Kubernetes` → `gaps`) and `tests/test_master_profile.py` confirmed **0 bullets lacking a source**.

---

## Limitations

- **LLM non-determinism:** Even at `temperature=0`, LLM JSON scoring can vary by several points between runs (as shown in the variance table above); treat match scores as directional estimates, not automated rejection rules.
- **Exact-phrase evidence classifier:** `classify_skill_evidence` checks exact boundary-matched skill phrases in experience/projects—if the JD analyzer groups skills into a compound string (e.g. `"React, TypeScript"`), exact phrase matching can miss individual skills.
- **Scanned PDFs:** PyMuPDF extracts embedded text only; image-only/scanned PDFs return a friendly `400` error asking for a text-selectable PDF or DOCX.
- **Single-tenant local defaults:** Out of the box, SQLite and rate-limit counters are single-instance in-process stores (suitable for solo use or small free-tier deployments).

---

## Upstream Credit & What Changed vs Upstream

Forked from **[1930Saurabh/Resume-JD-Compare-AI](https://github.com/1930Saurabh/Resume-JD-Compare-AI)**.

### What I Changed vs Upstream
- **API-first refactoring:** Moved all business logic into a pure service layer (`app/services/*`) with Pydantic request/response schemas under `/api/*`, consistent `{"error", "detail"}` error shapes, and `app/core/config.py` (`BaseSettings`).
- **Swappable LLM client:** Replaced import-time `groq.Groq(...)` initialization with a lazy, timeout-guarded `openai.OpenAI` client (`GROQ_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`).
- **React + Tailwind frontend (`frontend/`):** Replaced Streamlit coupling with a Vite + React + TypeScript + Tailwind + React Router + TanStack Query UI featuring `WindowCard` styling.
- **Fake/Scam JD Detector (`app/services/scam/`):** Added 9 deterministic regex/heuristic rules + verbatim-quote-verified LLM inspection + `0–100` risk scoring (`POST /api/scam-check`).
- **Master Profile & Zero-Fabrication Tailor (`app/services/profile/`):** Added a dedicated `master_profile` Qdrant collection with deterministic UUIDv5 chunk IDs, similarity-threshold gap detection, prompt-injection sanitization, and source/number verification (`POST /api/profile/tailor`).
- **SQLite Application Tracker (`app/db/` + `app/services/tracker/`):** Added `applications` and `status_history` tables, Kanban/Table UI, deadline tracking, and full CRUD REST routes.
- **9-Tool FastMCP Server (`app/mcp/server.py`):** Added a `stdio` MCP server reusing the exact service layers with `stderr`/file structured logging and `docs/mcp_test_prompts.md`.
- **Production Safety & Docs:** Added per-IP + daily global rate limits, upload/JD caps, `DELETE /api/data` ("Delete all my data"), Docker/Vercel deployment configs (`docs/DEPLOY.md`), `docs/DEMO_SCRIPT.md`, `docs/INTERVIEW_PREP.md`, and 21 automated `pytest` tests.
