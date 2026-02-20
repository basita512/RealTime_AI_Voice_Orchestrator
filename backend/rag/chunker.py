import os
import nltk
from nltk.tokenize import sent_tokenize
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from typing import List

# ── Config (overridable via env) ─────────────────────────────────────────────
MAX_CHUNK_TOKENS = int(os.getenv("CHUNK_MAX_TOKENS", "200"))
OVERLAP_TOKENS   = int(os.getenv("CHUNK_OVERLAP_TOKENS", "50"))
EMBEDDING_MODEL  = os.getenv("CHUNK_EMBED_MODEL", "all-MiniLM-L6-v2")

import time

# Load once at module level (thread-safe)
# Download NLTK data (quietly)
try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    nltk.download('punkt', quiet=True)
    nltk.download('punkt_tab', quiet=True)

def load_model_with_retry(model_name, retries=3, delay=2):
    for i in range(retries):
        try:
            return SentenceTransformer(model_name)
        except Exception as e:
            print(f"Error loading model '{model_name}' (attempt {i+1}/{retries}): {e}")
            if i < retries - 1:
                time.sleep(delay)
            else:
                raise e

_model = load_model_with_retry(EMBEDDING_MODEL)


def cluster_semantic_chunk(text: str) -> List[str]:
    """
    Splits text into chunks of max 200 tokens with 50 tokens overlap,
    respecting sentence boundaries.
    """
    sentences = _split_sentences(text)
    print(f"[DEBUG] Text length: {len(text)}, Sentences found: {len(sentences)}")
    if not sentences:
        return []

    chunks: List[str] = []
    current_chunk: List[str] = []
    current_tokens: int = 0

    for i, sentence in enumerate(sentences):
        sent_tokens = _token_count(sentence)
        # print(f"[DEBUG] Sent {i}: {sent_tokens} tokens")
        
        # If adding this sentence exceeds max, finalize current chunk
        if current_tokens + sent_tokens > MAX_CHUNK_TOKENS:
            if current_chunk:
                chunks.append(" ".join(current_chunk))
                
                # Create overlap of ~50 tokens
                overlap_sentences = []
                overlap_tokens = 0
                
                # Take sentences from the end until we have enough overlap
                for s in reversed(current_chunk):
                    s_tok = _token_count(s)
                    if overlap_tokens + s_tok > OVERLAP_TOKENS and overlap_tokens > 0:
                        # Don't add if it makes overlap significantly larger? 
                        # Or just stop here.
                        # Using loose bound.
                        break
                    overlap_sentences.insert(0, s)
                    overlap_tokens += s_tok
                    
                current_chunk = overlap_sentences
                current_tokens = overlap_tokens
            
            # Now add the sentence that caused the overflow
            current_chunk.append(sentence)
            current_tokens += sent_tokens
        else:
            current_chunk.append(sentence)
            current_tokens += sent_tokens

    # Add last chunk
    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks


def _split_sentences(text: str) -> List[str]:
    return [s.strip() for s in sent_tokenize(text) if len(s.strip()) > 1]


def _token_count(text: str) -> int:
    # Fast whitespace approximation (accurate enough for chunking)
    return len(text.split())


def _merge_small_chunks(chunks: List[str]) -> List[str]:
    """Merge chunks smaller than MIN_CHUNK_TOKENS into their right neighbour."""
    if len(chunks) <= 1:
        return chunks

    merged = []
    buffer = chunks[0]

    for i in range(1, len(chunks)):
        if _token_count(buffer) < MIN_CHUNK_TOKENS:
            buffer = buffer + " " + chunks[i]   # merge into next
        else:
            merged.append(buffer)
            buffer = chunks[i]

    merged.append(buffer)
    return merged
