from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel, ValidationError

from app.agents.contracts import (
    AnalyzeProgressInput,
    CancelTaskInput,
    CreateCommitmentInput,
    CreateDailyReviewInput,
    CreateGoalInput,
    CreateProjectInput,
    CreateReminderInput,
    CreateTaskEventInput,
    CreateTaskInput,
    EmptyInput,
    ListTasksInput,
    PostponeTaskInput,
    RecordBlockerInput,
    SaveMemoryInput,
    SearchMemoryInput,
    TaskIdInput,
    ToolDefinition,
    UpdateGoalInput,
    UpdateReminderInput,
    UpdateTaskInput,
)

ToolHandler = Callable[[BaseModel], Awaitable[Any]]


class ToolValidationError(ValueError):
    pass


TOOL_MODELS: dict[str, type[BaseModel]] = {
    "create_task": CreateTaskInput,
    "update_task": UpdateTaskInput,
    "complete_task": TaskIdInput,
    "postpone_task": PostponeTaskInput,
    "cancel_task": CancelTaskInput,
    "get_task": TaskIdInput,
    "list_tasks": ListTasksInput,
    "create_goal": CreateGoalInput,
    "update_goal": UpdateGoalInput,
    "create_project": CreateProjectInput,
    "create_commitment": CreateCommitmentInput,
    "create_reminder": CreateReminderInput,
    "update_reminder": UpdateReminderInput,
    "get_today_tasks": EmptyInput,
    "get_upcoming_tasks": EmptyInput,
    "search_memory": SearchMemoryInput,
    "save_memory": SaveMemoryInput,
    "create_task_event": CreateTaskEventInput,
    "record_blocker": RecordBlockerInput,
    "create_daily_review": CreateDailyReviewInput,
    "get_productivity_context": EmptyInput,
    "analyze_progress": AnalyzeProgressInput,
}

TOOL_DESCRIPTIONS = {
    "create_task": "Create one concrete action. Call separately for distinct actions.",
    "update_task": "Update fields on an existing task owned by the current user.",
    "complete_task": "Complete an existing task and preserve a completion event.",
    "postpone_task": "Move a task to a later time and preserve the reason/history.",
    "cancel_task": "Cancel a task. Do not use for project or goal deletion.",
    "get_task": "Fetch one task and its useful history.",
    "list_tasks": "Search or filter the current user's tasks.",
    "create_goal": "Create a larger desired outcome, not a concrete action.",
    "update_goal": "Update a current user's goal.",
    "create_project": "Create a collection of related work.",
    "create_commitment": "Record an explicit statement of intent by the user.",
    "create_reminder": "Schedule a reminder, optionally linked to a task or commitment.",
    "update_reminder": "Reschedule, rename, enable, or disable a reminder.",
    "get_today_tasks": "Get tasks relevant today in the user's timezone.",
    "get_upcoming_tasks": "Get the next upcoming tasks.",
    "search_memory": "Search selectively stored personal context.",
    "save_memory": "Save a durable fact only when useful or explicitly requested.",
    "create_task_event": "Record a meaningful task lifecycle event.",
    "record_blocker": "Record what got in the way and mark the task blocked.",
    "create_daily_review": "Store structured reflection extracted from the user's words.",
    "get_productivity_context": "Get compact current tasks, goals, blockers, and commitments.",
    "analyze_progress": "Compute evidence-based progress for a requested period.",
}


def tool_definitions() -> list[ToolDefinition]:
    return [
        ToolDefinition(
            name=name,
            description=TOOL_DESCRIPTIONS[name],
            input_schema=model.model_json_schema(),
        )
        for name, model in TOOL_MODELS.items()
    ]


def validate_tool_call(name: str, arguments: dict[str, Any]) -> BaseModel:
    model = TOOL_MODELS.get(name)
    if model is None:
        raise ToolValidationError(f"Unknown tool: {name}")
    try:
        return model.model_validate(arguments)
    except ValidationError as exc:
        raise ToolValidationError(f"Invalid arguments for {name}: {exc}") from exc


class ToolRegistry:
    def __init__(self, handlers: dict[str, ToolHandler]):
        self._handlers = handlers

    async def execute(self, name: str, arguments: dict[str, Any]) -> Any:
        validated = validate_tool_call(name, arguments)
        handler = self._handlers.get(name)
        if handler is None:
            raise ToolValidationError(f"Tool is not available in this context: {name}")
        return await handler(validated)
