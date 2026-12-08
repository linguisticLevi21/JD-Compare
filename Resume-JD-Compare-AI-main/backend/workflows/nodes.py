
import time
from uuid import uuid4

from backend.workflows.state import ResumePilotState

from backend.services.profile_extractor import extract_candidate_profile
from backend.services.job_analyzer import analyze_job_description
from backend.services.matcher import match_resume_to_job
from backend.services.suggestion_generator import generate_resume_suggestions

from backend.rag.pipeline import (
    index_resume,
    analyze_resume_evidence,
)
from backend.repositories.candidate_repository import (
    save_candidate_profile,
)



def record_metrics(
    state: ResumePilotState,
    node_name: str,
    start_time: float,
    additional_metrics: dict | None = None,
) -> dict:
    """Record node execution metrics and aggregate LLM usage."""

    metrics = dict(state.get("metrics", {}))

    node_metrics = {
        "execution_time_ms": round(
            (time.perf_counter() - start_time) * 1000, 2
        )
    }

    if additional_metrics:
        node_metrics.update(additional_metrics)

    metrics[node_name] = node_metrics

    # Collect usage data from all LLM nodes.
    usage_nodes = [
        value
        for key, value in metrics.items()
        if key != "usage_summary"
        and isinstance(value, dict)
        and "input_tokens" in value
    ]

    input_tokens = sum(
        node.get("input_tokens", 0) for node in usage_nodes
    )

    output_tokens = sum(
        node.get("output_tokens", 0) for node in usage_nodes
    )

    total_tokens = sum(
        node.get("total_tokens", 0) for node in usage_nodes
    )

    # Avoid presenting an incomplete cost as the total cost.
    costs = [
        node.get("estimated_cost_usd")
        for node in usage_nodes
    ]

    all_costs_available = (
        len(costs) > 0 and all(cost is not None for cost in costs)
    )

    estimated_cost = (
        round(sum(costs), 8)
        if all_costs_available
        else None
    )

    models = sorted({
        node["model"]
        for node in usage_nodes
        if node.get("model")
    })

    metrics["usage_summary"] = {
        "llm_calls": len(usage_nodes),
        "models": models,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "estimated_cost_usd": estimated_cost,
    }

    return metrics




def extract_profile_node(state: ResumePilotState) -> dict:
    """Extract candidate profile and record LLM usage."""

    start_time = time.perf_counter()

    resume_text = state.get("resume_text", "")

    if not resume_text.strip():
        return {"errors": ["Resume text is empty."]}

    try:
        extraction = extract_candidate_profile(resume_text)

        result = extraction["profile"]
        usage = extraction["usage"]

        if hasattr(result, "model_dump"):
            result = result.model_dump()

        return {
            "candidate_profile": result,
            "metrics": record_metrics(
                state,
                "extract_profile",
                start_time,
                usage,
            ),
        }

    except Exception as error:
        return {
            "errors": [f"Profile extraction failed: {error}"]
        }



def index_resume_node(state: ResumePilotState) -> dict:
    """Chunk the resume, generate embeddings and index it in Qdrant."""

    start_time = time.perf_counter()

    try:
        candidate_id = state.get("candidate_id") or str(uuid4())

        result = index_resume(
            resume_text=state["resume_text"],
            candidate_id=candidate_id,
        )
        # Save structured candidate profile.
        save_candidate_profile(
            candidate_id=candidate_id,
            candidate_profile=state["candidate_profile"],
        )

        return {
            "candidate_id": candidate_id,
            "metrics": record_metrics(
                state,
                "index_resume",
                start_time,
                {
                    "candidate_id": candidate_id,
                    "total_chunks": result["total_chunks"],
                    "status": result["status"],
                    "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
                    "vector_database": "Qdrant",
                    "vector_dimensions": 384,
                },
            ),
        }

    except Exception as error:
        return {
            "errors": [f"Resume indexing failed: {error}"]
        }



def analyze_job_node(state: ResumePilotState) -> dict:
    """Analyze job description and record LLM usage."""

    start_time = time.perf_counter()

    job_description = state.get("job_description", "")

    if not job_description.strip():
        return {"errors": ["Job description is empty."]}

    try:
        analysis = analyze_job_description(job_description)

        result = analysis["profile"]
        usage = analysis["usage"]

        if hasattr(result, "model_dump"):
            result = result.model_dump()

        return {
            "job_profile": result,
            "metrics": record_metrics(
                state,
                "analyze_job",
                start_time,
                usage,
            ),
        }

    except Exception as error:
        return {
            "errors": [f"Job analysis failed: {error}"]
        }


def retrieve_evidence_node(state: ResumePilotState) -> dict:
    """Retrieve resume evidence for individual job requirements."""

    start_time = time.perf_counter()

    try:
        candidate_id = state["candidate_id"]
        job_profile = state["job_profile"]

        required_skills = job_profile.get("required_skills", [])
        preferred_skills = job_profile.get("preferred_skills", [])

        # Retrieve evidence for both required and preferred skills.
        requirements = list(dict.fromkeys(
            required_skills + preferred_skills
        ))

        evidence = analyze_resume_evidence(
            job_requirements=requirements,
            candidate_id=candidate_id,
            limit=1,
        )

        evidence_count = sum(
            len(items) for items in evidence.values()
        )

        return {
            "resume_evidence": evidence,
            "metrics": record_metrics(
                state,
                "retrieve_evidence",
                start_time,
                {
                    "requirements_searched": len(requirements),
                    "evidence_chunks_retrieved": evidence_count,
                    "retrieval_limit_per_requirement": 1,
                    "vector_database": "Qdrant",
                },
            ),
        }

    except Exception as error:
        return {
            "errors": [f"Evidence retrieval failed: {error}"]
        }


def matching_node(state: ResumePilotState) -> dict:
    """Match resume to job and record LLM usage."""

    start_time = time.perf_counter()

    try:
        matching = match_resume_to_job(
            state["candidate_profile"],
            state["job_profile"],
            resume_evidence=state.get("resume_evidence", {}),
        )

        result = matching["result"]
        usage = matching["usage"]

        if hasattr(result, "model_dump"):
            result = result.model_dump()

        return {
            "matching_result": result,
            "metrics": record_metrics(
                state,
                "match_resume",
                start_time,
                usage,
            ),
        }

    except Exception as error:
        return {
            "errors": [f"Resume matching failed: {error}"]
        }




def suggestions_node(state: ResumePilotState) -> dict:
    """Generate resume suggestions and record LLM usage."""

    start_time = time.perf_counter()

    try:
        generated = generate_resume_suggestions(
            state["candidate_profile"],
            state["job_profile"],
            state["matching_result"],
            resume_evidence=state.get("resume_evidence", {}),
        )

        result = generated["result"]
        usage = generated["usage"]

        if hasattr(result, "model_dump"):
            result = result.model_dump()

        return {
            "suggestions": result,
            "metrics": record_metrics(
                state,
                "generate_suggestions",
                start_time,
                usage,
            ),
        }

    except Exception as error:
        return {
            "errors": [f"Suggestion generation failed: {error}"]
        }





