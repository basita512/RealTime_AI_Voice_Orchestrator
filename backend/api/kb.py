import shutil
import os
import uuid
import json
from typing import List
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from pydantic import BaseModel

from rag.ingestor import ingest_document
from rag.store import delete_document, cleanup_orphan_doc_ids

router = APIRouter()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# JSON file that persists document metadata across backend restarts
METADATA_FILE = "doc_metadata.json"

class DocMetadata(BaseModel):
    doc_id: str
    name: str
    chunk_count: int
    created_at: datetime
    status: str


# ── Persistence helpers ────────────────────────────────────────────────────────

def _load_metadata() -> dict:
    """Load DOC_METADATA from disk (called once on import)."""
    if not os.path.exists(METADATA_FILE):
        return {}
    try:
        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        # Deserialise each entry back into DocMetadata
        result = {}
        for doc_id, entry in raw.items():
            result[doc_id] = DocMetadata(**entry)
        return result
    except Exception as e:
        print(f"[kb] Failed to load {METADATA_FILE}: {e} — starting fresh.")
        return {}


def _save_metadata():
    """Persist DOC_METADATA to disk after every mutation."""
    try:
        serialisable = {
            doc_id: {
                **meta.model_dump(),
                "created_at": meta.created_at.isoformat(),
            }
            for doc_id, meta in DOC_METADATA.items()
        }
        with open(METADATA_FILE, "w", encoding="utf-8") as f:
            json.dump(serialisable, f, indent=2)
    except Exception as e:
        print(f"[kb] Failed to save {METADATA_FILE}: {e}")


# Initialise from disk on startup
DOC_METADATA: dict = _load_metadata()
print(f"[kb] Loaded {len(DOC_METADATA)} document(s) from {METADATA_FILE}")


# ── Routes ─────────────────────────────────────────────────────────────────────

@router.post("/upload", response_model=DocMetadata)
async def upload_document(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    # Guard: reject if a document with this filename already exists and is ready
    existing = next(
        (m for m in DOC_METADATA.values() if m.name == file.filename and m.status == "ready"),
        None
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Document '{file.filename}' is already in the knowledge base. Delete it first if you want to re-upload."
        )

    doc_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{doc_id}_{file.filename}")

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    meta = DocMetadata(
        doc_id=doc_id,
        name=file.filename,
        chunk_count=0,
        created_at=datetime.now(),
        status="ingesting",
    )
    DOC_METADATA[doc_id] = meta
    _save_metadata()

    background_tasks.add_task(process_upload, doc_id, file_path, file.filename)
    return meta


async def process_upload(doc_id: str, file_path: str, filename: str):
    try:
        result = await ingest_document(file_path, filename, doc_id)
        if result["status"] == "ready":
            DOC_METADATA[doc_id].status = "ready"
            DOC_METADATA[doc_id].chunk_count = result["chunk_count"]
        else:
            DOC_METADATA[doc_id].status = "error"
    except Exception as e:
        print(f"Ingestion failed for {doc_id}: {e}")
        DOC_METADATA[doc_id].status = "error"
    finally:
        _save_metadata()


@router.get("/list", response_model=List[DocMetadata])
async def list_documents():
    return list(DOC_METADATA.values())


@router.delete("/{doc_id}")
async def remove_document(doc_id: str):
    if doc_id not in DOC_METADATA:
        raise HTTPException(404, "Document not found")

    # Delete from Qdrant
    await delete_document(doc_id)

    # Delete physical file
    file_path = os.path.join(UPLOAD_DIR, f"{doc_id}_{DOC_METADATA[doc_id].name}")
    if os.path.exists(file_path):
        os.remove(file_path)

    del DOC_METADATA[doc_id]
    _save_metadata()
    return {"status": "deleted"}


@router.post("/cleanup")
async def cleanup_orphans():
    """Remove Qdrant vectors whose doc_id is not in doc_metadata.json."""
    known = set(DOC_METADATA.keys())
    result = await cleanup_orphan_doc_ids(known)
    return result
