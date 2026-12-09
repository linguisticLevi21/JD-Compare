import streamlit as st
import json
import html
import os
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="ResumePilot AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded" if not os.getenv("GROQ_API_KEY") else "collapsed"
)

cloud_secrets = {}

try:
    for key in ("GROQ_API_KEY", "GROQ_MODEL", "QDRANT_URL", "QDRANT_API_KEY"):
        if key in st.secrets:
            cloud_secrets[key] = st.secrets[key]
except Exception:
    pass

for key, value in cloud_secrets.items():
    os.environ[key] = str(value)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.core.llm import DEFAULT_GROQ_MODEL
from backend.services.resume_parser import parse_resume
from backend.workflows.graph import run_resume_pilot
from backend.services.email_generator import generate_application_email

# ---------------- SESSION STATE ----------------

if "analysis" not in st.session_state:
    st.session_state.analysis = None

if "recruitment_email" not in st.session_state:
    st.session_state.recruitment_email = ""

if "generated_application_email" not in st.session_state:
    st.session_state.generated_application_email = None


# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>
    .stApp {
        background: #f7f8fc;
    }

    .block-container {
        max-width: 1250px;
        padding: 2rem 2rem 3rem 2rem;
    }

    .brand {
        font-size: 26px;
        font-weight: 850;
        color: #3730a3;
        letter-spacing: -1px;
    }

    .hero {
        background: linear-gradient(120deg, #312e81, #6366f1);
        padding: 34px;
        border-radius: 18px;
        color: white;
        margin: 20px 0 28px 0;
    }

    .hero h1 {
        color: white;
        font-size: 32px;
        margin: 0 0 8px 0;
    }

    .hero p {
        color: #e0e7ff;
        font-size: 15px;
        margin: 0;
    }

    .metric-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 14px;
        padding: 20px;
        min-height: 125px;
    }

    .metric-label {
        color: #64748b;
        font-size: 13px;
        font-weight: 650;
    }

    .metric-value {
        color: #111827;
        font-size: 29px;
        font-weight: 850;
        margin-top: 10px;
    }

    .metric-sub {
        color: #64748b;
        font-size: 12px;
        margin-top: 5px;
    }

    .section-heading {
        font-size: 21px;
        font-weight: 750;
        color: #111827;
        margin: 18px 0 12px 0;
    }

    .skill-chip {
        display: inline-block;
        padding: 8px 12px;
        margin: 4px;
        border-radius: 8px;
        font-size: 12px;
        font-weight: 650;
    }

    .matched {
        background: #dcfce7;
        color: #166534;
    }

    .partial {
        background: #fef3c7;
        color: #92400e;
    }

    .missing {
        background: #fee2e2;
        color: #991b1b;
    }

    .action-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 13px;
        padding: 19px;
        margin-bottom: 12px;
    }

    .action-title {
        color: #312e81;
        font-size: 15px;
        font-weight: 750;
        margin-bottom: 8px;
    }

    .muted {
        color: #64748b;
        font-size: 13px;
    }

    div.stButton > button[kind="primary"] {
        background: #4f46e5;
        border: none;
        border-radius: 10px;
        font-weight: 700;
        min-height: 43px;
    }

    div.stButton > button[kind="primary"]:hover {
        background: #3730a3;
        border: none;
    }

    [data-testid="stMetric"] {
        background: white;
        padding: 16px;
        border: 1px solid #e5e7eb;
        border-radius: 12px;
    }

    div[data-testid="stTabs"] button {
        font-weight: 650;
    }

    .stProgress > div > div > div > div {
        background-color: #4f46e5;
    }

    footer {
        visibility: hidden;
    }
</style>
""", unsafe_allow_html=True)


# ---------------- HELPER FUNCTIONS ----------------

def safe_text(value):
    return html.escape(str(value)).replace("\n", "<br>")


def metric_card(label, value, subtitle):
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{html.escape(str(label))}</div>
        <div class="metric-value">{html.escape(str(value))}</div>
        <div class="metric-sub">{html.escape(str(subtitle))}</div>
    </div>
    """, unsafe_allow_html=True)


