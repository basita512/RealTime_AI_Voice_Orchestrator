"""
Simple in-memory store for the latest RAG retrieval results.
The agent POSTs here after each retrieval, the frontend GETs/polls here.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
import time

router = APIRouter()

# In-memory store — holds the last N RAG events
_MAX_EVENTS = 20
_rag_events: List[dict] = []


class RagChunkIn(BaseModel):
    doc_name: str
    page: Optional[int] = None
    text: str
    bi_score: float = 0.0
    ce_score: float = 0.0


class RagEventIn(BaseModel):
    query: str
    chunks: List[RagChunkIn]


@router.post("/push")
async def push_rag_sources(event: RagEventIn):
    """Called by the agent after each RAG retrieval."""
    global _rag_events
    entry = {
        "query": event.query,
        "chunks": [c.model_dump() for c in event.chunks],
        "timestamp": time.time(),
    }
    _rag_events.insert(0, entry)
    _rag_events = _rag_events[:_MAX_EVENTS]
    return {"ok": True}


@router.get("/latest")
async def get_latest_rag_sources():
    """Frontend polls this to get recent RAG retrieval results."""
    return _rag_events
