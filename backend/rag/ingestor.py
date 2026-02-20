import uuid
import asyncio
from pathlib import Path
from typing import Optional
import structlog

from rag.parser import extract_text_by_page
from rag.chunker import cluster_semantic_chunk
from rag.embedder import embed_texts
from rag.store import upsert_chunks

log = structlog.get_logger()

async def ingest_document(
    file_path: str,
    doc_name: str,
    doc_id: Optional[str] = None
) -> dict:
    """
    Full ingestion pipeline. Returns {doc_id, chunk_count, status}.
    """
    doc_id = doc_id or str(uuid.uuid4())
    log.info("ingestion_start", doc_id=doc_id, file=doc_name)

    # Step 1: Extract text (preserves page metadata)
    try:
        pages = extract_text_by_page(file_path)
    except Exception as e:
        log.error("extraction_failed", error=str(e))
        return {"doc_id": doc_id, "status": "error", "message": str(e)}

    log.info("text_extracted", doc_id=doc_id, page_count=len(pages))

    all_chunks = []
    for page_num, page_text in enumerate(pages, 1):
        if not page_text.strip():
            continue

        # Step 2: Semantic chunking per page
        chunks = cluster_semantic_chunk(page_text)

        for chunk_idx, chunk_text in enumerate(chunks):
            all_chunks.append({
                "chunk_id": f"{doc_id}_{page_num}_{chunk_idx}",
                "doc_id": doc_id,
                "doc_name": doc_name,
                "text": chunk_text,
                "page": page_num,
                "chunk_index": chunk_idx,
            })

    log.info("chunking_done", doc_id=doc_id, chunk_count=len(all_chunks))

    if not all_chunks:
        return {"doc_id": doc_id, "chunk_count": 0, "status": "ready"}

    # Step 3: Embed all chunks (batch for efficiency)
    texts = [c["text"] for c in all_chunks]
    embeddings = await embed_texts(texts)   # BAAI/bge-large-en-v1.5 (local execution)

    for chunk, emb in zip(all_chunks, embeddings):
        chunk["embedding"] = emb

    # Step 4: Upsert to Qdrant
    await upsert_chunks(all_chunks)

    log.info("ingestion_complete", doc_id=doc_id, chunk_count=len(all_chunks))
    return {"doc_id": doc_id, "chunk_count": len(all_chunks), "status": "ready"}
