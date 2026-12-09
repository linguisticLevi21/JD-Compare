import json
import os
from pathlib import Path
import statistics
import sys
import tempfile
import time
from uuid import uuid4

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.rag.master_store import upsert_master_chunks  # noqa: E402
from app.rag.pipeline import analyze_resume_evidence, index_resume  # noqa: E402
from app.rag.vector_store import close_vector_store  # noqa: E402
from app.services.job_analyzer import analyze_job_description  # noqa: E402
from app.services.matcher import match_resume_to_job  # noqa: E402
from app.services.profile.documents import chunk_profile_document  # noqa: E402
from app.services.profile.tailor import tailor_profile_to_jd  # noqa: E402
from app.services.profile_extractor import extract_candidate_profile  # noqa: E402


def _run_with_backoff(fn, retries: int = 5):
    for attempt in range(retries):
        try:
            return fn()
        except Exception as exc:
            msg = str(exc)
            if "tokens per day" in msg.lower() or "tpd" in msg.lower():
                raise
            if "429" in msg or "rate" in msg.lower():
                wait_s = 12 * (attempt + 1)
                print(f"  [rate limit] sleeping {wait_s}s...", flush=True)
                time.sleep(wait_s)
                continue
            raise
    return fn()


def main() -> None:
    pairs_path = PROJECT_ROOT / "data" / "eval" / "pairs.json"
    pairs = json.loads(pairs_path.read_text(encoding="utf-8"))

    rows: list[dict] = []
    tailor_res = None
    unsourced_count = 0
    quota_note = ""

    with tempfile.TemporaryDirectory() as tmp_dir:
        os.environ["QDRANT_PATH"] = str(Path(tmp_dir) / "qdrant")
        os.environ["SQLITE_DB_PATH"] = str(Path(tmp_dir) / "eval.db")

        try:
            for pair in pairs:
                candidate_id = str(uuid4())
                candidate = _run_with_backoff(
                    lambda: extract_candidate_profile(pair["resume_text"])["profile"]
                )
                job = _run_with_backoff(
                    lambda: analyze_job_description(pair["jd_text"])["profile"]
                )
                index_resume(pair["resume_text"], candidate_id)
                reqs = list(dict.fromkeys(job.required_skills + job.preferred_skills))
                evidence = (
                    analyze_resume_evidence(reqs, candidate_id, limit=1)
                    if reqs
                    else {}
                )

                scores: list[int] = []
                for _ in range(3):
                    result = _run_with_backoff(
                        lambda: match_resume_to_job(
                            candidate, job, resume_evidence=evidence
                        )["result"]
                    )
                    scores.append(int(result.match_score))
                    time.sleep(0.3)

                mean_val = statistics.mean(scores)
                stdev_val = statistics.pstdev(scores)
                spread = max(scores) - min(scores)
                rows.append({
                    "id": pair["id"],
                    "label": pair["label"],
                    "expected": pair["expected_fit"],
                    "scores": scores,
                    "mean": round(mean_val, 1),
                    "stdev": round(stdev_val, 2),
                    "range": spread,
                })
                print(f"{pair['id']} {pair['label']}: {scores}", flush=True)

            sample_docs = {
                "backend_readme.md": (
                    "# Backend Service\n"
                    "Built FastAPI REST endpoints in Python with PostgreSQL and Pytest."
                ),
                "frontend_readme.md": (
                    "# Frontend App\n"
                    "Developed responsive React and Tailwind CSS UI components."
                ),
            }
            for fname, content in sample_docs.items():
                chunks = chunk_profile_document(content)
                upsert_master_chunks(fname, "project_readme", chunks)

            tailor_res = _run_with_backoff(
                lambda: tailor_profile_to_jd(
                    "Required: Python, FastAPI, React, and Kubernetes."
                )
            )
            unsourced_count = sum(1 for b in tailor_res.bullets if len(b.sources) == 0)
        except Exception as exc:
            quota_note = f"Stopped early due to API limit/error: {exc}"
            print(quota_note, flush=True)
        finally:
            close_vector_store()

    lines = [
        "| ID | Pair | Expected | Run 1 | Run 2 | Run 3 | Mean | StdDev | Spread |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        s1, s2, s3 = r["scores"]
        lines.append(
            f"| {r['id']} | {r['label']} | {r['expected']} | "
            f"{s1}% | {s2}% | {s3}% | {r['mean']}% | {r['stdev']} | {r['range']} |"
        )

    avg_stdev = round(statistics.mean(r["stdev"] for r in rows), 2) if rows else 0.0
    tailor_line = (
        f"Tailor bullets generated: {len(tailor_res.bullets)}, "
        f"Gaps detected: {len(tailor_res.gaps)}, "
        f"Bullets lacking a source: {unsourced_count}\n"
        if tailor_res is not None
        else f"Tailor step skipped ({quota_note})\n"
    )
    summary = (
        "\n".join(lines)
        + f"\n\nAverage run-to-run StdDev across {len(rows)} pairs: {avg_stdev}\n"
        + tailor_line
    )
    print("\n" + summary, flush=True)
    (PROJECT_ROOT / "data" / "eval" / "results.md").write_text(
        summary, encoding="utf-8"
    )


if __name__ == "__main__":
    main()
