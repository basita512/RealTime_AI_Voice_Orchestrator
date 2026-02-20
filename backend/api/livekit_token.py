import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from livekit import api
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET")

class TokenRequest(BaseModel):
    room: str
    identity: str

class TokenResponse(BaseModel):
    token: str

@router.post("/token", response_model=TokenResponse)
async def create_token(req: TokenRequest):
    # Reload env vars to be safe (Optional, but helps if env changes)
    api_key = os.getenv("LIVEKIT_API_KEY")
    api_secret = os.getenv("LIVEKIT_API_SECRET")

    print(f"DEBUG: Generating token for room={req.room}, identity={req.identity}")
    print(f"DEBUG: API Key present: {bool(api_key)}")
    print(f"DEBUG: API Secret present: {bool(api_secret)}")

    if not api_key or not api_secret:
        print("ERROR: LiveKit credentials missing")
        raise HTTPException(500, "LiveKit credentials not configured")

    try:
        grant = api.VideoGrants(room_join=True, room=req.room, can_publish_data=True)
        access_token = api.AccessToken(api_key, api_secret) \
            .with_identity(req.identity) \
            .with_name(req.identity) \
            .with_grants(grant)
        jwt_token = access_token.to_jwt()
        print(f"DEBUG: Token generated successfully: {jwt_token[:10]}...")
        return TokenResponse(token=jwt_token)
    except Exception as e:
        print(f"ERROR: Failed to generate token: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(500, f"Failed to generate token: {str(e)}")