def skill_chips(items, style):
    if not items:
        st.caption("No information available.")
        return

    chips = "".join(
        f'<span class="skill-chip {style}">{html.escape(str(item))}</span>'
        for item in items
    )

    st.markdown(chips, unsafe_allow_html=True)


def action_card(title, description, content):
    st.markdown(f"""
    <div class="action-card">
        <div class="action-title">{safe_text(title)}</div>
        <div class="muted">{safe_text(description)}</div>
        <div style="margin-top:12px;color:#334155;font-size:14px;">
            {content}
        </div>
    </div>
    """, unsafe_allow_html=True)


# ---------------- SIDEBAR CONFIGURATION ----------------

with st.sidebar:
    st.markdown("### Configuration")
    st.caption(
        "Keys entered here apply to this running session. "
        "You can also configure them in a `.env` file."
    )
    groq_api_key_input = st.text_input(
        "Groq API Key",
        value=os.getenv("GROQ_API_KEY", ""),
        type="password",
        placeholder="gsk_...",
    )
    if groq_api_key_input.strip():
        os.environ["GROQ_API_KEY"] = groq_api_key_input.strip()

    groq_model_input = st.text_input(
        "Groq Model",
        value=os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL),
    )
    if groq_model_input.strip():
        os.environ["GROQ_MODEL"] = groq_model_input.strip()

    vector_mode = (
        "Qdrant Cloud"
        if os.getenv("QDRANT_URL") and os.getenv("QDRANT_API_KEY")
        else f"Local Qdrant ({os.getenv('QDRANT_PATH', './qdrant_data')})"
    )
    st.info(f"Vector Store: {vector_mode}")

if not os.getenv("GROQ_API_KEY"):
    st.warning(
        "GROQ_API_KEY is not set yet. Open the sidebar (top-left arrow) to paste "
        "your Groq API key for this session, or add it to `Resume-JD-Compare-AI-main/.env`."
    )

# ---------------- HEADER ----------------

header_col1, header_col2 = st.columns([3, 1])

with header_col1:
    st.markdown(
        '<div class="brand">🎯 ResumePilot AI</div>',
        unsafe_allow_html=True
    )
    st.caption("Your AI-powered job application companion")

with header_col2:
    st.markdown(
        "<div style='text-align:right;color:#64748b;"
        "padding-top:12px;font-size:13px;'>"
        "AI Career Assistant</div>",
        unsafe_allow_html=True
    )

st.markdown("""
<div class="hero">
    <h1>Get closer to your next opportunity.</h1>
    <p>Understand job requirements, improve your resume,
    identify skill gaps and prepare a stronger application.</p>
</div>
""", unsafe_allow_html=True)


# ---------------- INPUT SECTION ----------------

st.markdown(
    '<div class="section-heading">Start a new analysis</div>',
    unsafe_allow_html=True
)

col1, col2 = st.columns(2)

with col1:
    resume_file = st.file_uploader(
        "Upload your resume",
        type=["pdf", "docx"],
        help="Upload your latest PDF or DOCX resume."
    )

with col2:
    job_description = st.text_area(
        "Paste job description",
        height=190,
        placeholder="Paste the complete LinkedIn job description..."
    )

analyze = st.button(
    "🚀 Analyze My Resume",
    type="primary",
    use_container_width=True
)


# ---------------- ANALYSIS WORKFLOW ----------------

