from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_session
from app.models import DailyReview, Goal, ItemStatus, Task, TaskEvent, TaskStatus, User

router = APIRouter(prefix="/reviews", tags=["reviews"])


class DailyReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    review_date: date = Field(default_factory=date.today)
    summary: str | None = Field(default=None, max_length=5000)
    completed_task_ids: list[UUID] = Field(default_factory=list, max_length=100)
    incomplete_task_ids: list[UUID] = Field(default_factory=list, max_length=100)
    blockers: list[str] = Field(default_factory=list, max_length=30)
    commitments: list[str] = Field(default_factory=list, max_length=30)
    notes: str | None = Field(default=None, max_length=5000)


class DailyReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    review_date: date
    summary: str | None
    structured_data: dict[str, Any]


@router.get("/daily", response_model=list[DailyReviewOut])
async def daily_reviews(
    limit: int = Query(default=14, ge=1, le=60),
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> list[DailyReview]:
    return list(
        (
            await session.scalars(
                select(DailyReview)
                .where(DailyReview.user_id == user.id)
                .order_by(DailyReview.review_date.desc())
                .limit(limit)
            )
        ).all()
    )


@router.get("/daily/today")
async def today_review(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> dict[str, Any] | None:
    today = date.today()
    review = await session.scalar(
        select(DailyReview).where(DailyReview.user_id == user.id, DailyReview.review_date == today)
    )
    if review is None:
        return None
    start_at = datetime.combine(today, time.min, tzinfo=UTC)
    end_at = start_at + timedelta(days=1)
    completed = list(
        (
            await session.scalars(
                select(Task).where(
                    Task.user_id == user.id,
                    Task.completed_at >= start_at,
                    Task.completed_at < end_at,
                )
            )
        ).all()
    )
    still_open = list(
        (
            await session.scalars(
                select(Task).where(
                    Task.user_id == user.id,
                    Task.due_at >= start_at,
                    Task.due_at < end_at,
                    Task.status.not_in((TaskStatus.completed, TaskStatus.cancelled)),
                )
            )
        ).all()
    )
    structured = review.structured_data or {}
    return {
        "id": str(review.id),
        "period_start": today,
        "summary": review.summary,
        "notes": structured.get("notes"),
        "completed_tasks": [{"id": str(task.id), "title": task.title} for task in completed],
        "incomplete_tasks": [{"id": str(task.id), "title": task.title} for task in still_open],
        "blockers": structured.get("blockers", []),
    }


@router.post("/daily", response_model=DailyReviewOut)
async def save_daily_review(
    payload: DailyReviewInput,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> DailyReview:
    review = await session.scalar(
        select(DailyReview).where(
            DailyReview.user_id == user.id, DailyReview.review_date == payload.review_date
        )
    )
    structured = payload.model_dump(mode="json", exclude={"review_date", "summary"})
    if review is None:
        review = DailyReview(user_id=user.id, review_date=payload.review_date)
        session.add(review)
    review.summary = payload.summary
    review.structured_data = structured
    await session.commit()
    await session.refresh(review)
    return review


@router.get("/weekly")
@router.get("/weekly/current")
async def weekly_review(
    week_start: date | None = None,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    today = date.today()
    start = week_start or (today - timedelta(days=today.weekday()))
    start_at = datetime.combine(start, time.min, tzinfo=UTC)
    end_at = start_at + timedelta(days=7)
    completed = list(
        (
            await session.scalars(
                select(Task).where(
                    Task.user_id == user.id,
                    Task.completed_at >= start_at,
                    Task.completed_at < end_at,
                )
            )
        ).all()
    )
    events = (
        await session.execute(
            select(TaskEvent.event_type, func.count(TaskEvent.id))
            .where(
                TaskEvent.user_id == user.id,
                TaskEvent.created_at >= start_at,
                TaskEvent.created_at < end_at,
            )
            .group_by(TaskEvent.event_type)
        )
    ).all()
    blockers = list(
        (
            await session.scalars(
                select(Task).where(Task.user_id == user.id, Task.status == TaskStatus.blocked)
            )
        ).all()
    )
    goals = list(
        (
            await session.scalars(
                select(Goal)
                .where(Goal.user_id == user.id, Goal.status == ItemStatus.active)
                .limit(10)
            )
        ).all()
    )
    categories: dict[str, int] = {}
    for task in blockers:
        key = task.blocker_category or "other"
        categories[key] = categories.get(key, 0) + 1
    observation = _weekly_observation(len(completed), dict(events), categories)
    return {
        "id": f"week-{start.isoformat()}",
        "period_start": start,
        "week_start": start,
        "week_end": start + timedelta(days=6),
        "completed_tasks": [{"id": str(task.id), "title": task.title} for task in completed],
        "task_events": {kind: count for kind, count in events},
        "active_goals": [{"id": str(goal.id), "title": goal.title} for goal in goals],
        "recurring_blockers": sorted(categories.items(), key=lambda item: item[1], reverse=True),
        "blockers": [name.replace("_", " ") for name in categories],
        "summary": observation,
        "observation": observation,
    }


def _weekly_observation(completed: int, events: dict[str, int], blockers: dict[str, int]) -> str:
    if blockers:
        top = max(blockers, key=blockers.get)
        return f"Your most common recorded blocker is {top.replace('_', ' ')}. Choose one smaller next action for that work."
    if events.get("rescheduled", 0) >= 3:
        return "Several tasks moved this week. Review whether they are still important or need smaller next steps."
    if completed:
        return f"You completed {completed} task{'s' if completed != 1 else ''} this week."
    return "There is not enough completed-work history yet for a useful weekly pattern."
