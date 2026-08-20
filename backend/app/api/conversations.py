from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_session
from app.models import Conversation, Message, User

router = APIRouter(prefix="/conversations", tags=["conversations"])


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str | None
    last_message_at: datetime | None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    role: str
    content: str
    created_at: datetime


@router.get("", response_model=list[ConversationOut])
async def conversations(
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> list[Conversation]:
    return list(
        (
            await session.scalars(
                select(Conversation)
                .where(Conversation.user_id == user.id)
                .order_by(Conversation.last_message_at.desc().nullslast())
                .offset(offset)
                .limit(limit)
            )
        ).all()
    )


@router.get("/current/messages", response_model=list[MessageOut])
async def current_conversation_messages(
    limit: int = Query(default=40, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> list[Message]:
    conversation_id = await session.scalar(
        select(Conversation.id)
        .where(Conversation.user_id == user.id)
        .order_by(Conversation.last_message_at.desc().nullslast())
        .limit(1)
    )
    if conversation_id is None:
        return []
    rows = (
        await session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id, Message.user_id == user.id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
    ).all()
    return list(reversed(rows))


@router.get("/{conversation_id}", response_model=list[MessageOut])
async def conversation_messages(
    conversation_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    before_id: UUID | None = None,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> list[Message]:
    exists = await session.scalar(
        select(Conversation.id).where(
            Conversation.id == conversation_id, Conversation.user_id == user.id
        )
    )
    if exists is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    statement = select(Message).where(
        Message.conversation_id == conversation_id, Message.user_id == user.id
    )
    if before_id:
        cursor = await session.scalar(
            select(Message).where(Message.id == before_id, Message.user_id == user.id)
        )
        if cursor:
            statement = statement.where(Message.created_at < cursor.created_at)
    rows = (await session.scalars(statement.order_by(Message.created_at.desc()).limit(limit))).all()
    return list(reversed(rows))
