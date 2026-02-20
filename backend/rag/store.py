import os
from typing import List, Dict, Any, Optional
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    VectorParams, Distance, PointStruct, Filter,
    FieldCondition, MatchValue, PayloadSchemaType
)

QDRANT_URL        = os.getenv("QDRANT_URL", "http://localhost:6333")
COLLECTION_NAME   = "knowledge_base"
VECTOR_DIMENSION  = 1024   # BAAI/bge-large-en-v1.5

client = AsyncQdrantClient(url=QDRANT_URL)


async def ensure_collection():
    """Create collection if it doesn't exist. Safe to call on every startup."""
    collections = await client.get_collections()
    names = [c.name for c in collections.collections]

    if COLLECTION_NAME not in names:
        await client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_DIMENSION,
                distance=Distance.COSINE
            )
        )
        # Index the doc_id field for fast filtered deletes
        await client.create_payload_index(
            collection_name=COLLECTION_NAME,
            field_name="doc_id",
            field_schema=PayloadSchemaType.KEYWORD
        )


async def upsert_chunks(chunks: List[Dict[str, Any]]):
    """Upsert a list of chunk dicts (must have 'chunk_id', 'embedding', and payload fields)."""
    if not chunks:
        return
        
    points = [
        PointStruct(
            id=_stable_id(c["chunk_id"]),
            vector=c["embedding"],
            payload={
                "chunk_id": c["chunk_id"],
                "doc_id":   c["doc_id"],
                "doc_name": c["doc_name"],
                "text":     c["text"],
                "page":     c.get("page"),
                "chunk_index": c.get("chunk_index", 0),
            }
        )
        for c in chunks
    ]
    await client.upsert(collection_name=COLLECTION_NAME, points=points)


async def delete_document(doc_id: str):
    """Delete all vectors belonging to a document."""
    await client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=Filter(
            must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))]
        )
    )


async def cleanup_orphan_doc_ids(known_doc_ids: set) -> dict:
    """
    Scroll through ALL Qdrant points, find doc_ids not in known_doc_ids,
    and delete them. Returns a summary of what was removed.
    """
    orphan_ids: set = set()
    next_offset = None

    # Scroll in pages of 100 until we've seen every point
    while True:
        result = await client.scroll(
            collection_name=COLLECTION_NAME,
            limit=100,
            offset=next_offset,
            with_payload=["doc_id"],
            with_vectors=False,
        )
        points, next_offset = result

        for point in points:
            doc_id = point.payload.get("doc_id")
            if doc_id and doc_id not in known_doc_ids:
                orphan_ids.add(doc_id)

        if next_offset is None:
            break

    # Delete each orphan doc_id's vectors in one filter request each
    for oid in orphan_ids:
        await client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=Filter(
                must=[FieldCondition(key="doc_id", match=MatchValue(value=oid))]
            )
        )

    return {"orphans_removed": len(orphan_ids), "orphan_doc_ids": list(orphan_ids)}


async def search(query_vector: List[float], top_k: int = 10) -> List[Dict]:
    """ANN search — returns top_k candidates with payload."""
    # Ensure plain Python list (embedding models can return numpy arrays)
    vec = [float(v) for v in query_vector]
    try:
        # Modern qdrant-client (>=1.9)
        results = await client.query_points(
            collection_name=COLLECTION_NAME,
            query=vec,
            limit=top_k,
            with_payload=True,
        )
        points = results.points
    except Exception:
        # Fallback for older qdrant-client / server versions
        results = await client.search(
            collection_name=COLLECTION_NAME,
            query_vector=vec,
            limit=top_k,
            with_payload=True,
        )
        points = results

    return [
        {
            "text":     r.payload["text"],
            "doc_id":   r.payload["doc_id"],
            "doc_name": r.payload["doc_name"],
            "page":     r.payload.get("page"),
            "chunk_id": r.payload["chunk_id"],
            "bi_score": r.score,
        }
        for r in points
    ]


def _stable_id(chunk_id: str) -> int:
    """Convert string chunk_id to stable integer for Qdrant (uses hash)."""
    import hashlib
    # Python's built-in hash() is not stable across restarts
    # Use SHA256 truncated to 63 bits (Qdrant uses uint64 but positive int64 is safer)
    return int(hashlib.sha256(chunk_id.encode()).hexdigest(), 16) % (2**63)
