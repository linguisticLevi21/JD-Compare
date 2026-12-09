# Deployment Guide

Deploy **PrepOps** using:
- **Qdrant Cloud** (Free Tier vector database)
- **Render** or **Railway** (Dockerized FastAPI backend)
- **Vercel** (React + Vite frontend)

> **Important Free-Tier Notes**
> 1. **Cold starts / sleeping:** Render and Railway free tiers put idle services to sleep after inactivity. The first request after sleep can take **30–60 seconds** while the container boots and loads `sentence-transformers/all-MiniLM-L6-v2`.
> 2. **CORS exact match:** The backend `FRONTEND_ORIGIN` environment variable must match your deployed Vercel URL **exactly** (including `https://` and no trailing slash, e.g. `https://prepops.vercel.app`). Mismatched origins will cause browser CORS errors.
> 3. **SQLite persistence on free tiers:** Ephemeral container filesystems reset on redeploy/sleep unless you attach a persistent disk/volume (e.g. Render Disk mounted at `/app/data` with `SQLITE_DB_PATH=/app/data/resumepilot.db`).

---

## Step 1: Set Up Qdrant Cloud (Free Tier)

1. Sign in at [cloud.qdrant.io](https://cloud.qdrant.io/) and create a **Free Tier** cluster.
2. Copy your **Cluster URL** (e.g. `https://xxxx-xxxx.us-east4-0.gcp.cloud.qdrant.io`) and generate an **API Key**.
3. Save both values for Step 2:
   - `QDRANT_URL`
   - `QDRANT_API_KEY`

*(The backend creates the `resume_evidence` and `master_profile` collections and payload indexes automatically on first use.)*

---

## Step 2: Deploy the Backend (Render or Railway)

### Option A: Render
1. Push this repository to GitHub.
2. In Render, click **New → Web Service** and connect the repository.
3. Set:
   - **Root Directory:** `Resume-JD-Compare-AI-main` (or `.` if promoted to repo root)
   - **Runtime:** `Docker`
   - **Health Check Path:** `/health`
4. Add Environment Variables:
   ```env
   GROQ_API_KEY=gsk_your_key_here
   LLM_BASE_URL=https://api.groq.com/openai/v1
   LLM_MODEL=openai/gpt-oss-20b
   QDRANT_URL=https://your-cluster.cloud.qdrant.io
   QDRANT_API_KEY=your_qdrant_api_key
   FRONTEND_ORIGIN=https://your-app.vercel.app
   SQLITE_DB_PATH=/app/data/resumepilot.db
   RATE_LIMIT_PER_IP_PER_MINUTE=10
   DAILY_GLOBAL_LLM_CAP=200
   ```
5. Deploy and confirm `https://your-backend.onrender.com/health` returns `{"status": "healthy", ...}` and `/docs` loads Swagger UI.

### Option B: Railway
1. Create a new project → **Deploy from GitHub repo** using `Dockerfile`.
2. Add the same environment variables above (Railway sets `PORT` automatically, which `Dockerfile` reads via `${PORT:-8000}`).
3. Optionally attach a Railway Volume mounted at `/app/data` so SQLite applications survive redeploys.

---

## Step 3: Deploy the Frontend (Vercel)

1. Import the same GitHub repository in [vercel.com](https://vercel.com/).
2. Set **Root Directory** to `frontend` (or `Resume-JD-Compare-AI-main/frontend`).
3. Framework preset: **Vite** (`frontend/vercel.json` handles SPA rewrites so `/analyze`, `/scam-check`, `/profile`, and `/applications` work on direct URL load).
4. Add Environment Variable:
   ```env
   VITE_API_URL=https://your-backend.onrender.com
   ```
   *(Never add `GROQ_API_KEY` or `QDRANT_API_KEY` to Vercel—only the backend holds API keys.)*
5. Deploy and copy your final Vercel domain (e.g. `https://prepops.vercel.app`).
6. Go back to Render/Railway and update `FRONTEND_ORIGIN` to that exact Vercel URL, then redeploy/restart the backend.

---

## Step 4: Local Docker Compose (Backend + Qdrant)

```powershell
cp .env.example .env
# Add GROQ_API_KEY to .env
docker compose up --build
```
- Backend API & Swagger: `http://localhost:8000/docs`
- Qdrant dashboard: `http://localhost:6333/dashboard`
- Local React dev server: `cd frontend && npm run dev` (`http://localhost:5173`)
