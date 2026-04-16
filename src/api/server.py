"""
src/api/server.py — FastAPI server for CloudWhisper
REST API + WebSocket for real-time emotional companion conversations.
"""

import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from src.config import get_settings
from src.characters.base import CharacterRegistry
from src.core.dialogue_engine import DialogueEngine
from src.models.schemas import RelationshipLevel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
registry = CharacterRegistry()

# Global engine instances per character
_engines: dict[str, DialogueEngine] = {}


def get_engine(character_id: str = "cloudy") -> DialogueEngine:
    """Get or create a DialogueEngine for the given character."""
    if character_id not in _engines:
        _engines[character_id] = registry.create_engine(character_id)
    return _engines[character_id]


# ─── Request/Response Models ──────────────────────────────────────────────────


class ChatRequest(BaseModel):
    """Request body for /chat endpoint."""

    user_id: str = Field(..., min_length=1, max_length=100)
    message: str = Field(..., min_length=1, max_length=4000)
    user_name: str | None = Field(None, max_length=100)
    character_id: str = Field(default="cloudy", max_length=50)


class ChatResponse(BaseModel):
    """Response from /chat endpoint."""

    response: str
    character_id: str
    character_name: str
    timestamp: str
    emotion_detected: str | None = None
    relationship: str


class EmotionResponse(BaseModel):
    """Response from /emotion endpoint."""

    emotion: str
    intensity: int
    trigger: str | None
    suggested_tone: str
    is_negative: bool


class CharactersResponse(BaseModel):
    """Response listing all available characters."""

    characters: list[dict[str, Any]]


class RelationshipResponse(BaseModel):
    """Response for relationship info."""

    user_id: str
    relationship: str
    nickname: str


# ─── FastAPI App ───────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle: start up and shut down."""
    logger.info("CloudWhisper API starting up ☁️💬")
    logger.info(f"Available characters: {[c.id for c in registry.list()]}")
    yield
    logger.info("CloudWhisper API shutting down")


def create_app() -> FastAPI:
    """Factory function to create the FastAPI app."""
    app = FastAPI(
        title="CloudWhisper API · 云心私语",
        description=(
            "☁️💬 An emotional companion AI framework. "
            "Provides warm, empathetic conversations with multi-character support, "
            "three-layer memory, proactive caring, and crisis detection."
        ),
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.api_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ─── Chat Endpoints ────────────────────────────────────────────────────────

    @app.post("/chat", response_model=ChatResponse, tags=["Conversation"])
    async def chat(request: ChatRequest) -> ChatResponse:
        """Send a message and receive an emotional companion's response."""
        try:
            engine = get_engine(request.character_id)

            response_text = await engine.chat(
                user_id=request.user_id,
                message=request.message,
                user_name=request.user_name,
            )

            context = await engine.get_context(request.user_id)

            return ChatResponse(
                response=response_text,
                character_id=engine.character.id,
                character_name=engine.character.display_name,
                timestamp=datetime.now().isoformat(),
                relationship=context.relationship.value,
            )
        except Exception as e:
            logger.error(f"Chat error: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/chat/stream/{user_id}", tags=["Conversation"])
    async def chat_stream(
        user_id: str,
        message: str = Query(...),
        user_name: str | None = Query(None),
        character_id: str = Query("cloudy"),
    ):
        """Stream responses (returns SSE-style chunks)."""
        engine = get_engine(character_id)

        async def event_generator():
            response_text = await engine.chat(
                user_id=user_id,
                message=message,
                user_name=user_name,
            )
            # Send as a single SSE event
            yield f"data: {response_text}\n\n"

        from fastapi.responses import StreamingResponse
        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
        )

    # ─── Emotion Endpoint ──────────────────────────────────────────────────────

    @app.post("/emotion", response_model=EmotionResponse, tags=["Analysis"])
    async def analyze_emotion(
        text: str = Field(..., min_length=1),
        user_id: str = Field(default="default"),
    ) -> EmotionResponse:
        """Detect emotional state from text."""
        from src.core.emotion_recognizer import EmotionRecognizer

        detector = EmotionRecognizer()
        emotion = await detector.detect(text, user_id)

        return EmotionResponse(
            emotion=emotion.emotion.value,
            intensity=emotion.intensity,
            trigger=emotion.trigger,
            suggested_tone=emotion.suggested_tone,
            is_negative=emotion.is_negative,
        )

    # ─── Character Endpoints ──────────────────────────────────────────────────

    @app.get("/characters", response_model=CharactersResponse, tags=["Characters"])
    async def list_characters() -> CharactersResponse:
        """List all available companion characters."""
        characters = []
        for char in registry.list():
            characters.append({
                "id": char.id,
                "name": char.display_name,
                "description": char.description,
                "personality": {
                    "extraversion": char.extraversion,
                    "stability": char.stability,
                    "openness": char.openness,
                    "agreeableness": char.agreeableness,
                    "conscientiousness": char.conscientiousness,
                },
                "style": {
                    "response_length": char.sentence_length,
                    "response_style": char.response_style,
                    "use_emoji": char.use_emoji,
                },
            })
        return CharactersResponse(characters=characters)

    @app.get("/characters/{character_id}", tags=["Characters"])
    async def get_character(character_id: str) -> dict[str, Any]:
        """Get details of a specific character."""
        char = registry.get(character_id)
        return {
            "id": char.id,
            "name": char.display_name,
            "description": char.description,
            "personality": {
                "extraversion": char.extraversion,
                "stability": char.stability,
                "openness": char.openness,
                "agreeableness": char.agreeableness,
                "conscientiousness": char.conscientiousness,
            },
            "verbal_quirks": char.verbal_quirks,
            "backstory": char.backstory,
            "boundaries": char.boundaries,
        }

    # ─── Relationship Endpoints ─────────────────────────────────────────────────

    @app.post("/relationship/{user_id}/advance", response_model=RelationshipResponse, tags=["Relationship"])
    async def advance_relationship(user_id: str) -> RelationshipResponse:
        """Advance a user's relationship level with their companion."""
        engine = get_engine()
        new_level = await engine.advance_relationship(user_id)
        return RelationshipResponse(
            user_id=user_id,
            relationship=new_level.value,
            nickname=new_level.nickname,
        )

    @app.get("/relationship/{user_id}", response_model=RelationshipResponse, tags=["Relationship"])
    async def get_relationship(user_id: str) -> RelationshipResponse:
        """Get current relationship level for a user."""
        engine = get_engine()
        context = await engine.get_context(user_id)
        return RelationshipResponse(
            user_id=user_id,
            relationship=context.relationship.value,
            nickname=context.relationship.nickname,
        )

    # ─── Health & Info ─────────────────────────────────────────────────────────

    @app.get("/health", tags=["System"])
    async def health_check() -> dict[str, Any]:
        """Health check endpoint."""
        return {
            "status": "healthy",
            "app": settings.app_name,
            "version": settings.app_version,
            "available_characters": [c.id for c in registry.list()],
            "active_engines": list(_engines.keys()),
        }

    return app


# ─── Main ──────────────────────────────────────────────────────────────────────


if __name__ == "__main__":
    import uvicorn

    app = create_app()
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower(),
    )
