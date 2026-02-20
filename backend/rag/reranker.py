import os
from typing import List, Dict
from sentence_transformers import CrossEncoder

CROSS_ENCODER_MODEL = os.getenv(
    "CROSS_ENCODER_MODEL",
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)

# Load once at module level — takes ~2s on first load
_cross_encoder = CrossEncoder(CROSS_ENCODER_MODEL)

def rerank(query: str, candidates: List[Dict], top_n: int = 3) -> List[Dict]:
    """
    Rerank candidates using a Cross-Encoder.

    Args:
        query:      The user's utterance / search query
        candidates: List of dicts from Qdrant with 'text' and 'bi_score'
        top_n:      Number of chunks to return after reranking

    Returns:
        Top-N candidates sorted by cross-encoder score (descending)
    """
    if not candidates:
        return []

    # Ensure query is a plain string (guard against list or ContentPart)
    if not isinstance(query, str):
        query = query[0] if isinstance(query, list) else str(query)

    # Build (query, document) pairs for cross-encoder input
    pairs = [(str(query), str(c["text"])) for c in candidates]

    # Cross-encoder returns raw logits (not 0-1, but higher = more relevant)
    ce_scores = _cross_encoder.predict(pairs)

    # Attach scores and sort
    for candidate, score in zip(candidates, ce_scores):
        candidate["ce_score"] = float(score)

    ranked = sorted(candidates, key=lambda x: x["ce_score"], reverse=True)
    return ranked[:top_n]
