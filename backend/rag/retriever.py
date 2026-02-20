import time
import asyncio
import os
import structlog
from typing import List, Dict

from rag.embedder import embed_query
from rag.store import search
from rag.reranker import rerank

log = structlog.get_logger()

TOP_K_ANN    = int(os.getenv("RAG_TOP_K", "20"))       # candidates from Qdrant (larger = more diverse after dedup)
TOP_N_RERANK = int(os.getenv("RAG_TOP_N_RERANK", "3"))  # final chunks to LLM


def _to_str(query) -> str:
    """Normalize query to a plain string — handles str, list, ContentPart."""
    if isinstance(query, str):
        return query
    if isinstance(query, list):
        parts = []
        for p in query:
            if isinstance(p, str):
                parts.append(p)
            elif hasattr(p, 'text'):
                parts.append(p.text)
            else:
                parts.append(str(p))
        return " ".join(parts)
    if hasattr(query, 'text'):
        return query.text
    return str(query)


async def retrieve(query) -> List[Dict]:
    """
    Full two-stage retrieval pipeline.

    Stage 1: Embed query + ANN search (async, fast)
    Stage 1.5: Deduplicate by text (keeps best bi_score per unique chunk)
    Stage 2: Cross-Encoder rerank (sync, accurate)

    Returns top-N chunks ready for LLM context injection.
    """
    # Always normalize to plain string
    query = _to_str(query)
    t0 = time.perf_counter()

    # Stage 1: ANN (async)
    query_vec  = await embed_query(query)
    candidates = await search(query_vec, top_k=TOP_K_ANN)
    t_ann = time.perf_counter()

    log.info("ann_search_done",
             query=query[:80],
             candidates=len(candidates),
             latency_ms=round((t_ann - t0) * 1000, 1))

    if not candidates:
        return []

    # Stage 1.5: Deduplicate — same text can exist under different doc_ids
    # (happens when the same file is uploaded more than once).
    # Keep the highest bi_score representative of each unique text block.
    seen_texts: dict[str, Dict] = {}
    for c in candidates:
        # Use first 200 chars as dedup key to avoid minor whitespace differences
        key = c["text"][:200].strip()
        if key not in seen_texts or c["bi_score"] > seen_texts[key]["bi_score"]:
            seen_texts[key] = c
    unique_candidates = list(seen_texts.values())

    if len(unique_candidates) < len(candidates):
        log.info("dedup_done",
                 before=len(candidates),
                 after=len(unique_candidates))

    # Stage 2: Cross-Encoder rerank (run in thread pool — CPU-bound)
    ranked = await asyncio.get_event_loop().run_in_executor(
        None, rerank, query, unique_candidates, TOP_N_RERANK
    )
    t_ce = time.perf_counter()

    # Stage 2.5: Final dedup pass after reranking (belt-and-suspenders).
    # Catches cases where chunks have the same text beyond char 200, or
    # identical chunk_ids snuck through with different Qdrant point IDs.
    seen_final: dict[str, bool] = {}
    deduped_ranked: List[Dict] = []
    for r in ranked:
        # Primary key: chunk_id; fallback: first 300 chars of text
        dedup_key = r.get("chunk_id") or r["text"][:300].strip()
        if dedup_key not in seen_final:
            seen_final[dedup_key] = True
            deduped_ranked.append(r)
    ranked = deduped_ranked

    log.info("rerank_done",
             top_n=len(ranked),
             best_ce_score=round(ranked[0]["ce_score"], 3) if ranked else None,
             latency_ms=round((t_ce - t_ann) * 1000, 1))

    return ranked


def build_context_string(chunks: List[Dict]) -> str:
    """Format retrieved chunks for injection into the LLM system prompt."""
    if not chunks:
        return "No relevant context found in the knowledge base."

    parts = []
    for i, chunk in enumerate(chunks, 1):
        # Handle cases where scores might be missing if reranking fails or is skipped
        ce_score = chunk.get('ce_score', 0.0)
        
        parts.append(
            f"[Context {i} | Source: {chunk['doc_name']}"
            + (f" p.{chunk['page']}" if chunk.get("page") else "")
            + f" | Relevance: {ce_score:.2f}]\n{chunk['text']}"
        )
    return "\n\n".join(parts)
