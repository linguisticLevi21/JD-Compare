from langgraph.graph import END, START, StateGraph

from app.workflows.nodes import (
    analyze_job_node,
    extract_profile_node,
    index_resume_node,
    matching_node,
    retrieve_evidence_node,
    suggestions_node,
)
from app.workflows.state import ResumePilotState


def check_errors(state: ResumePilotState):
    return "stop" if state.get("errors") else "continue"


workflow = StateGraph(ResumePilotState)

workflow.add_node("extract_profile", extract_profile_node)
workflow.add_node("index_resume", index_resume_node)
workflow.add_node("analyze_job", analyze_job_node)
workflow.add_node("retrieve_evidence", retrieve_evidence_node)
workflow.add_node("match_resume", matching_node)
workflow.add_node("generate_suggestions", suggestions_node)

workflow.add_edge(START, "extract_profile")

workflow.add_conditional_edges(
    "extract_profile",
    check_errors,
    {"continue": "index_resume", "stop": END},
)
workflow.add_conditional_edges(
    "index_resume",
    check_errors,
    {"continue": "analyze_job", "stop": END},
)
workflow.add_conditional_edges(
    "analyze_job",
    check_errors,
    {"continue": "retrieve_evidence", "stop": END},
)
workflow.add_conditional_edges(
    "retrieve_evidence",
    check_errors,
    {"continue": "match_resume", "stop": END},
)
workflow.add_conditional_edges(
    "match_resume",
    check_errors,
    {"continue": "generate_suggestions", "stop": END},
)
workflow.add_edge("generate_suggestions", END)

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
