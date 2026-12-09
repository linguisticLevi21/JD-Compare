from uuid import uuid4

from qdrant_client import QdrantClient, models

from app.core.config import get_settings
from app.rag.embeddings import (
    generate_embedding,
    generate_embeddings,
)

COLLECTION_NAME = "resume_evidence"
VECTOR_SIZE = 384

_client: QdrantClient | None = None
_client_key: tuple[str | None, str | None, str] | None = None


def get_qdrant_client() -> QdrantClient:
    """Return a Qdrant client configured from application settings."""
    global _client, _client_key
    settings = get_settings()
    key = (settings.QDRANT_URL, settings.QDRANT_API_KEY, settings.QDRANT_PATH)

    if _client is not None and _client_key == key:
        return _client

    if _client is not None:
        _client.close()

    if settings.QDRANT_URL:
        _client = QdrantClient(
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY or None,
        )
    else:
        _client = QdrantClient(path=settings.QDRANT_PATH)

    _client_key = key
    return _client


def create_collection():
    """Create the Qdrant collection and required payload indexes."""
    client = get_qdrant_client()

    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE,
                distance=models.Distance.COSINE,
            ),
        )

    client.create_payload_index(
        collection_name=COLLECTION_NAME,
        field_name="candidate_id",
        field_schema=models.PayloadSchemaType.KEYWORD,
        wait=True,
    )


def store_resume_chunks(
    chunks: list[dict],
    candidate_id: str,
) -> int:
    """Generate embeddings and store resume chunks in Qdrant."""
    if not chunks:
        return 0

    create_collection()
    client = get_qdrant_client()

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
    client = get_qdrant_client()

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
    client = get_qdrant_client()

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
    """Close the Qdrant client if initialized."""
    global _client, _client_key
    if _client is not None:
        _client.close()
        _client = None
        _client_key = None


def check_qdrant_health() -> bool:
    """Return True if Qdrant responds cleanly, False otherwise."""
    try:
        client = get_qdrant_client()
        client.get_collections()
        return True
    except Exception:
        return False
