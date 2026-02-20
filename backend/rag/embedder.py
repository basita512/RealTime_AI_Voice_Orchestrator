import os
import asyncio
from typing import List
from sentence_transformers import SentenceTransformer

import time

# Load model once (thread-safe, but blocking on first load)
EMBED_MODEL_NAME = os.getenv("EMBED_MODEL", "BAAI/bge-large-en-v1.5")

def load_model_with_retry(model_name, retries=3, delay=2):
    for i in range(retries):
        try:
            return SentenceTransformer(model_name)
        except Exception as e:
            print(f"Error loading embedding model '{model_name}' (attempt {i+1}/{retries}): {e}")
            if i < retries - 1:
                time.sleep(delay)
            else:
                raise e

_model = load_model_with_retry(EMBED_MODEL_NAME)

async def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Batch embed texts using BAAI/bge-large-en-v1.5 (1024 dims).
    Run in executor since sentence-transformers is CPU-bound/blocking.
    """
    if not texts:
        return []

    loop = asyncio.get_running_loop()
    # SentenceTransformer handles batching internally, but we run it in a thread
    # to avoid blocking the async event loop.
    embeddings = await loop.run_in_executor(
        None, 
        lambda: _model.encode(texts, normalize_embeddings=True).tolist()
    )
    return embeddings


async def embed_query(query: str) -> List[float]:
    """Single query embedding (used during retrieval)."""
    # Ensure we always pass a plain string to avoid 2D output
    q = query[0] if isinstance(query, list) else str(query)
    loop = asyncio.get_running_loop()
    embedding = await loop.run_in_executor(
        None,
        lambda: _model.encode(q, normalize_embeddings=True)
    )
    # `.encode` on a string returns 1D ndarray; flatten handles both cases
    import numpy as np
    arr = np.array(embedding).flatten()
    return arr.tolist()