if analyze:

    if not resume_file:
        st.error("Please upload your resume.")
        st.stop()

    if not job_description.strip():
        st.error("Please paste a job description.")
        st.stop()

    st.session_state.analysis = None

    try:
        progress = st.progress(0, text="Starting analysis...")

        # Step 1: Parse the uploaded resume locally.
        with st.spinner("Extracting resume content..."):
            suffix = os.path.splitext(resume_file.name)[1].lower()
            temp_path = None

            try:
                with tempfile.NamedTemporaryFile(
                    delete=False,
                    suffix=suffix
                ) as temp_file:
                    temp_file.write(resume_file.getvalue())
                    temp_path = temp_file.name

                resume_text = parse_resume(temp_path)

            finally:
                if temp_path and os.path.exists(temp_path):
                    os.remove(temp_path)

        progress.progress(20, text="Resume extracted")

        # Step 2: Run LangGraph directly.
        with st.spinner("Running ResumePilot AI workflow..."):
            workflow_result = run_resume_pilot(
                resume_text=resume_text,
                job_description=job_description,
            )

            if workflow_result.get("errors"):
                raise ValueError(
                    "; ".join(workflow_result["errors"])
                )

            candidate = workflow_result.get("candidate_profile")
            job = workflow_result.get("job_profile")
            matching = workflow_result.get("matching_result")
            suggestions = workflow_result.get("suggestions")
            metrics = workflow_result.get("metrics", {})

        progress.progress(100, text="LangGraph workflow completed")

        st.session_state.analysis = {
            "candidate": candidate,
            "job": job,
            "matching": matching,
            "suggestions": suggestions,
            "metrics": metrics
        }

        st.success("Your personalized job analysis is ready!")

    except Exception as error:
        st.error(f"Analysis failed: {error}")

    except requests.exceptions.ConnectionError:
        st.error(
            "Cannot connect to the backend. "
            "Make sure FastAPI is running on port 8000."
        )

    except requests.exceptions.HTTPError as error:
        try:
            detail = error.response.json().get("detail", str(error))
        except Exception:
            detail = str(error)

        st.error(f"API Error: {detail}")

    except Exception as error:
        st.error(f"Something went wrong: {error}")


# ---------------- RESULTS ----------------

