from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ToolCall(BaseModel):
    id: str
    name: str
    arguments: dict[str, Any]


class AgentMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str = ""
    tool_calls: list[ToolCall] = Field(default_factory=list)
    tool_call_id: str | None = None
    tool_name: str | None = None


class AgentResponse(BaseModel):
    content: str
    tool_calls: list[ToolCall] = Field(default_factory=list)
    provider: str
    model: str


class ToolDefinition(BaseModel):
    name: str
    description: str
    input_schema: dict[str, Any]


class TaskStatus(StrEnum):
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"
    blocked = "blocked"
    cancelled = "cancelled"


class TaskPriority(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"
    urgent = "urgent"


class BlockerCategory(StrEnum):
    low_energy = "low_energy"
    technical_blocker = "technical_blocker"
    priority_changed = "priority_changed"
    unclear_next_step = "unclear_next_step"
    time_constraint = "time_constraint"
    forgot = "forgot"
    too_large = "too_large"
    external_dependency = "external_dependency"
    other = "other"


class StrictToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TaskIdInput(StrictToolInput):
    task_id: str = Field(min_length=1)


class CreateTaskInput(StrictToolInput):
    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=4000)
    project_id: str | None = None
    goal_id: str | None = None
    priority: TaskPriority = TaskPriority.medium
    due_at: datetime | None = None
    estimated_minutes: int | None = Field(default=None, ge=1, le=1440)
    tags: list[str] = Field(default_factory=list, max_length=12)

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("title cannot be blank")
        return value


class UpdateTaskInput(TaskIdInput):
    title: str | None = Field(default=None, min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=4000)
    project_id: str | None = None
    goal_id: str | None = None
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_at: datetime | None = None
    estimated_minutes: int | None = Field(default=None, ge=1, le=1440)


class PostponeTaskInput(TaskIdInput):
    due_at: datetime
    reason: str | None = Field(default=None, max_length=1000)


class CancelTaskInput(TaskIdInput):
    reason: str | None = Field(default=None, max_length=1000)


class ListTasksInput(StrictToolInput):
    status: TaskStatus | None = None
    project_id: str | None = None
    goal_id: str | None = None
    due_from: datetime | None = None
    due_to: datetime | None = None
    query: str | None = Field(default=None, max_length=200)
    limit: int = Field(default=20, ge=1, le=50)


class CreateGoalInput(StrictToolInput):
    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=4000)
    deadline: date | None = None


class UpdateGoalInput(StrictToolInput):
    goal_id: str
    title: str | None = Field(default=None, min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=4000)
    deadline: date | None = None
    status: Literal["active", "completed", "archived"] | None = None


class CreateProjectInput(StrictToolInput):
    title: str = Field(min_length=1, max_length=240)
    description: str | None = Field(default=None, max_length=4000)
    goal_id: str | None = None


class CreateCommitmentInput(StrictToolInput):
    statement: str = Field(min_length=1, max_length=1000)
    due_at: datetime | None = None
    task_id: str | None = None


class CreateReminderInput(StrictToolInput):
    title: str = Field(min_length=1, max_length=240)
    remind_at: datetime
    task_id: str | None = None
    commitment_id: str | None = None
    recurrence_rule: str | None = Field(default=None, max_length=200)


class UpdateReminderInput(StrictToolInput):
    reminder_id: str
    title: str | None = Field(default=None, min_length=1, max_length=240)
    remind_at: datetime | None = None
    enabled: bool | None = None


class SaveMemoryInput(StrictToolInput):
    content: str = Field(min_length=1, max_length=2000)
    category: Literal["preference", "fact", "project_context", "goal_context"] = "fact"
    importance: int = Field(default=3, ge=1, le=5)


class SearchMemoryInput(StrictToolInput):
    query: str = Field(min_length=1, max_length=300)
    limit: int = Field(default=5, ge=1, le=20)


class RecordBlockerInput(TaskIdInput):
    detail: str = Field(min_length=1, max_length=2000)
    category: BlockerCategory = BlockerCategory.other


class CreateTaskEventInput(TaskIdInput):
    event_type: Literal["started", "paused", "rescheduled", "blocked", "completed", "cancelled"]
    detail: str | None = Field(default=None, max_length=2000)


class CreateDailyReviewInput(StrictToolInput):
    review_date: date
    notes: str | None = Field(default=None, max_length=5000)
    summary: str = Field(min_length=1, max_length=3000)
    blockers: list[str] = Field(default_factory=list, max_length=20)
    commitments: list[str] = Field(default_factory=list, max_length=20)


class AnalyzeProgressInput(StrictToolInput):
    period: Literal["day", "week", "month"] = "week"


class EmptyInput(StrictToolInput):
    pass
