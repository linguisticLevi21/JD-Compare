# PrepOps — 2-Minute Demo Script

**Total runtime:** ~2:00  
**Setup before recording:**
- Backend running on `http://127.0.0.1:8000` (`uvicorn app.main:app`)
- React frontend running on `http://127.0.0.1:5173` (`npm run dev`)
- Have one PDF/DOCX resume ready and 2–3 project README `.md` files ready.

---

## Scene 1 — The Problem & Landing View (0:00 – 0:20)
- **Screen:** Browser on `http://127.0.0.1:5173/analyze` showing the `#001522` navy canvas, `PrepOps` navbar (`Analyze`, `Scam Check`, `Master Profile`, `Applications`), and flat `WindowCard` UI.
- **Narration:** *"Job hunting and campus placements are chaos: you're guessing why your resume got rejected, dodging fake WhatsApp job posts, tailoring bullets without inventing skills, and losing track of deadlines across spreadsheets. PrepOps unifies all four into one evidence-first workspace."*

## Scene 2 — Scam Check Before Applying (0:20 – 0:45)
- **Action:** Click **Scam Check** in the navbar (or paste a JD in Analyze and click **Scam check**). Click **Load scam example** (`"pay Rs 2000 registration fee, contact on WhatsApp... Apply in 2 hours"`) and click **Check for Scam Signals**.
- **Screen:** Red `ScoreRing` (`Likely scam`), severity badges (`HIGH`, `MEDIUM`), `source: rule` vs `source: llm`, and exact highlighted lines inside the JD.
- **Narration:** *"Before spending time tailoring, we run deterministic rules plus a verbatim-verified LLM pass. Any LLM flag whose quote isn't a character-for-character substring of the JD is dropped."*

## Scene 3 — Resume vs JD Analysis & Application Kit (0:45 – 1:15)
- **Action:** Switch to **Analyze**, drop in a resume PDF, paste a real Full-Stack/Backend JD, and click **Analyze My Resume**. Briefly click through **Improve My Resume**, **Skill Gaps**, and **Technical Analysis** (showing Qdrant chunks + token usage/cost). Click **Save to tracker** and save with a deadline.
- **Narration:** *"Under the hood, LangGraph extracts profiles, indexes resume sections into Qdrant, and separates skills that are actually demonstrated in projects from skills that are merely listed. One click saves the role, score, and deadline into SQLite."*

## Scene 4 — Zero-Fabrication Master Profile Tailoring (1:15 – 1:40)
- **Action:** Navigate to **Master Profile**, upload 2–3 project README `.md` files into the `master_profile` Qdrant collection, paste a JD requiring `FastAPI`, `React`, and `Kubernetes`, and click **Generate Grounded Bullets**. Expand **Source** on a bullet, then point to **Gaps**.
- **Narration:** *"Unlike generic AI writers, PrepOps retrieves evidence per requirement. Supported skills get bullets with expandable source snippets; missing skills like Kubernetes fall below the similarity threshold and become explicit Gaps instead of hallucinations."*

## Scene 5 — Kanban Tracker & Claude MCP (1:40 – 2:00)
- **Action:** Navigate to **Applications**, show the **Upcoming Deadlines** strip, drag a card from `Saved` to `Interview`, and switch briefly to **Table** view. Optionally show Claude Desktop / MCP Inspector answering *"What deadlines do I have this week?"*
- **Narration:** *"Every status drag persists in SQLite with full status history—even if Qdrant is offline. And all 9 backend capabilities are exposed over MCP stdio so Claude Desktop can check deadlines, scan JDs, or draft polite follow-ups directly from the same service layer."*
