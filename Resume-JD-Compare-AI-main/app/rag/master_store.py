from collections import defaultdict
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import models

from app.rag.embeddings import generate_embedding, generate_embeddings
from app.rag.vector_store import VECTOR_SIZE, get_qdrant_client

MASTER_COLLECTION_NAME = "master_profile"


def ensure_master_collection() -> None:
    """Create the master_profile Qdrant collection and source_file index if needed."""
    client = get_qdrant_client()

    if not client.collection_exists(MASTER_COLLECTION_NAME):
        client.create_collection(
            collection_name=MASTER_COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE,
                distance=models.Distance.COSINE,
            ),
        )

    client.create_payload_index(
        collection_name=MASTER_COLLECTION_NAME,
        field_name="source_file",
        field_schema=models.PayloadSchemaType.KEYWORD,
        wait=True,
    )


def deterministic_chunk_id(source_file: str, chunk_index: int) -> str:
    """Return a deterministic UUIDv5 so re-uploading the same file overwrites in place."""
    return str(uuid5(NAMESPACE_URL, f"master_profile:{source_file}:{chunk_index}"))


def delete_master_file_chunks(source_file: str) -> None:
    """Delete all chunks belonging to source_file from master_profile."""
    client = get_qdrant_client()
    if not client.collection_exists(MASTER_COLLECTION_NAME):
        return

    client.delete(
        collection_name=MASTER_COLLECTION_NAME,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="source_file",
                        match=models.MatchValue(value=source_file),
                    )
                ]
            )
        ),
    )


def upsert_master_chunks(
    source_file: str,
    doc_type: str,
    chunks: list[dict],
) -> int:
    """Replace and upsert chunks for source_file in the master_profile collection."""
    if not chunks:
        return 0

    ensure_master_collection()
    # Delete stale trailing chunks if the re-uploaded file is shorter.
    delete_master_file_chunks(source_file)

    client = get_qdrant_client()
    texts = [chunk["content"] for chunk in chunks]
    embeddings = generate_embeddings(texts)

    points = []
    for chunk, embedding in zip(chunks, embeddings):
        chunk_index = int(chunk["chunk_index"])
        points.append(
            models.PointStruct(
                id=deterministic_chunk_id(source_file, chunk_index),
                vector=embedding,
                payload={
                    "source_file": source_file,
                    "section": chunk.get("section", "general"),
                    "chunk_index": chunk_index,
                    "doc_type": doc_type,
                    "content": chunk["content"],
                },
            )
        )

    client.upsert(
        collection_name=MASTER_COLLECTION_NAME,
        points=points,
    )
    return len(points)


def search_master_profile(query: str, limit: int = 3) -> list[dict]:
    """Retrieve top-k chunks from master_profile for a JD requirement."""
    client = get_qdrant_client()
    if not client.collection_exists(MASTER_COLLECTION_NAME):
        return []

    query_vector = generate_embedding(query)
    results = client.query_points(
        collection_name=MASTER_COLLECTION_NAME,
        query=query_vector,
        limit=limit,
        with_payload=True,
    ).points

    items: list[dict] = []
    for point in results:
        payload = point.payload or {}
        items.append({
            "source_file": payload.get("source_file", ""),
            "section": payload.get("section", "general"),
            "chunk_index": payload.get("chunk_index", 0),
            "doc_type": payload.get("doc_type", "general"),
            "content": payload.get("content", ""),
            "score": float(point.score or 0.0),
        })
    return items


def list_master_documents() -> list[dict]:
    """List distinct indexed files in master_profile with doc_type and chunk counts."""
    client = get_qdrant_client()
    if not client.collection_exists(MASTER_COLLECTION_NAME):
        return []

    counts: dict[str, int] = defaultdict(int)
    doc_types: dict[str, str] = {}

    offset = None
    while True:
        records, offset = client.scroll(
            collection_name=MASTER_COLLECTION_NAME,
            limit=256,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        for record in records:
            payload = record.payload or {}
            source_file = payload.get("source_file")
            if source_file:
                counts[source_file] += 1
                doc_types[source_file] = payload.get("doc_type", "general")
        if offset is None:
            break

    return [
        {
            "source_file": fname,
            "doc_type": doc_types.get(fname, "general"),
            "chunk_count": counts[fname],
        }
        for fname in sorted(counts)
    ]
