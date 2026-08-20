from __future__ import annotations

from datetime import datetime, time, timedelta
from enum import StrEnum
from hashlib import sha256
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, Field


class NotificationKind(StrEnum):
    task_session = "task_session"
    overdue_follow_up = "overdue_follow_up"
    repeated_postponement = "repeated_postponement"
    daily_briefing = "daily_briefing"
    evening_review = "evening_review"


class NotificationCandidate(BaseModel):
    kind: NotificationKind
    title: str
    body: str
    scheduled_at: datetime
    task_id: str | None = None
    deep_link: str
    dedupe_key: str


class NotificationPolicy(BaseModel):
    enabled: bool = True
    timezone: str = "UTC"
    intensity: str = "balanced"
    quiet_hours_enabled: bool = True
    quiet_hours_start: time = time(22)
    quiet_hours_end: time = time(7)
    overdue_follow_up: bool = True


class NotificationTask(BaseModel):
    id: str
    title: str
    due_at: datetime | None = None
    status: str = "pending"
    priority: str = "medium"
    postponement_count: int = Field(default=0, ge=0)


class NotificationIntelligence:
    """Pure policy engine. Delivery/scheduling stays in the Expo client or a worker."""

    @staticmethod
    def _zone(policy: NotificationPolicy) -> ZoneInfo:
        try:
            return ZoneInfo(policy.timezone)
        except ZoneInfoNotFoundError:
            return ZoneInfo("UTC")

    @classmethod
    def outside_quiet_hours(cls, when: datetime, policy: NotificationPolicy) -> datetime:
        local = when.astimezone(cls._zone(policy))
        if not policy.quiet_hours_enabled:
            return local
        start, end, current = (
            policy.quiet_hours_start,
            policy.quiet_hours_end,
            local.timetz().replace(tzinfo=None),
        )
        quiet = start <= current < end if start < end else current >= start or current < end
        if not quiet:
            return local
        release_date = local.date() + timedelta(days=1 if current >= start and start >= end else 0)
        return datetime.combine(release_date, end, tzinfo=local.tzinfo)

    @staticmethod
    def dedupe(kind: NotificationKind, subject_id: str, event_at: datetime) -> str:
        raw = f"{kind}:{subject_id}:{event_at.isoformat()}".encode()
        return sha256(raw).hexdigest()[:32]

    def for_task(
        self,
        task: NotificationTask,
        policy: NotificationPolicy,
        now: datetime,
        prior_dedupe_keys: set[str] | None = None,
    ) -> list[NotificationCandidate]:
        if not policy.enabled or task.status in {"completed", "cancelled"} or task.due_at is None:
            return []
        seen = prior_dedupe_keys or set()
        candidates: list[NotificationCandidate] = []
        due = task.due_at.astimezone(self._zone(policy))
        lead_minutes = 15 if policy.intensity == "minimal" else 30
        session_at = self.outside_quiet_hours(due - timedelta(minutes=lead_minutes), policy)
        session_key = self.dedupe(NotificationKind.task_session, task.id, task.due_at)
        if session_at >= now.astimezone(self._zone(policy)) and session_key not in seen:
            candidates.append(
                NotificationCandidate(
                    kind=NotificationKind.task_session,
                    title="Ready when you are",
                    body=f"Ready for your {task.title} session?",
                    scheduled_at=session_at,
                    task_id=task.id,
                    deep_link=f"dayra://tasks/{task.id}",
                    dedupe_key=session_key,
                )
            )
        if policy.overdue_follow_up and due < now.astimezone(self._zone(policy)):
            follow_at = self.outside_quiet_hours(now + timedelta(minutes=5), policy)
            overdue_key = self.dedupe(NotificationKind.overdue_follow_up, task.id, task.due_at)
            if overdue_key not in seen:
                candidates.append(
                    NotificationCandidate(
                        kind=NotificationKind.overdue_follow_up,
                        title="Still important?",
                        body=f"You planned to do {task.title} earlier. Keep it, move it, or break it down?",
                        scheduled_at=follow_at,
                        task_id=task.id,
                        deep_link=f"dayra://tasks/{task.id}?accountability=1",
                        dedupe_key=overdue_key,
                    )
                )
        if task.postponement_count >= 3:
            repeat_key = self.dedupe(NotificationKind.repeated_postponement, task.id, task.due_at)
            if repeat_key not in seen:
                candidates.append(
                    NotificationCandidate(
                        kind=NotificationKind.repeated_postponement,
                        title="Let's make this easier",
                        body=f"{task.title} keeps moving. Want to find the blocker or choose a smaller next step?",
                        scheduled_at=self.outside_quiet_hours(now + timedelta(minutes=2), policy),
                        task_id=task.id,
                        deep_link=f"dayra://tasks/{task.id}?stuck=1",
                        dedupe_key=repeat_key,
                    )
                )
        return candidates
