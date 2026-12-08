
from mcp.server.fastmcp import FastMCP

from backend.rag.pipeline import retrieve_resume_evidence
from backend.rag.vector_store import close_vector_store
from backend.repositories.candidate_repository import (
    get_candidate_profile,
)

# Initialize MCP server
mcp = FastMCP("ResumePilot")


@mcp.tool()
def search_resume_evidence(
    candidate_id: str,
    query: str,
    limit: int = 5,
) -> dict:
    """
    Search a candidate's indexed resume using semantic search.

    Args:
        candidate_id: Unique ID assigned when the resume was indexed.
        query: Skill, technology, or requirement to search for.
        limit: Maximum number of evidence chunks to return.
    """

    if not candidate_id.strip():
        raise ValueError("candidate_id cannot be empty.")

    if not query.strip():
        raise ValueError("query cannot be empty.")

    if not 1 <= limit <= 10:
        raise ValueError("limit must be between 1 and 10.")

    results = retrieve_resume_evidence(
        query=query,
        candidate_id=candidate_id,
        limit=limit,
    )

    return {
        "candidate_id": candidate_id,
        "query": query,
        "total_results": len(results),
        "evidence": results,
    }


@mcp.tool()
def get_candidate_profile_tool(candidate_id: str) -> dict:
    """
    Retrieve a candidate's structured resume profile.

    Args:
        candidate_id: Unique ID assigned to the candidate.
    """

    if not candidate_id.strip():
        raise ValueError("candidate_id cannot be empty.")

    profile = get_candidate_profile(candidate_id)

    if profile is None:
        return {
            "success": False,
            "message": "Candidate profile not found.",
            "candidate_id": candidate_id,
        }

    return {
        "success": True,
        "candidate_id": candidate_id,
        "candidate_profile": profile,
    }


@mcp.resource("resumepilot://architecture")
def get_architecture() -> str:
    """Describe the ResumePilot AI architecture."""

    return """
ResumePilot AI Architecture

1. Frontend:
   Streamlit user interface.

2. Backend:
   FastAPI application.

3. AI Workflow:
   LangGraph orchestrates profile extraction,
   job analysis, evidence retrieval, matching,
   and resume suggestions.

4. LLM:
   Groq API with configurable model.

5. RAG:
   Sentence Transformers generate embeddings.
   Qdrant stores and retrieves resume chunks.

6. MCP:
   Exposes ResumePilot capabilities as
   discoverable tools and resources.
"""


@mcp.prompt()
def resume_evidence_analysis(requirement: str) -> str:
    """Generate instructions for evaluating resume evidence."""

    return f"""
Evaluate the candidate's resume evidence for:

{requirement}

Distinguish between:
- Demonstrated experience
- Skills listed without practical evidence
- Academic evidence
- Missing evidence

Never invent candidate experience or qualifications.
"""


if __name__ == "__main__":
    try:
        mcp.run(transport="stdio")
    finally:
        close_vector_store()