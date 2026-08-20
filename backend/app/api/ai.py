from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.provider import AIProviderError
from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_session
from app.models import User
from app.services.dayra import DayraService
from app.services.voice import VoiceTranscriber

router = APIRouter(prefix="/ai", tags=["ai"])


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: UUID | None = None
    current_task_id: UUID | None = None
    mode: str = Field(default="conversation", pattern="^(conversation|stuck|daily_review)$")


class ChatMessage(BaseModel):
    id: UUID
    role: str
    content: str
    created_at: datetime


class ChatResponse(BaseModel):
    conversation_id: UUID
    message: ChatMessage
    response: str
    provider: str
    model: str
    transcript: str | None = None


async def _chat(payload: ChatRequest, session: AsyncSession, user: User) -> ChatResponse:
    prefix = {
        "conversation": "",
        "stuck": "I'm stuck. Help me using my current work context. ",
        "daily_review": "This is my daily reflection. Extract and save a daily review when useful. ",
    }[payload.mode]
    try:
        conversation, response, assistant_message = await DayraService(
            session, user, settings
        ).chat(
            prefix + payload.message,
            payload.conversation_id,
            payload.current_task_id if payload.mode == "stuck" else None,
        )
    except ValueError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except AIProviderError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    return ChatResponse(
        conversation_id=conversation.id,
        message=ChatMessage(
            id=assistant_message.id,
            role=assistant_message.role,
            content=assistant_message.content,
            created_at=assistant_message.created_at,
        ),
        response=response.content,
        provider=response.provider,
        model=response.model,
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> ChatResponse:
    return await _chat(payload, session, user)


@router.post("/voice", response_model=ChatResponse)
async def voice(
    audio: Annotated[UploadFile, File(description="A voice recording up to 20 MB")],
    conversation_id: UUID | None = None,
    mode: str = "conversation",
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> ChatResponse:
    provider = settings.voice_transcription_provider
    key = getattr(settings, f"{provider}_api_key", "")
    if not key:
        raise HTTPException(status_code=503, detail=f"{provider.upper()}_API_KEY is not configured")
    try:
        transcript = await VoiceTranscriber(
            provider, key, settings.voice_transcription_model
        ).transcribe(
            await audio.read(), audio.filename or "recording.m4a", audio.content_type or "audio/mp4"
        )
        result = await _chat(
            ChatRequest(message=transcript, conversation_id=conversation_id, mode=mode),
            session,
            user,
        )
        result.transcript = transcript
        return result
    except (ValueError, AIProviderError) as exc:
        await session.rollback()
        raise HTTPException(
            status_code=422 if isinstance(exc, ValueError) else 503, detail=str(exc)
        ) from exc
