from datetime import datetime, time
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import ItemStatus, Priority, ReminderStatus, TaskStatus
from app.schemas.common import OwnedEntity


class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=5000)
    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=5000)
    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    status: ItemStatus | None = None


class ProjectResponse(OwnedEntity):
    user_id: UUID
    title: str
    description: str | None
    color: str | None
    status: ItemStatus
    task_count: int = 0
    completed_task_count: int = 0


class GoalCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    project_id: UUID | None = None
    deadline: datetime | None = None


class GoalUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    project_id: UUID | None = None
    deadline: datetime | None = None
    status: ItemStatus | None = None
    ai_summary: str | None = Field(default=None, max_length=10000)


class GoalResponse(OwnedEntity):
    user_id: UUID
    project_id: UUID | None
    title: str
    description: str | None
    deadline: datetime | None
    status: ItemStatus
    ai_summary: str | None
    progress: int = 0


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=10000)
    project_id: UUID | None = None
    goal_id: UUID | None = None
    priority: Priority = Priority.medium
    due_at: datetime | None = None
    estimated_minutes: int | None = Field(default=None, ge=1, le=10080)
    tags: list[str] = Field(default_factory=list, max_length=20)
    notes: str | None = Field(default=None, max_length=20000)

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        return list(dict.fromkeys(tag.strip().casefold() for tag in value if tag.strip()))


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=10000)
    project_id: UUID | None = None
    goal_id: UUID | None = None
    status: TaskStatus | None = None
    priority: Priority | None = None
    due_at: datetime | None = None
    estimated_minutes: int | None = Field(default=None, ge=1, le=10080)
    tags: list[str] | None = Field(default=None, max_length=20)
    notes: str | None = Field(default=None, max_length=20000)
    blocker_category: Literal[
        "low_energy", "technical_blocker", "priority_changed", "unclear_next_step",
        "time_constraint", "forgot", "too_large", "external_dependency", "other"
    ] | None = None
    blocker_note: str | None = Field(default=None, max_length=5000)


class TaskPostpone(BaseModel):
    due_at: datetime
    reason: str | None = Field(default=None, max_length=1000)


class TaskBlock(BaseModel):
    category: Literal[
        "low_energy", "technical_blocker", "priority_changed", "unclear_next_step",
        "time_constraint", "forgot", "too_large", "external_dependency", "other"
    ]
    note: str = Field(min_length=1, max_length=5000)


class TaskEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    event_type: str
    note: str | None
    metadata_: dict
    created_at: datetime


class TaskResponse(OwnedEntity):
    user_id: UUID
    project_id: UUID | None
    goal_id: UUID | None
    title: str
    description: str | None
    status: TaskStatus
    priority: Priority
    due_at: datetime | None
    estimated_minutes: int | None
    tags: list[str]
    notes: str | None
    blocker_category: str | None
    blocker_note: str | None
    postponement_count: int
    completed_at: datetime | None
    events: list[TaskEventResponse] = []


class CommitmentCreate(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    task_id: UUID | None = None
    due_at: datetime | None = None


class CommitmentUpdate(BaseModel):
    text: str | None = Field(default=None, min_length=1, max_length=500)
    due_at: datetime | None = None
    fulfilled: bool | None = None
    cancelled: bool | None = None


class CommitmentResponse(OwnedEntity):
    user_id: UUID
    task_id: UUID | None
    text: str
    due_at: datetime | None
    fulfilled_at: datetime | None
    cancelled_at: datetime | None


class ReminderCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str | None = Field(default=None, max_length=2000)
    scheduled_at: datetime
    task_id: UUID | None = None
    commitment_id: UUID | None = None
    recurrence_rule: str | None = Field(default=None, max_length=200)


class ReminderUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    body: str | None = Field(default=None, max_length=2000)
    scheduled_at: datetime | None = None
    recurrence_rule: str | None = Field(default=None, max_length=200)
    status: ReminderStatus | None = None


class ReminderResponse(OwnedEntity):
    user_id: UUID
    task_id: UUID | None
    commitment_id: UUID | None
    title: str
    body: str | None
    scheduled_at: datetime
    recurrence_rule: str | None
    status: ReminderStatus
    sent_at: datetime | None


class UserPreferenceUpdate(BaseModel):
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    theme: Literal["light", "dark", "system", "paper", "midnight", "clay"] | None = None
    ai_tone: Literal["calm", "direct", "encouraging", "balanced"] | None = None
    locale: str | None = Field(default=None, min_length=2, max_length=16)


class UserPreferenceResponse(OwnedEntity):
    user_id: UUID
    timezone: str
    theme: str
    ai_tone: str
    locale: str


class NotificationPreferenceUpdate(BaseModel):
    enabled: bool | None = None
    daily_briefing_enabled: bool | None = None
    daily_briefing_time: time | None = None
    evening_review_enabled: bool | None = None
    evening_review_time: time | None = None
    overdue_follow_up: bool | None = None
    quiet_hours_enabled: bool | None = None
    quiet_hours_start: time | None = None
    quiet_hours_end: time | None = None
    intensity: Literal["minimal", "balanced", "proactive"] | None = None


class NotificationPreferenceResponse(OwnedEntity):
    user_id: UUID
    enabled: bool
    daily_briefing_enabled: bool
    daily_briefing_time: time
    evening_review_enabled: bool
    evening_review_time: time
    overdue_follow_up: bool
    quiet_hours_enabled: bool
    quiet_hours_start: time
    quiet_hours_end: time
    intensity: str


class NotificationDeviceCreate(BaseModel):
    push_token: str = Field(min_length=10, max_length=255)
    platform: Literal["ios", "android"]
    device_name: str | None = Field(default=None, max_length=100)


class NotificationDeviceResponse(OwnedEntity):
    user_id: UUID
    push_token: str
    platform: str
    device_name: str | None
    active: bool
    last_seen_at: datetime
