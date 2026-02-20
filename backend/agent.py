import os
import time
import logging
import json
import asyncio
import httpx
from dotenv import load_dotenv
from livekit.agents import (
    JobContext,
    WorkerOptions,
    cli,
    JobProcess,
    AutoSubscribe,
    metrics,
    Agent,
    AgentServer,
    AgentSession,
)
from livekit.agents.llm import (
    ChatContext,
    ChatMessage,
    ChatContent,
)
from livekit.plugins import silero, groq
from livekit.plugins import deepgram

from rag.retriever import retrieve, build_context_string

# Configure logging
logger = logging.getLogger("voice-agent")
load_dotenv()

# Path to the system prompt — same file the PromptEditor API reads/writes
_PROMPT_FILE = os.path.join(os.path.dirname(__file__), "system_prompt.txt")

def _load_system_prompt() -> str:
    """Read system_prompt.txt; fall back to a default if missing."""
    try:
        with open(_PROMPT_FILE, "r", encoding="utf-8") as f:
            text = f.read().strip()
            if text:
                logger.info(f"Loaded system prompt ({len(text)} chars): {text[:80]!r}...")
                return text
    except FileNotFoundError:
        logger.warning(f"system_prompt.txt not found at {_PROMPT_FILE}, using default.")
    return "You are a helpful voice assistant. Answer questions concisely and conversationally."

class VoiceAssistant(Agent):
    def __init__(self):
        system_prompt = _load_system_prompt()
        self._last_prompt = system_prompt   # Track what the context currently contains
        logger.info(f"VoiceAssistant initialised with system prompt: {system_prompt[:60]!r}...")
        super().__init__(instructions=system_prompt)

    def _sync_system_prompt(self, turn_ctx: ChatContext) -> bool:
        """
        Re-read system_prompt.txt and, if it changed, mutate the earliest
        system-role ChatMessage in turn_ctx in-place (dataclass fields are mutable).
        Returns True if the prompt was updated.
        """
        current_prompt = _load_system_prompt()
        if current_prompt == self._last_prompt:
            return False  # Nothing changed — skip disk I/O effect

        # Find the earliest system message — that is the base instructions
        earliest_sys: ChatMessage | None = None
        for item in turn_ctx._items:
            if isinstance(item, ChatMessage) and item.role == "system":
                if earliest_sys is None or item.created_at < earliest_sys.created_at:
                    earliest_sys = item

        if earliest_sys is not None:
            earliest_sys.content = [current_prompt]  # @dataclass field — directly mutable
            self._last_prompt = current_prompt
            logger.info(f"[live-reload] System prompt updated: {current_prompt[:60]!r}...")
            return True

        return False

    async def on_user_turn_completed(self, turn_ctx: ChatContext, new_message: ChatMessage):
        """
        1. Reload system prompt from disk if it changed (live update).
        2. Inject RAG context as a system message just before the user's message.
        """
        try:
            # --- 1. Live system-prompt reload ---
            self._sync_system_prompt(turn_ctx)

            # --- 2. RAG context injection ---
            user_query = new_message.text_content or ""
            logger.info(f"on_user_turn_completed called with: {user_query!r}")

            if not user_query.strip():
                return

            chunks = await retrieve(user_query)
            context_str = build_context_string(chunks)

            if chunks:
                rag_system_msg = ChatMessage(
                    role="system",
                    content=[f"Use the following context to answer the user's question:\n{context_str}"],
                    created_at=new_message.created_at - 0.001,
                )
                turn_ctx.insert(rag_system_msg)
                logger.info(f"Injected RAG context ({len(chunks)} chunks) before user message.")
                await self.publish_rag_sources(user_query, chunks)
            else:
                logger.info("No RAG chunks found — answering from model knowledge.")
        except Exception as e:
            logger.error(f"Error in on_user_turn_completed: {e}", exc_info=True)

    async def publish_rag_sources(self, query: str, chunks):
        """POST RAG retrieval results to the FastAPI backend so the frontend can poll them."""
        try:
            payload = {
                "query": query,
                "chunks": [
                    {
                        "doc_name": c["doc_name"],
                        "page":     c.get("page"),
                        "text":     c["text"][:300] + ("..." if len(c["text"]) > 300 else ""),
                        "bi_score": round(c.get("bi_score", 0.0), 3),
                        "ce_score": round(c.get("ce_score", 0.0), 3),
                    }
                    for c in chunks
                ],
            }
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(
                    "http://localhost:8000/api/rag/push",
                    json=payload,
                )
                if resp.status_code == 200:
                    logger.info(f"POSTed {len(chunks)} RAG sources to backend.")
                else:
                    logger.warning(f"RAG push returned HTTP {resp.status_code}")
        except Exception as e:
            logger.error(f"Failed to publish RAG sources: {e}", exc_info=True)


server = AgentServer()

@server.rtc_session()
async def entrypoint(ctx: JobContext):
    logger.info(f"Entrypoint started for room: {ctx.room.name}")
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)

    # Wait for the human user to be fully connected before starting
    participant = await ctx.wait_for_participant()
    logger.info(f"Participant joined: {participant.identity}")

    try:
        session = AgentSession(
            stt=groq.STT(),
            llm=groq.LLM(),
            tts=deepgram.TTS(model="aura-asteria-en"),
            vad=silero.VAD.load(),
        )
        
        agent = VoiceAssistant()
        agent.room = ctx.room # Pass room to agent for data channel usage
        
        logger.info("Starting AgentSession...")
        await session.start(agent, room=ctx.room)
        logger.info("AgentSession started. Waiting for frontend audio to be ready...")
        # Give the browser 3s to unlock the audio context before speaking.
        # Without this, TTS audio is dropped if the audio context is still locked.
        await asyncio.sleep(3.0)
        logger.info("Saying initial greeting...")
        await session.say("Hello, I am ready to help you. Ask me anything about your documents.", allow_interruptions=True)
    except Exception as e:
        logger.error(f"Error in entrypoint: {e}", exc_info=True)

if __name__ == "__main__":
    cli.run_app(server)
