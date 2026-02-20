import os
import contextlib
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from rag.store import ensure_collection, cleanup_orphan_doc_ids
from api import livekit_token, kb, prompt, rag_sources
from api.kb import DOC_METADATA

load_dotenv()

@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure Qdrant collection exists
    try:
        await ensure_collection()
        print("Connected to Qdrant and ensured collection exists.")
    except Exception as e:
        print(f"Warning: Failed to connect to Qdrant on startup: {e}")
        yield
        return

    # Startup: remove vectors from uploads not tracked in doc_metadata.json
    # (happens when backend previously restarted before the JSON persistence fix)
    try:
        known = set(DOC_METADATA.keys())
        result = await cleanup_orphan_doc_ids(known)
        if result["orphans_removed"] > 0:
            print(f"[startup] Removed {result['orphans_removed']} orphan doc(s) from Qdrant: {result['orphan_doc_ids']}")
        else:
            print("[startup] Qdrant is clean — no orphan vectors found.")
    except Exception as e:
        print(f"Warning: Orphan cleanup failed: {e}")

    yield

app = FastAPI(lifespan=lifespan)

# CORS
origins = [
    "http://localhost:3000",
    "http://localhost:5173",
    "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(livekit_token.router, prefix="/api/livekit", tags=["livekit"])
app.include_router(kb.router, prefix="/api/kb", tags=["kb"])
app.include_router(prompt.router, prefix="/api", tags=["prompt"])
app.include_router(rag_sources.router, prefix="/api/rag", tags=["rag"])

@app.get("/health")
async def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
