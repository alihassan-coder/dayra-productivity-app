from typing import TypeVar
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import Base

ModelT = TypeVar("ModelT", bound=Base)


async def get_owned_or_404(
    session: AsyncSession, model: type[ModelT], item_id: UUID, user_id: UUID
) -> ModelT:
    item = await session.scalar(select(model).where(model.id == item_id, model.user_id == user_id))
    if item is None:
        raise HTTPException(status_code=404, detail=f"{model.__name__} not found")
    return item


async def paginate(session: AsyncSession, statement: Select, limit: int, offset: int):
    total = await session.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
    items = list((await session.scalars(statement.limit(limit).offset(offset))).all())
    return {"items": items, "total": total or 0, "limit": limit, "offset": offset}


async def validate_owned_reference(
    session: AsyncSession, model: type[ModelT], item_id: UUID | None, user_id: UUID
) -> None:
    if item_id is not None:
        await get_owned_or_404(session, model, item_id, user_id)
