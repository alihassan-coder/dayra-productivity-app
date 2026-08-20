from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Query, Response
from sqlalchemy import select

from app.api.deps import CurrentUser, SessionDep
from app.api.helpers import get_owned_or_404, paginate, validate_owned_reference
from app.models import Commitment, Task
from app.schemas.productivity import CommitmentCreate, CommitmentResponse, CommitmentUpdate

router = APIRouter(prefix="/commitments", tags=["Commitments"])


@router.get("")
async def list_commitments(user: CurrentUser, session: SessionDep, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)):
    query = select(Commitment).where(Commitment.user_id == user.id).order_by(Commitment.due_at.asc().nullslast())
    return await paginate(session, query, limit, offset)


@router.post("", response_model=CommitmentResponse, status_code=201)
async def create_commitment(data: CommitmentCreate, user: CurrentUser, session: SessionDep):
    await validate_owned_reference(session, Task, data.task_id, user.id)
    item = Commitment(user_id=user.id, **data.model_dump())
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return item


@router.patch("/{commitment_id}", response_model=CommitmentResponse)
async def update_commitment(commitment_id: UUID, data: CommitmentUpdate, user: CurrentUser, session: SessionDep):
    item = await get_owned_or_404(session, Commitment, commitment_id, user.id)
    changes = data.model_dump(exclude_unset=True)
    fulfilled = changes.pop("fulfilled", None)
    cancelled = changes.pop("cancelled", None)
    for field, value in changes.items():
        setattr(item, field, value)
    if fulfilled is not None:
        item.fulfilled_at = datetime.now(UTC) if fulfilled else None
    if cancelled is not None:
        item.cancelled_at = datetime.now(UTC) if cancelled else None
    await session.commit()
    await session.refresh(item)
    return item


@router.delete("/{commitment_id}", status_code=204)
async def delete_commitment(commitment_id: UUID, user: CurrentUser, session: SessionDep):
    await session.delete(await get_owned_or_404(session, Commitment, commitment_id, user.id))
    await session.commit()
    return Response(status_code=204)
