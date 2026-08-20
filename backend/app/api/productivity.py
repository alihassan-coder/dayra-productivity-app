from datetime import UTC, datetime, time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.api.deps import CurrentUser, SessionDep
from app.models import (
    Commitment,
    DailyReview,
    Task,
    TaskEvent,
    TaskStatus,
    UserPreference,
    WeeklyReview,
)

router = APIRouter(tags=["Productivity"])


def user_zone(value: str | None) -> ZoneInfo:
    try:
        return ZoneInfo(value or "UTC")
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


@router.get("/productivity/today")
async def today(user: CurrentUser, session: SessionDep):
    preference = await session.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    zone = user_zone(preference.timezone if preference else None)
    local_now = datetime.now(UTC).astimezone(zone)
    start = datetime.combine(local_now.date(), time.min, zone).astimezone(UTC)
    end = datetime.combine(local_now.date(), time.max, zone).astimezone(UTC)
    tasks = list((await session.scalars(
        select(Task).where(
            Task.user_id == user.id,
            Task.status.not_in((TaskStatus.completed, TaskStatus.cancelled)),
            Task.due_at.is_not(None),
            Task.due_at <= end,
        ).order_by(Task.priority.desc(), Task.due_at)
    )).all())
    completed_today = await session.scalar(select(func.count(Task.id)).where(
        Task.user_id == user.id, Task.completed_at >= start, Task.completed_at <= end
    ))
    commitments = list((await session.scalars(select(Commitment).where(
        Commitment.user_id == user.id,
        Commitment.cancelled_at.is_(None),
        Commitment.fulfilled_at.is_(None),
        Commitment.due_at.is_not(None),
        Commitment.due_at <= end,
    ).order_by(Commitment.due_at))).all())
    completed_count = completed_today or 0
    return {
        "greeting_name": user.name,
        "local_time": local_now.isoformat(),
        "timezone": str(zone),
        "focus": tasks[0] if tasks else None,
        "tasks": tasks,
        "completed_count": completed_count,
        "total_count": completed_count + len(tasks),
        "progress": {"completed": completed_count, "remaining": len(tasks)},
        "commitments": commitments,
        "insight": {
            "title": "A clear next step" if tasks else "Your day is clear",
            "body": "Start with one meaningful next action." if tasks else "Nothing is waiting for you today.",
        },
    }


@router.get("/history")
async def history(user: CurrentUser, session: SessionDep, limit: int = Query(50, ge=1, le=100)):
    event_rows = (await session.execute(
        select(TaskEvent, Task.title).join(Task, Task.id == TaskEvent.task_id).where(
            TaskEvent.user_id == user.id
        ).order_by(TaskEvent.created_at.desc()).limit(limit)
    )).all()
    daily = list((await session.scalars(select(DailyReview).where(DailyReview.user_id == user.id).order_by(DailyReview.review_date.desc()).limit(14))).all())
    weekly = list((await session.scalars(select(WeeklyReview).where(WeeklyReview.user_id == user.id).order_by(WeeklyReview.week_start.desc()).limit(8))).all())
    activities = [
        {
            "id": event.id,
            "type": f"task_{event.event_type}",
            "title": title,
            "detail": event.note,
            "created_at": event.created_at,
        }
        for event, title in event_rows
    ]
    activities.extend({
        "id": review.id,
        "type": "daily_review",
        "title": "Daily review",
        "detail": review.summary,
        "created_at": review.created_at,
    } for review in daily)
    activities.extend({
        "id": review.id,
        "type": "weekly_review",
        "title": "Weekly review",
        "detail": review.summary,
        "created_at": review.created_at,
    } for review in weekly)
    return sorted(activities, key=lambda item: item["created_at"], reverse=True)[:limit]
