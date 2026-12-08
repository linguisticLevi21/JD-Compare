
import json

from backend.workflows.graph import run_resume_pilot
from backend.rag.vector_store import close_vector_store


def main():

    # Sample resume for testing.
    resume_text = """
    Name: Alex Johnson
    Email: alex@example.com

    Skills:
    Python, FastAPI, LangChain, RAG, SQL, Git

    Experience:
    Python Developer at ABC Technologies.
    Built REST APIs and worked with Python applications.

    Education:
    Bachelor's Degree in Computer Science, 2024.
    """

    # Sample job description.
    job_description = """
    We are looking for a Junior AI Engineer.

    Requirements:
    - Python
    - FastAPI
    - LangChain
    - RAG
    - Vector Databases
    - REST APIs
    - SQL
    """

    print("Starting ResumePilot LangGraph workflow...")

    try:
        result = run_resume_pilot(
            resume_text=resume_text,
            job_description=job_description,
        )

        if result.get("errors"):
            print("\nWorkflow errors:")

            for error in result["errors"]:
                print("-", error)

            return

        print("\nWorkflow completed successfully!")

        print("\nCandidate Profile:")
        print(json.dumps(
            result.get("candidate_profile"),
            indent=2,
            ensure_ascii=False,
        ))

        print("\nJob Profile:")
        print(json.dumps(
            result.get("job_profile"),
            indent=2,
            ensure_ascii=False,
        ))

        print("\nRetrieved Resume Evidence:")
        print(json.dumps(
            result.get("resume_evidence"),
            indent=2,
            ensure_ascii=False,
        ))

        print("\nMatching Result:")
        print(json.dumps(
            result.get("matching_result"),
            indent=2,
            ensure_ascii=False,
        ))

        print("\nResume Suggestions:")
        print(json.dumps(
            result.get("suggestions"),
            indent=2,
            ensure_ascii=False,
        ))

        print("\nTechnical Metrics:")
        print(json.dumps(
            result.get("metrics"),
            indent=2,
            ensure_ascii=False,
        ))

    except Exception as error:
        print("\nWorkflow execution failed:")
        print(error)

    finally:
        close_vector_store()
        print("\nQdrant client closed.")


if __name__ == "__main__":
    main()
