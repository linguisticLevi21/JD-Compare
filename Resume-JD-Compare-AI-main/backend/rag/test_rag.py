
from backend.rag.pipeline import (
    index_resume,
    analyze_resume_evidence,
)

from backend.rag.vector_store import close_vector_store


SAMPLE_RESUME = """
Name: Alex Johnson

Skills:
Python, FastAPI, LangChain, RAG, SQL, Git.

Experience:
Python Developer at ABC Technologies.
Built REST APIs using FastAPI.
Worked on Python applications and SQL databases.

Education:
Bachelor's Degree in Computer Science, 2024.
"""


def main():
    candidate_id = "alex_test_001"

    job_requirements = [
        "Python programming",
        "REST API development",
        "Vector database experience",
        "SQL database knowledge",
    ]

    try:
        print("\nIndexing resume...")

        indexing_result = index_resume(
            resume_text=SAMPLE_RESUME,
            candidate_id=candidate_id,
        )

        print("\nIndexing result:")
        print(indexing_result)

        print("\nRetrieving resume evidence...")

        evidence_results = analyze_resume_evidence(
            job_requirements=job_requirements,
            candidate_id=candidate_id,
            limit=3,
        )

        for requirement, evidence_list in evidence_results.items():

            print(f"\nRequirement: {requirement}")

            if not evidence_list:
                print("No relevant evidence found.")
                continue

            for item in evidence_list:
                print(f"\nSection: {item['section']}")
                print(f"Similarity: {item['score']:.4f}")
                print(f"Evidence: {item['content']}")

    finally:
        close_vector_store()


if __name__ == "__main__":
    main()
