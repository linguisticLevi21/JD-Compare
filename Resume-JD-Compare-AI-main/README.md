# ResumePilot AI

An AI-powered resume and job-description analysis platform that helps job seekers understand role compatibility, identify evidence-backed skill gaps, and improve their resumes through advisory suggestions.

**Live app:** https://resume-jd-compare-ai.streamlit.app/

## Features

- **Resume parsing:** Extract candidate information from PDF and DOCX files.
- **Job description analysis:** Identify required and preferred skills, qualifications, experience, and responsibilities.
- **AI resume matching:** Generate an evidence-based compatibility score and explanation.
- **Skill evidence classification:** Distinguish demonstrated, listed, academic, and missing skills.
- **RAG evidence retrieval:** Embed resume chunks and retrieve relevant evidence from Qdrant.
- **Resume improvement suggestions:** Generate tailored summary, experience, and project suggestions.
- **Application email drafting:** Generate a personalized email draft; the app does not send it automatically.
- **LangGraph orchestration:** Coordinate the analysis workflow.
- **MCP integration:** Provide standardized tool access to selected resume and candidate information.
- **Technical analytics:** Track token usage, estimated model/API cost, and workflow metrics where available.

## Architecture

### Production deployment

The production app is deployed as a single Streamlit Community Cloud application. The Streamlit entry point imports and calls the Python backend services and LangGraph workflow directly. There is no separately hosted FastAPI service in the current production deployment.

```text
                 User
                  |
                  v
       Streamlit Community Cloud
          frontend/app.py
                  |
          Direct Python calls
                  |
                  v
       Backend services + LangGraph
          |          |          |
          v          v          v
      Resume      Groq LLM   RAG pipeline
      parsing                  |
                               v
                       Sentence Transformers
                               |
                               v
                         Qdrant Cloud
                  |
                  v
          Results + suggestions
```

**External services:** Groq provides LLM inference; Qdrant Cloud stores and retrieves vectorized resume evidence. These remain cloud services even though the application frontend and backend code run together on Streamlit Community Cloud.

### Local development

FastAPI remains part of the repository and can be run locally for API development and testing. The Streamlit app can also call the backend Python functions directly when run locally.

## Technology Stack

| Area | Technology |
|---|---|
| UI | Streamlit |
| Backend services / local API | Python, FastAPI |
| Workflow orchestration | LangGraph |
| LLM inference | Groq API (configured model: `openai/gpt-oss-20b`) |
| Embeddings | Sentence Transformers |
| Vector database | Qdrant |
| Data validation / schemas | Pydantic |
| Tool integration | Model Context Protocol (MCP) |
| Language | Python 3.12 |
| Package manager | uv |

## Project Structure

```text
resume_pilot/
├── backend/
│   ├── api/
│   ├── core/
│   ├── mcp_server/
│   ├── rag/
│   ├── repositories/
│   ├── schemas/
│   ├── services/
│   └── workflows/
├── frontend/
│   └── app.py
├── src/
├── data/
├── pyproject.toml
├── uv.lock
├── .env.example
└── README.md
```

## Run Locally

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- A Groq API key
- A Qdrant Cloud cluster and API key for cloud-backed vector storage (or configure local Qdrant storage for local experiments)

### 1. Clone the repository

```bash
git clone https://github.com/1930Saurabh/Resume-JD-Compare-AI.git
cd Resume-JD-Compare-AI
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Configure environment variables

Create a root-level `.env` file. Do not commit this file or share its values.

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b

# Use Qdrant Cloud:
QDRANT_URL=https://your-cluster-url
QDRANT_API_KEY=your_qdrant_api_key

# Optional local Qdrant path when cloud credentials are not configured:
QDRANT_PATH=./qdrant_data
```

The vector-store client uses Qdrant Cloud when both `QDRANT_URL` and `QDRANT_API_KEY` are set; otherwise it falls back to local Qdrant storage.

### 4. Run the Streamlit application

```bash
uv run streamlit run frontend/app.py
```

Open http://localhost:8501.

### 5. (Optional) Run the FastAPI service locally

For API development, run this in a separate terminal:

```bash
uv run uvicorn backend.main:app --reload
```

If the FastAPI entry point is enabled in your checkout, its interactive API documentation is available at http://127.0.0.1:8000/docs. The deployed Streamlit app does not depend on a separately hosted FastAPI server.

## Deploy to Streamlit Community Cloud

The current production deployment uses Streamlit Community Cloud.

1. Push the project to a GitHub repository.
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/).
3. Create a new app and select this repository and the `main` branch.
4. Set the **Main file path** to `frontend/app.py`.
5. In the app settings, open **Secrets** and add the values below using TOML syntax:

```toml
GROQ_API_KEY = "your_groq_api_key"
GROQ_MODEL = "openai/gpt-oss-20b"
QDRANT_URL = "https://your-cluster-url"
QDRANT_API_KEY = "your_qdrant_api_key"
```

6. Save the secrets and deploy. Streamlit installs dependencies from the repository's dependency configuration.
7. After deployment, upload a test resume and run an analysis to verify LLM and Qdrant connectivity.

Never commit API keys, paste them into source files, or include real credentials in screenshots or logs. If a key is exposed, revoke it and create a replacement.

For more detailed deployment and troubleshooting notes, see [DEPLOYMENT.md](DEPLOYMENT.md).

## AI Engineering Concepts Demonstrated

- LLM integration and prompt engineering
- Structured outputs and Pydantic validation
- Retrieval-Augmented Generation (RAG)
- Text embeddings and semantic search
- Vector database indexing and filtered retrieval
- LangGraph workflow orchestration
- Model Context Protocol (MCP)
- Evidence-grounded evaluation
- Token usage and estimated cost tracking
- Human-in-the-loop decision support

## Important Notes

- A missing skill means the submitted resume did not provide sufficient evidence; it does not prove the candidate lacks that skill.
- Resume suggestions are advisory. The user reviews and decides whether to use them.
- The original resume is not automatically modified.
- Match scores are estimates, not guarantees of interviews or employment.
- Application emails are drafts and are not automatically sent.
- The user decides whether to proceed with an application; the score is not an automatic rejection rule.

## Privacy and Disclaimer

This project is intended for educational, portfolio, and demonstration purposes. Resumes contain personal information. Only upload documents to a deployment you trust, and avoid using real personal data in public demos. Review the privacy, retention, and security settings of the hosting and external AI services you use.

## Author

**Saurabh Sinha**

Built as an AI engineering portfolio project.
