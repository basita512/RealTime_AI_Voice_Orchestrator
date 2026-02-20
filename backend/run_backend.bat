@echo off
cd backend
call .venv\Scripts\activate

echo Starting Qdrant (Docker)...
docker run -d -p 6333:6333 -v %cd%/../qdrant_data:/qdrant/storage qdrant/qdrant

echo Starting FastAPI Backend...
start "FastAPI Backend" uv run python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload

echo Starting LiveKit Agent...
start "LiveKit Agent" uv run python agent.py start

echo Services started.
pause
