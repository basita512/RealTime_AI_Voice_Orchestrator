from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import os

router = APIRouter()

# Simple in-memory storage for now, or file-based
PROMPT_FILE = "system_prompt.txt"

class PromptRequest(BaseModel):
    text: str

@router.get("/prompt")
async def get_prompt():
    try:
        if os.path.exists(PROMPT_FILE):
            with open(PROMPT_FILE, "r", encoding="utf-8") as f:
                return {"text": f.read()}
        return {"text": "You are a helpful assistant."}
    except Exception as e:
        raise HTTPException(500, f"Failed to read prompt: {str(e)}")

@router.post("/prompt")
async def update_prompt(req: PromptRequest):
    try:
        with open(PROMPT_FILE, "w", encoding="utf-8") as f:
            f.write(req.text)
        return {"status": "success", "text": req.text}
    except Exception as e:
        raise HTTPException(500, f"Failed to save prompt: {str(e)}")
