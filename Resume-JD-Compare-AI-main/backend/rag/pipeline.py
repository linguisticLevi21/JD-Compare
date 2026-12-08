
from backend.rag.chunking import chunk_resume
from backend.rag.vector_store import (
    store_resume_chunks,
    search_resume_evidence,
    delete_candidate_chunks,
)


def index_resume(
    resume_text: str,
    candidate_id: str,
) -> dict:
    """
    Process a resume and store its chunks in Qdrant.
    """

    if not resume_text.strip():
        raise ValueError("Resume text cannot be empty.")

    if not candidate_id.strip():
        raise ValueError("Candidate ID cannot be empty.")

    # Step 1: Split resume into chunks
    chunks = chunk_resume(resume_text)

    if not chunks:
        raise ValueError("No resume chunks were generated.")

    # Step 2: Remove previous indexed version
    delete_candidate_chunks(candidate_id)

    # Step 3: Generate embeddings and store in Qdrant
    stored_count = store_resume_chunks(
        chunks=chunks,
        candidate_id=candidate_id,
    )

    return {
        "candidate_id": candidate_id,
        "total_chunks": stored_count,
        "status": "indexed",
    }


def retrieve_resume_evidence(
    query: str,
    candidate_id: str,
    limit: int = 5,
) -> list[dict]:
    """
    Retrieve resume evidence relevant to a job requirement.
    """

    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    return search_resume_evidence(
        query=query,
        candidate_id=candidate_id,
        limit=limit,
    )


def analyze_resume_evidence(
    job_requirements: list[str],
    candidate_id: str,
    limit: int = 3,
) -> dict:
    """
    Retrieve relevant resume evidence for each job requirement.
    """

    evidence_by_requirement = {}

    for requirement in job_requirements:
        evidence = retrieve_resume_evidence(
            query=requirement,
            candidate_id=candidate_id,
            limit=limit,
        )

        evidence_by_requirement[requirement] = evidence

    return evidence_by_requirement