if st.session_state.analysis:

    data = st.session_state.analysis

    candidate = data["candidate"]
    job = data["job"]
    matching = data["matching"]
    suggestions = data["suggestions"]
    metrics = data.get("metrics", {})

    matched = matching.get("matched_skills", [])
    partial = matching.get("partially_matched_skills", [])
    missing = matching.get("missing_skills", [])

    total_assessed = len(matched) + len(partial) + len(missing)

    score = max(
        0,
        min(100, int(matching.get("match_score", 0)))
    )

    st.divider()

    # ---------------- JOB OVERVIEW ----------------

    st.markdown("### Your job analysis")

    col1, col2 = st.columns([3, 1])

    with col1:
        st.subheader(job.get("job_title") or "Job Position")
        st.caption(
            f"{job.get('company') or 'Company not specified'}"
            f"  ·  {job.get('location') or 'Location not specified'}"
        )

    with col2:
        st.caption("Your profile")
        st.markdown(f"**{candidate.get('name', 'Candidate')}**")

    # ---------------- METRICS ----------------

    st.markdown("### Your compatibility")

    m1, m2, m3, m4 = st.columns(4)

    with m1:
        metric_card(
            "Match Score",
            f"{score}%",
            "AI-estimated compatibility"
        )

    with m2:
        metric_card(
            "Skills Matched",
            f"{len(matched)}/{total_assessed}",
            "Skills with resume evidence"
        )

    with m3:
        metric_card(
            "Partial Matches",
            len(partial),
            "Evidence can be strengthened"
        )

    with m4:
        metric_card(
            "Skill Gaps",
            len(missing),
            "No clear resume evidence"
        )

    st.progress(score / 100)

    st.caption(
        "This is an AI estimate, not a hiring prediction. "
        "Missing evidence does not necessarily mean you lack a skill."
    )

    # ---------------- FOUR TABS ONLY ----------------

    improve_tab, gaps_tab, application_tab, profile_tab, technical_tab = st.tabs([
        "🚀 Improve My Resume",
        "🧩 Skill Gaps",
        "✉️ Application Kit",
        "👤 My Profile",
        "⚙️ Technical Analysis"
    ])

    # ---------------- IMPROVE RESUME ----------------

    with improve_tab:

        st.markdown("### Make your resume stronger for this job")

        st.caption(
            "Use these suggestions to manually update your resume. "
            "Your original document is never modified."
        )

        with st.container(border=True):
            st.markdown("#### 1. Professional Summary")

            summary = suggestions.get("summary_suggestion", "")
            st.write(summary)

            st.caption(
                "Suggested replacement text. Review it for accuracy "
                "before using it."
            )

            st.code(summary, language="text")

            st.button(
                "Copy summary",
                key="copy_summary",
                on_click=st.write,
                args=(summary,)
            )

        with st.container(border=True):
            st.markdown("#### 2. Skills to Highlight")

            skill_chips(
                suggestions.get("skills_to_highlight", []),
                "matched"
            )

            st.caption(
                "Highlight only the skills you genuinely possess."
            )

        with st.container(border=True):
            st.markdown("#### 3. Improve Experience Descriptions")

            for index, item in enumerate(
                suggestions.get("experience_improvements", []), 1
            ):
                st.markdown(f"**Suggestion {index}**")
                st.write(item)
                st.divider()

            st.warning(
                "Use rewritten experience statements only when "
                "they accurately describe your actual work."
            )

        with st.container(border=True):
            st.markdown("#### 4. Projects You Could Build")

            st.caption(
                "These are future project ideas, not completed experience."
            )

            for item in suggestions.get("project_suggestions", []):
                st.write(f"• {item}")

        with st.container(border=True):
            st.markdown("#### 5. General Recommendations")

            for item in suggestions.get("general_recommendations", []):
                st.write(f"• {item}")

    # ---------------- SKILL GAPS ----------------

    with gaps_tab:

        st.markdown("### Understand and close your skill gaps")

        st.caption(
            "A missing skill means your resume doesn't contain "
            "clear evidence of it."
        )

        if missing:
            st.markdown(
                f"#### Skills not found in your resume · {len(missing)}"
            )

            cols = st.columns(2)

            for index, skill in enumerate(missing):
                with cols[index % 2]:
                    st.markdown(
                        f"🔴 **{skill}**  \n"
                        f"<small style='color:#dc6464'>"
                        f"No clear resume evidence</small>",
                        unsafe_allow_html=True,
                    )

        else:
            st.success("No missing skills identified.")

        if partial:
            st.markdown(
                f"#### Skills needing stronger evidence · {len(partial)}"
            )

            cols = st.columns(2)

            for index, skill in enumerate(partial):
                with cols[index % 2]:
                    st.markdown(
                        f"🟡 **{skill}**  \n"
                        f"<small style='color:#b58a32'>"
                        f"Stronger evidence recommended</small>",
                        unsafe_allow_html=True,
                    )


        st.markdown("#### All matched skills")
        skill_chips(matched, "matched")

        st.markdown("#### What should you work on?")

        for item in suggestions.get("missing_requirements", []):
            st.write(f"• {item}")

        st.markdown("#### Project ideas to strengthen your profile")

        for item in suggestions.get("project_suggestions", []):
            st.write(f"• {item}")

    # ---------------- APPLICATION KIT ----------------

    with application_tab:

        st.markdown("### Prepare your job application")

        st.caption(
            "Generate a personalized application email using "
            "your candidate profile and this job description."
        )

        recruitment_email = st.text_input(
            "Company recruitment email",
            value=st.session_state.recruitment_email,
            placeholder="careers@company.com"
        )

        st.session_state.recruitment_email = recruitment_email

        st.markdown("**Application details**")

        st.write(f"Candidate: {candidate.get('name', '')}")
        st.write(f"Position: {job.get('job_title', '')}")
        st.write(f"Company: {job.get('company', '')}")

        st.write(
            f"Recruitment contact: "
            f"{recruitment_email or 'Not provided'}"
        )

        if st.button(
            "✉️ Generate Application Email",
            type="primary",
            use_container_width=True,
            disabled=not recruitment_email.strip(),
            key="generate_application_email",
        ):
            st.session_state.generated_application_email = None

            with st.spinner("Writing your personalized application email..."):
                try:
                    with st.spinner("Writing your personalized application email..."):
                        generated = generate_application_email(
                            recipient=recruitment_email.strip(),
                            candidate_profile=candidate,
                            job_profile=job,
                            matching_result=matching,
                        )
    
                        email = generated["result"]
    
                        st.session_state.generated_application_email = (
                            email.model_dump()
                            if hasattr(email, "model_dump")
                            else email
                        )
    
                        st.success("Your application email is ready!")
    
                except Exception as error:
                    st.error(f"Email generation failed: {error}")

                except requests.exceptions.HTTPError as error:
                    try:
                        detail = error.response.json().get(
                            "detail", str(error)
                        )
                    except Exception:
                        detail = str(error)

                    st.error(f"Email generation API error: {detail}")

                except (KeyError, ValueError) as error:
                    st.error(f"Unexpected API response: {error}")

                except Exception as error:
                    st.error(f"Email generation failed: {error}")

        generated_email = st.session_state.generated_application_email

        if generated_email:
            st.divider()
            st.markdown("### Your generated application email")

            st.caption(
                "Review the details carefully before sending. "
                "ResumePilot AI does not send emails."
            )

            st.markdown("**To**")
            st.code(generated_email.get("recipient", ""), language="text")

            st.markdown("**Subject**")
            st.code(generated_email.get("subject", ""), language="text")

            st.markdown("**Email body**")
            st.code(generated_email.get("email_body", ""), language="text")

            highlights = generated_email.get("key_highlights", [])
            if highlights:
                st.markdown("**Key highlights used**")
                for highlight in highlights:
                    st.write(f"• {highlight}")

            email_text = (
                f"To: {generated_email.get('recipient', '')}\n"
                f"Subject: {generated_email.get('subject', '')}\n\n"
                f"{generated_email.get('email_body', '')}"
            )

            st.download_button(
                "⬇️ Download Application Email",
                data=email_text,
                file_name="application_email.txt",
                mime="text/plain",
                use_container_width=True,
            )

    # ---------------- PROFILE ----------------

    with profile_tab:

        st.markdown("### Your candidate profile")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**Personal Information**")
            st.write(f"Name: {candidate.get('name', '')}")
            st.write(f"Email: {candidate.get('email', '')}")
            st.write(f"Phone: {candidate.get('phone', '')}")
            st.write(f"Location: {candidate.get('location', '')}")

        with col2:
            st.markdown("**Education**")

            for education in candidate.get("education", []):
                st.write(education.get("degree", ""))
                st.caption(
                    f"{education.get('institution', '')} · "
                    f"{education.get('graduation_year', '')}"
                )

        st.markdown("### Professional Experience")

        for experience in candidate.get("experience", []):

            with st.expander(
                f"{experience.get('role', 'Role')} · "
                f"{experience.get('company', 'Company')}"
            ):

                st.caption(experience.get("duration", ""))

                for responsibility in experience.get(
                    "responsibilities", []
                ):
                    st.write(f"• {responsibility}")

        st.markdown("### Technical Skills")
        skill_chips(candidate.get("skills", []), "matched")

    
    # ---------------- TECHNICAL ANALYSIS ----------------

    with technical_tab:

        st.markdown("### ResumePilot AI — Technical Overview")

        st.caption(
            "Explore the architecture, AI workflow, RAG pipeline, "
            "MCP integration and execution metrics behind ResumePilot."
        )

        # 1. Architecture
        st.markdown("#### 1. System Architecture")

        st.code(
            """
Streamlit Frontend
       |
       v
FastAPI Backend
       |
       v
LangGraph Workflow
       |
       +-- Profile Extraction (Groq)
       |
       +-- Resume Indexing
       |       |
       |       +-- Section-aware Chunking
       |       +-- Sentence Transformers
       |       +-- Qdrant Vector Database
       |
       +-- Job Description Analysis (Groq)
       |
       +-- Evidence Retrieval (Qdrant)
       |
       +-- Resume Matching (Groq)
       |
       +-- Resume Suggestions (Groq)
       |
       v
Structured Analysis Results
            """,
            language="text",
        )

        st.divider()

        # 2. LangGraph
        st.markdown("#### 2. LangGraph Workflow")

        workflow_nodes = [
            "extract_profile",
            "index_resume",
            "analyze_job",
            "retrieve_evidence",
            "match_resume",
            "generate_suggestions",
        ]

        for index, node in enumerate(workflow_nodes):
            st.markdown(f"**{index + 1}. {node.replace('_', ' ').title()}**")

            if index < len(workflow_nodes) - 1:
                st.caption("↓")

        st.divider()

        # 3. Execution Metrics
        st.markdown("#### 3. Workflow Execution Metrics")

        node_metrics = {
        key: value
        for key, value in metrics.items()
        if key != "usage_summary" and isinstance(value, dict)
        }

        node_count = len(node_metrics)

        total_execution_time = sum(
            details.get("execution_time_ms", 0)
            for details in metrics.values()
            if isinstance(details, dict)
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            metric_card(
                "Executed Nodes",
                node_count,
                "Recorded workflow nodes",
            )

        with col2:
            metric_card(
                "Execution Time",
                f"{total_execution_time:.2f} ms",
                "Sum of recorded node times",
            )

        with col3:
            indexed_chunks = metrics.get(
                "index_resume", {}
            ).get("total_chunks", "Not recorded")

            metric_card(
                "Resume Chunks",
                indexed_chunks,
                "Indexed resume sections",
            )

        if metrics:
            st.markdown("##### Node-level Performance")

            for node_name, details in node_metrics.items():

                with st.expander(
                    node_name.replace("_", " ").title()
                ):

                    if isinstance(details, dict):
                        for key, value in details.items():
                            st.write(
                                f"**{key.replace('_', ' ').title()}:** "
                                f"{value}"
                            )
                    else:
                        st.write(details)
        else:
            st.info(
                "No execution metrics were returned for this analysis."
            )

        st.divider()

        # 4. RAG Architecture
        st.markdown("#### 4. Retrieval-Augmented Generation (RAG)")

        rag_col1, rag_col2 = st.columns(2)

        with rag_col1:
            st.markdown("**Embedding Model**")
            st.code("sentence-transformers/all-MiniLM-L6-v2")

            st.markdown("**Embedding Dimensions**")
            st.write("384")

        with rag_col2:
            st.markdown("**Vector Database**")
            st.code("Qdrant")

            st.markdown("**Collection**")
            st.code("resume_evidence")

        st.markdown("**RAG Pipeline**")

        st.code(
            """
Resume PDF / DOCX
       |
       v
Text Extraction
       |
       v
Section-aware Chunking
       |
       v
Embedding Generation
       |
       v
Qdrant Vector Storage
       |
       v
Semantic Evidence Retrieval
       |
       v
LLM Context + Resume Analysis
            """,
            language="text",
        )

        st.divider()

        # 5. MCP Integration
        st.markdown("#### 5. Model Context Protocol (MCP)")

        st.caption(
            "ResumePilot exposes its capabilities through an MCP server."
        )

        st.markdown("**Available MCP Tools**")

        st.write("1. `search_resume_evidence` — Semantic resume search.")
        st.write("2. `get_candidate_profile_tool` — Retrieve candidate profile.")

        st.markdown("**Available MCP Resources**")
        st.code("resumepilot://architecture")

        st.markdown("**Available MCP Prompts**")
        st.code("resume_evidence_analysis")

        st.divider()

        # 6. Technology Stack
        st.markdown("#### 6. Technology Stack")

        tech_stack = {
            "Frontend": "Streamlit",
            "Backend": "FastAPI",
            "Workflow Orchestration": "LangGraph",
            "LLM Provider": "Groq",
            "Vector Database": "Qdrant",
            "Embedding Model": "Sentence Transformers",
            "Protocol": "Model Context Protocol (MCP)",
            "Data Validation": "Pydantic",
            "Language": "Python",
        }

        for component, technology in tech_stack.items():
            st.write(f"**{component}:** {technology}")

        st.divider()

        
        # 7. Token Usage and Cost
        st.markdown("#### 7. LLM Usage and Cost")

        usage = metrics.get("usage_summary", {})

        if usage:
            model_names = ", ".join(usage.get("models", [])) or "Unknown"

            cost = usage.get("estimated_cost_usd")

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                metric_card(
                    "LLM Calls",
                    usage.get("llm_calls", 0),
                    "Groq API requests",
                )

            with col2:
                metric_card(
                    "Input Tokens",
                    f"{usage.get('input_tokens', 0):,}",
                    "Prompt tokens",
                )

            with col3:
                metric_card(
                    "Output Tokens",
                    f"{usage.get('output_tokens', 0):,}",
                    "Completion tokens",
                )

            with col4:
                metric_card(
                    "Total Tokens",
                    f"{usage.get('total_tokens', 0):,}",
                    "Input + output",
                )

            cost_col, model_col = st.columns(2)

            with cost_col:
                metric_card(
                    "Estimated API Cost",
                    f"${cost:.8f}" if cost is not None else "Unavailable",
                    "USD · Based on configured model pricing",
                )

            with model_col:
                metric_card(
                    "LLM Model",
                    model_names,
                    "Model used for generation",
                )

            st.caption(
                "Token counts come from Groq response usage metadata. "
                "API cost is an estimate based on configured pricing."
            )

        else:
            st.info(
                "No LLM usage data is available for this analysis."
            )



    # ---------------- EXPORT ----------------

    st.divider()

    st.markdown("### Export your results")

    st.download_button(
        "⬇️ Download Complete Analysis",
        data=json.dumps(data, indent=2, ensure_ascii=False),
        file_name="resumepilot_analysis.json",
        mime="application/json",
        use_container_width=True
    )

    if st.button("🔄 Analyze Another Job"):
        st.session_state.analysis = None
        st.session_state.recruitment_email = ""
        st.session_state.generated_application_email = None
        st.rerun()



    # ---------------- PUBLIC TECHNICAL OVERVIEW ----------------
    
    if not st.session_state.analysis:
    
        st.divider()
    
        st.markdown("## ⚙️ Explore ResumePilot AI")
    
        st.caption(
            "Discover the AI engineering architecture powering ResumePilot."
        )
    
        overview_tab, architecture_tab, rag_tab, mcp_tab = st.tabs([
            "Technology Stack",
            "Architecture",
            "RAG Pipeline",
            "MCP Integration",
        ])
    
        with overview_tab:
            st.markdown("### Technologies Used")
    
            technologies = {
                "Frontend": "Streamlit",
                "Backend": "FastAPI",
                "LLM": "Groq — GPT OSS 20B",
                "Workflow": "LangGraph",
                "Vector Database": "Qdrant",
                "Embeddings": "Sentence Transformers",
                "AI Protocol": "Model Context Protocol",
                "Validation": "Pydantic",
                "Language": "Python",
            }
    
            for name, technology in technologies.items():
                st.write(f"**{name}:** {technology}")
    
        with architecture_tab:
            st.markdown("### System Architecture")
    
            st.code(
                """
    Streamlit Frontend
            |
            v
    FastAPI Backend
            |
            v
    LangGraph Workflow
            |
            +-- Profile Extraction
            +-- Resume Indexing
            +-- Job Analysis
            +-- Evidence Retrieval
            +-- Resume Matching
            +-- Resume Suggestions
            |
            v
    Structured Results
                """,
                language="text",
            )
    
        with rag_tab:
            st.markdown("### Retrieval-Augmented Generation")
    
            st.write("**Embedding Model:**")
            st.code("sentence-transformers/all-MiniLM-L6-v2")
    
            st.write("**Vector Database:**")
            st.code("Qdrant")
    
            st.write("**Collection:**")
            st.code("resume_evidence")
    
            st.write(
                "Resume documents are extracted, divided into sections, "
                "converted into embeddings, stored in Qdrant, and retrieved "
                "as relevant evidence during job matching."
            )
    
        with mcp_tab:
            st.markdown("### Model Context Protocol")
    
            st.markdown("**MCP Tools**")
            st.write("- search_resume_evidence")
            st.write("- get_candidate_profile_tool")
    
            st.markdown("**MCP Resource**")
            st.code("resumepilot://architecture")
    
            st.markdown("**MCP Prompt**")
            st.code("resume_evidence_analysis")
    
        st.info(
            "Execution metrics and token usage become available "
            "when an analysis has been performed and the relevant "
            "metrics have been recorded."
        )



# ---------------- FOOTER ----------------

st.divider()

st.markdown(
    """
    <div style="text-align:center;color:#94a3b8;font-size:12px;">
        ResumePilot AI · Your personal AI career companion
    </div>
    """,
    unsafe_allow_html=True
)
