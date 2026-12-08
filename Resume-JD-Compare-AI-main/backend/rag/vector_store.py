
import os
from uuid import uuid4

from qdrant_client import QdrantClient, models

from backend.rag.embeddings import (
    generate_embedding,
    generate_embeddings,
)


COLLECTION_NAME = "resume_evidence"
VECTOR_SIZE = 384

QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
QDRANT_PATH = os.getenv("QDRANT_PATH", "./qdrant_data")

if QDRANT_URL and QDRANT_API_KEY:
    client = QdrantClient(
        url=QDRANT_URL,
        api_key=QDRANT_API_KEY,
    )
else:
    client = QdrantClient(path=QDRANT_PATH)

def create_collection():
    print("DEBUG: create_collection() CALLED")
    """Create the Qdrant collection and required payload indexes."""

    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE,
                distance=models.Distance.COSINE,
            ),
        )

    print("DEBUG: Creating candidate_id index...")
    # Create payload index for candidate filtering.
    client.create_payload_index(
        collection_name=COLLECTION_NAME,
        field_name="candidate_id",
        field_schema=models.PayloadSchemaType.KEYWORD,
        wait=True,
    )
    indexes = client.get_collection(COLLECTION_NAME)
    print("QDRANT PAYLOAD INDEXES:", indexes.payload_schema)


def store_resume_chunks(
    chunks: list[dict],
    candidate_id: str,
) -> int:
    """Generate embeddings and store resume chunks in Qdrant."""

    if not chunks:
        return 0

    create_collection()

    texts = [chunk["content"] for chunk in chunks]
    embeddings = generate_embeddings(texts)

    points = []

    for chunk, embedding in zip(chunks, embeddings):
        point = models.PointStruct(
            id=str(uuid4()),
            vector=embedding,
            payload={
                "candidate_id": candidate_id,
                "chunk_index": chunk["chunk_index"],
                "section": chunk.get("section", "general"),
                "content": chunk["content"],
            },
        )

        points.append(point)

    client.upsert(
        collection_name=COLLECTION_NAME,
        points=points,
    )

    return len(points)


def search_resume_evidence(
    query: str,
    candidate_id: str,
    limit: int = 5,
) -> list[dict]:
    """Retrieve relevant resume chunks for a job requirement."""

    if not client.collection_exists(COLLECTION_NAME):
        return []

    query_vector = generate_embedding(query)

    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="candidate_id",
                    match=models.MatchValue(value=candidate_id),
                )
            ]
        ),
        limit=limit,
        with_payload=True,
    ).points

    evidence = []

    for point in results:
        payload = point.payload or {}

        evidence.append({
            "content": payload.get("content", ""),
            "section": payload.get("section", "general"),
            "score": point.score,
            "chunk_index": payload.get("chunk_index"),
        })

    return evidence


def delete_candidate_chunks(candidate_id: str):
    """Delete all indexed chunks belonging to a candidate."""
    create_collection()

    if not client.collection_exists(COLLECTION_NAME):
        return

    client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="candidate_id",
                        match=models.MatchValue(value=candidate_id),
                    )
                ]
            )
        ),
    )


def close_vector_store():
    """Close the local Qdrant client."""

    client.close()
