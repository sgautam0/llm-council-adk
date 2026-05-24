"""FastAPI backend for LLM Council."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Any
import uuid
import json
import asyncio
from . import storage
from .config import CORS_ORIGINS
from .adk.council_service import (
    generate_conversation_title,
    run_full_council_streaming,
)
from .settings_routes import router as settings_router

app = FastAPI(title="LLM Council ADK API")

_cors = (
    [o.strip() for o in CORS_ORIGINS.split(",") if o.strip()]
    if CORS_ORIGINS
    else ["http://localhost:5173", "http://localhost:3000", "http://localhost:8080"]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(settings_router)


class CreateConversationRequest(BaseModel):
    """Request to create a new conversation."""
    pass


class SendMessageRequest(BaseModel):
    """Request to send a message in a conversation."""
    content: str


class ConversationMetadata(BaseModel):
    """Conversation metadata for list view."""
    id: str
    created_at: str
    title: str
    message_count: int


class Conversation(BaseModel):
    """Full conversation with all messages."""
    id: str
    created_at: str
    title: str
    messages: List[Dict[str, Any]]


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "LLM Council ADK API", "engine": "google-adk"}


@app.get("/api/diagnostics")
async def diagnostics():
    """Quick check: settings, keys, and a single Gemini test call."""
    from . import settings_store
    from .adk.llm_invoke import invoke_llm
    from .adk.models import resolve_adk_model
    from .config import GEMINI_API_KEY, OPENROUTER_API_KEY

    settings = settings_store.settings_for_api()
    test_model = settings["council_models"][0] if settings["council_models"] else "gemini-2.5-flash"

    result = await invoke_llm(
        name="diagnostics",
        model=resolve_adk_model(test_model),
        instruction="Reply with exactly: OK",
        user_message="ping",
    )

    return {
        "gemini_key_set": bool(GEMINI_API_KEY),
        "openrouter_key_set": bool(OPENROUTER_API_KEY),
        "council_models": settings["council_models"],
        "chairman_model": settings["chairman_model"],
        "test_model": test_model,
        "test_ok": result.text is not None,
        "test_response": result.text,
        "test_error": result.error,
    }


@app.get("/api/conversations", response_model=List[ConversationMetadata])
async def list_conversations():
    """List all conversations (metadata only)."""
    return storage.list_conversations()


@app.post("/api/conversations", response_model=Conversation)
async def create_conversation(request: CreateConversationRequest):
    """Create a new conversation."""
    conversation_id = str(uuid.uuid4())
    conversation = storage.create_conversation(conversation_id)
    return conversation


@app.get("/api/conversations/{conversation_id}", response_model=Conversation)
async def get_conversation(conversation_id: str):
    """Get a specific conversation with all its messages."""
    conversation = storage.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@app.post("/api/conversations/{conversation_id}/message/stream")
async def send_message_stream(conversation_id: str, request: SendMessageRequest):
    """Stream council stages as Server-Sent Events."""
    conversation = storage.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    is_first_message = len(conversation["messages"]) == 0

    async def event_generator():
        try:
            storage.add_user_message(conversation_id, request.content)

            title_task = None
            if is_first_message:
                title_task = asyncio.create_task(
                    generate_conversation_title(request.content)
                )

            stage1_results: list = []
            stage2_results: list = []
            stage3_result: dict = {}
            metadata: dict = {}
            sse_lines: list[str] = []

            async def on_event(event_type: str, event: dict) -> None:
                nonlocal stage1_results, stage2_results, stage3_result, metadata
                if event_type == "stage1_complete":
                    stage1_results = event.get("data", [])
                elif event_type == "stage2_complete":
                    stage2_results = event.get("data", [])
                    metadata = event.get("metadata", {})
                elif event_type == "stage3_complete":
                    stage3_result = event.get("data", {})
                sse_lines.append(f"data: {json.dumps(event)}\n\n")

            await run_full_council_streaming(request.content, on_event=on_event)

            for line in sse_lines:
                yield line

            if title_task:
                title = await title_task
                storage.update_conversation_title(conversation_id, title)
                yield f"data: {json.dumps({'type': 'title_complete', 'data': {'title': title}})}\n\n"

            storage.add_assistant_message(
                conversation_id,
                stage1_results,
                stage2_results,
                stage3_result,
                metadata=metadata,
            )

            yield f"data: {json.dumps({'type': 'complete'})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
