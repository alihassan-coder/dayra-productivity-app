from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_session
from app.models import Memory, User

router = APIRouter(prefix="/memories", tags=["memories"])


class MemoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    key: str | None
    content: str
    category: str
    importance: int
    created_at: datetime
    updated_at: datetime


class MemoryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: str | None = Field(default=None, min_length=1, max_length=2000)
    category: str | None = Field(default=None, min_length=1, max_length=40)
    importance: int | None = Field(default=None, ge=1, le=5)


@router.get("", response_model=list[MemoryOut])
async def list_memories(
    query: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> list[Memory]:
    statement = select(Memory).where(Memory.user_id == user.id)
    if query:
        pattern = f"%{query}%"
        statement = statement.where(or_(Memory.content.ilike(pattern), Memory.key.ilike(pattern)))
    return list(
        (
            await session.scalars(
                statement.order_by(Memory.importance.desc(), Memory.updated_at.desc())
                .offset(offset)
                .limit(limit)
            )
        ).all()
    )


@router.patch("/{memory_id}", response_model=MemoryOut)
async def update_memory(
    memory_id: UUID,
    payload: MemoryUpdate,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> Memory:
    memory = await session.scalar(
        select(Memory).where(Memory.id == memory_id, Memory.user_id == user.id)
    )
    if memory is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(memory, field, value)
    await session.commit()
    await session.refresh(memory)
    return memory


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_memory(
    memory_id: UUID,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> Response:
    memory = await session.scalar(
        select(Memory).where(Memory.id == memory_id, Memory.user_id == user.id)
    )
    if memory is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    await session.delete(memory)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
