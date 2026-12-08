# Deployment and Operations

This guide describes the current deployment of ResumePilot AI and how it differs from local development.

## Current production architecture

The app is deployed on **Streamlit Community Cloud** with `frontend/app.py` as the entry point.

The Streamlit process imports backend modules directly and calls the Python services and LangGraph workflow in-process. The production Streamlit app does **not** send HTTP requests to a separately deployed FastAPI server.

External services used by the workflow:

- **Groq API:** LLM inference.
- **Qdrant Cloud:** vector storage and filtered evidence retrieval.

Sentence Transformers generates embeddings in the Streamlit application environment.

FastAPI remains in the codebase for local API development and testing; it is not a separately deployed production service in this setup.

## Streamlit Community Cloud setup

1. Push the repository to GitHub.
2. In Streamlit Community Cloud, create an app from the repository.
3. Select branch `main`.
4. Set the main file path to `frontend/app.py`.
5. Add the following under **App settings → Secrets**:

```toml
GROQ_API_KEY = "your_groq_api_key"
GROQ_MODEL = "openai/gpt-oss-20b"
QDRANT_URL = "https://your-cluster-url"
QDRANT_API_KEY = "your_qdrant_api_key"
```

6. Save and deploy. Subsequent pushes to the selected branch trigger an app update.
7. Test with a non-sensitive sample resume and a representative job description.

Do not commit `.env`, Streamlit secrets, API keys, or real resume files.

## Local development

Install the project dependencies:

```bash
uv sync
```

Create a root-level `.env`:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
QDRANT_URL=https://your-cluster-url
QDRANT_API_KEY=your_qdrant_api_key
# Optional local storage fallback:
QDRANT_PATH=./qdrant_data
```

Run the Streamlit app:

```bash
uv run streamlit run frontend/app.py
```

Optional local FastAPI development:

```bash
uv run uvicorn backend.main:app --reload
```

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `GROQ_API_KEY` | Yes for LLM features | Groq API authentication |
| `GROQ_MODEL` | Recommended | Model identifier; current configured value is `openai/gpt-oss-20b` |
| `QDRANT_URL` | Yes for Qdrant Cloud | Qdrant cluster URL |
| `QDRANT_API_KEY` | Yes for Qdrant Cloud | Qdrant authentication |
| `QDRANT_PATH` | Optional | Local Qdrant storage directory used when cloud credentials are not configured |

For Qdrant Cloud, set both `QDRANT_URL` and `QDRANT_API_KEY`. The current vector-store initialization falls back to local persistent storage when either cloud value is absent. In Streamlit Community Cloud, configure the cloud credentials in Streamlit Secrets; do not rely on the ephemeral local fallback for persistent production data.

## Troubleshooting

### App cannot import the backend package

The entry point is nested under `frontend/`. The app must add the repository root to Python's import path before importing `backend` modules. Keep the `PROJECT_ROOT` / `sys.path` setup in `frontend/app.py` above the backend imports.

### Qdrant reports that a payload index is missing

The `resume_evidence` collection uses a `candidate_id` filter. The vector-store initialization creates a keyword payload index for this field. Ensure the deployed app has the latest code and that its Qdrant credentials point to the intended cluster and collection. Do not delete or recreate the collection as a first troubleshooting step.

### Groq reports invalid or incomplete JSON

The matching service requests JSON output and needs enough completion tokens to finish the schema-conforming response. Check the configured model, prompt/output size, and completion-token budget if this occurs.

### Local Qdrant warning about payload indexes

The local Qdrant implementation may warn that payload indexes do not affect local filtering in the same way as server Qdrant. This warning does not prove that the Qdrant Cloud index is missing; verify against the configured cloud cluster.

### Deployment resource limits

The application loads embedding/model dependencies in the Streamlit environment. Large model downloads and inference may be constrained by the available memory and CPU. A successful deployment does not guarantee every large resume or workload will fit within the hosting resource limits.

## Operational security

- Rotate any API key that has been exposed.
- Keep secrets in Streamlit Secrets or a local ignored `.env` file.
- Never add credentials to Git, README examples, screenshots, or issue reports.
- Use synthetic or consented sample resumes for demos.
