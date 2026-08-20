from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_session
from app.models import Task, TaskEvent, TaskStatus, User

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("")
async def insights(
    session: AsyncSession = Depends(get_session), user: User = Depends(get_current_user)
) -> dict[str, Any]:
    since = datetime.now(UTC) - timedelta(days=30)
    statuses = (
        await session.execute(
            select(Task.status, func.count(Task.id))
            .where(Task.user_id == user.id)
            .group_by(Task.status)
        )
    ).all()
    completed_recently = (
        await session.scalar(
            select(func.count(Task.id)).where(Task.user_id == user.id, Task.completed_at >= since)
        )
        or 0
    )
    event_counts = (
        await session.execute(
            select(TaskEvent.event_type, func.count(TaskEvent.id))
            .where(TaskEvent.user_id == user.id, TaskEvent.created_at >= since)
            .group_by(TaskEvent.event_type)
        )
    ).all()
    overdue = (
        await session.scalar(
            select(func.count(Task.id)).where(
                Task.user_id == user.id,
                Task.due_at < datetime.now(UTC),
                Task.status.not_in((TaskStatus.completed, TaskStatus.cancelled)),
            )
        )
        or 0
    )
    events = {kind: count for kind, count in event_counts}
    observations = []
    if events.get("rescheduled", 0) >= 3:
        observations.append(
            {
                "id": "repeated-postponement",
                "title": "Some work keeps moving",
                "body": "Choose one frequently postponed task and make its next action smaller.",
            }
        )
    if overdue:
        observations.append(
            {
                "id": "overdue-work",
                "title": "A few plans need a decision",
                "body": (
                    f"You have {overdue} overdue task{'s' if overdue != 1 else ''}. "
                    "Keep, move, or cancel them."
                ),
            }
        )
    return {
        "period_days": 30,
        "completed": completed_recently,
        "completed_this_week": completed_recently,
        "postponed_this_week": events.get("rescheduled", 0),
        "overdue": overdue,
        "status_counts": {status.value: count for status, count in statuses},
        "event_counts": events,
        "insights": observations,
    }
