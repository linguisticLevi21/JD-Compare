
from langgraph.graph import StateGraph, START, END

from backend.workflows.state import ResumePilotState

from backend.workflows.nodes import (
    extract_profile_node,
    index_resume_node,
    analyze_job_node,
    retrieve_evidence_node,
    matching_node,
    suggestions_node,
)


# Check whether the workflow should continue.
def check_errors(state: ResumePilotState):
    return "stop" if state.get("errors") else "continue"


# Create the graph.
workflow = StateGraph(ResumePilotState)


# Register all workflow nodes.
workflow.add_node("extract_profile", extract_profile_node)
workflow.add_node("index_resume", index_resume_node)
workflow.add_node("analyze_job", analyze_job_node)
workflow.add_node("retrieve_evidence", retrieve_evidence_node)
workflow.add_node("match_resume", matching_node)
workflow.add_node("generate_suggestions", suggestions_node)


# 1. Extract candidate profile.
workflow.add_edge(START, "extract_profile")

workflow.add_conditional_edges(
    "extract_profile",
    check_errors,
    {
        "continue": "index_resume",
        "stop": END,
    },
)


# 2. Index resume in Qdrant.
workflow.add_conditional_edges(
    "index_resume",
    check_errors,
    {
        "continue": "analyze_job",
        "stop": END,
    },
)


# 3. Analyze job description.
workflow.add_conditional_edges(
    "analyze_job",
    check_errors,
    {
        "continue": "retrieve_evidence",
        "stop": END,
    },
)


# 4. Retrieve relevant resume evidence.
workflow.add_conditional_edges(
    "retrieve_evidence",
    check_errors,
    {
        "continue": "match_resume",
        "stop": END,
    },
)


# 5. Perform evidence-grounded matching.
workflow.add_conditional_edges(
    "match_resume",
    check_errors,
    {
        "continue": "generate_suggestions",
        "stop": END,
    },
)


# 6. Generate resume improvement suggestions.
workflow.add_edge("generate_suggestions", END)


# Compile the graph.
resume_pilot_graph = workflow.compile()


def run_resume_pilot(
    resume_text: str,
    job_description: str,
    candidate_id: str | None = None,
):
    """Execute the complete ResumePilot analysis workflow."""

    initial_state: ResumePilotState = {
        "resume_text": resume_text,
        "job_description": job_description,
        "errors": [],
        "metrics": {},
    }

    if candidate_id:
        initial_state["candidate_id"] = candidate_id

    return resume_pilot_graph.invoke(initial_state)
