from __future__ import annotations

from datetime import UTC, datetime, time
from typing import Any
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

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
    ListTasksInput,
    PostponeTaskInput,
    RecordBlockerInput,
    SaveMemoryInput,
    SearchMemoryInput,
    TaskIdInput,
    UpdateGoalInput,
    UpdateReminderInput,
    UpdateTaskInput,
)
from app.agents.tools import ToolHandler, ToolRegistry
from app.models import (
    Commitment,
    DailyReview,
    Goal,
    ItemStatus,
    Memory,
    Priority,
    Project,
    Reminder,
    ReminderStatus,
    Task,
    TaskEvent,
    TaskStatus,
)


def _uuid(value: str, label: str = "id") -> UUID:
    try:
        return UUID(value)
    except ValueError as exc:
        raise ValueError(f"Invalid {label}") from exc


def _task_data(task: Task) -> dict[str, Any]:
    return {
        "id": str(task.id),
        "title": task.title,
        "description": task.description,
        "status": task.status.value,
        "priority": task.priority.value,
        "due_at": task.due_at,
        "project_id": str(task.project_id) if task.project_id else None,
        "goal_id": str(task.goal_id) if task.goal_id else None,
        "postponement_count": task.postponement_count,
    }


class AgentToolService:
    """User-scoped database tools. The AI only sees the validated registry facade."""

    def __init__(self, session: AsyncSession, user_id: UUID):
        self.session = session
        self.user_id = user_id

    async def _task(self, value: str) -> Task:
        task = await self.session.scalar(
            select(Task).where(Task.id == _uuid(value, "task id"), Task.user_id == self.user_id)
        )
        if task is None:
            raise ValueError("Task not found")
        return task

    async def _owned_id(self, model: Any, value: str, label: str) -> UUID:
        identifier = _uuid(value, f"{label} id")
        exists = await self.session.scalar(
            select(model.id).where(model.id == identifier, model.user_id == self.user_id)
        )
        if exists is None:
            raise ValueError(f"{label.capitalize()} not found")
        return identifier

    async def _event(self, task: Task, event_type: str, note: str | None = None) -> None:
        self.session.add(
            TaskEvent(
                task_id=task.id,
                user_id=self.user_id,
                event_type=event_type,
                note=note,
                metadata_={},
                created_at=datetime.now(UTC),
            )
        )

    async def create_task(self, data: CreateTaskInput) -> dict[str, Any]:
        project_id = (
            await self._owned_id(Project, data.project_id, "project") if data.project_id else None
        )
        goal_id = await self._owned_id(Goal, data.goal_id, "goal") if data.goal_id else None
        task = Task(
            user_id=self.user_id,
            title=data.title,
            description=data.description,
            project_id=project_id,
            goal_id=goal_id,
            priority=Priority(data.priority.value),
            due_at=data.due_at,
            estimated_minutes=data.estimated_minutes,
            tags=data.tags,
        )
        self.session.add(task)
        await self.session.flush()
        await self._event(task, "created")
        return {"ok": True, "task": _task_data(task)}

    async def update_task(self, data: UpdateTaskInput) -> dict[str, Any]:
        task = await self._task(data.task_id)
        values = data.model_dump(exclude={"task_id"}, exclude_unset=True)
        if "project_id" in values:
            values["project_id"] = (
                await self._owned_id(Project, values["project_id"], "project")
                if values["project_id"]
                else None
            )
        if "goal_id" in values:
            values["goal_id"] = (
                await self._owned_id(Goal, values["goal_id"], "goal") if values["goal_id"] else None
            )
        if "status" in values:
            values["status"] = TaskStatus(values["status"])
        if "priority" in values:
            values["priority"] = Priority(values["priority"])
        for field, value in values.items():
            setattr(task, field, value)
        await self._event(task, "updated")
        return {"ok": True, "task": _task_data(task)}

    async def complete_task(self, data: TaskIdInput) -> dict[str, Any]:
        task = await self._task(data.task_id)
        task.status = TaskStatus.completed
        task.completed_at = datetime.now(UTC)
        await self._event(task, "completed")
        return {"ok": True, "task": _task_data(task)}

    async def postpone_task(self, data: PostponeTaskInput) -> dict[str, Any]:
        task = await self._task(data.task_id)
        previous = task.due_at
        task.due_at = data.due_at
        task.postponement_count += 1
        await self._event(task, "rescheduled", data.reason)
        return {
            "ok": True,
            "previous_due_at": previous,
            "task": _task_data(task),
            "needs_reconsideration": task.postponement_count >= 3,
        }

    async def cancel_task(self, data: CancelTaskInput) -> dict[str, Any]:
        task = await self._task(data.task_id)
        task.status = TaskStatus.cancelled
        await self._event(task, "cancelled", data.reason)
        return {"ok": True, "task": _task_data(task)}

    async def get_task(self, data: TaskIdInput) -> dict[str, Any]:
        task = await self._task(data.task_id)
        events = (
            await self.session.scalars(
                select(TaskEvent)
                .where(TaskEvent.task_id == task.id, TaskEvent.user_id == self.user_id)
                .order_by(TaskEvent.created_at.desc())
                .limit(20)
            )
        ).all()
        return {
            "task": _task_data(task),
            "events": [
                {"type": event.event_type, "note": event.note, "created_at": event.created_at}
                for event in events
            ],
        }

    async def list_tasks(self, data: ListTasksInput) -> dict[str, Any]:
        statement = select(Task).where(Task.user_id == self.user_id)
        if data.status:
            statement = statement.where(Task.status == TaskStatus(data.status.value))
        if data.project_id:
            statement = statement.where(Task.project_id == _uuid(data.project_id, "project id"))
        if data.goal_id:
            statement = statement.where(Task.goal_id == _uuid(data.goal_id, "goal id"))
        if data.due_from:
            statement = statement.where(Task.due_at >= data.due_from)
        if data.due_to:
            statement = statement.where(Task.due_at <= data.due_to)
        if data.query:
            query = f"%{data.query}%"
            statement = statement.where(or_(Task.title.ilike(query), Task.description.ilike(query)))
        tasks = (
            await self.session.scalars(
                statement.order_by(Task.due_at.asc().nullslast()).limit(data.limit)
            )
        ).all()
        return {"tasks": [_task_data(task) for task in tasks]}

    async def create_goal(self, data: CreateGoalInput) -> dict[str, Any]:
        deadline = datetime.combine(data.deadline, time.min, tzinfo=UTC) if data.deadline else None
        goal = Goal(
            user_id=self.user_id, title=data.title, description=data.description, deadline=deadline
        )
        self.session.add(goal)
        await self.session.flush()
        return {
            "ok": True,
            "goal": {"id": str(goal.id), "title": goal.title, "deadline": goal.deadline},
        }

    async def update_goal(self, data: UpdateGoalInput) -> dict[str, Any]:
        goal = await self.session.scalar(
            select(Goal).where(Goal.id == _uuid(data.goal_id), Goal.user_id == self.user_id)
        )
        if goal is None:
            raise ValueError("Goal not found")
        values = data.model_dump(exclude={"goal_id"}, exclude_unset=True)
        if "deadline" in values:
            values["deadline"] = (
                datetime.combine(values["deadline"], time.min, tzinfo=UTC)
                if values["deadline"]
                else None
            )
        if "status" in values:
            values["status"] = ItemStatus(values["status"])
        for field, value in values.items():
            setattr(goal, field, value)
        return {
            "ok": True,
            "goal": {"id": str(goal.id), "title": goal.title, "status": goal.status.value},
        }

    async def create_project(self, data: CreateProjectInput) -> dict[str, Any]:
        project = Project(user_id=self.user_id, title=data.title, description=data.description)
        self.session.add(project)
        await self.session.flush()
        return {"ok": True, "project": {"id": str(project.id), "title": project.title}}

    async def create_commitment(self, data: CreateCommitmentInput) -> dict[str, Any]:
        task_id = await self._owned_id(Task, data.task_id, "task") if data.task_id else None
        item = Commitment(
            user_id=self.user_id,
            text=data.statement,
            due_at=data.due_at,
            task_id=task_id,
        )
        self.session.add(item)
        await self.session.flush()
        return {
            "ok": True,
            "commitment": {"id": str(item.id), "text": item.text, "due_at": item.due_at},
        }

    async def create_reminder(self, data: CreateReminderInput) -> dict[str, Any]:
        task_id = await self._owned_id(Task, data.task_id, "task") if data.task_id else None
        commitment_id = (
            await self._owned_id(Commitment, data.commitment_id, "commitment")
            if data.commitment_id
            else None
        )
        reminder = Reminder(
            user_id=self.user_id,
            title=data.title,
            scheduled_at=data.remind_at,
            task_id=task_id,
            commitment_id=commitment_id,
            recurrence_rule=data.recurrence_rule,
        )
        self.session.add(reminder)
        await self.session.flush()
        return {
            "ok": True,
            "reminder": {
                "id": str(reminder.id),
                "title": reminder.title,
                "scheduled_at": reminder.scheduled_at,
            },
        }

    async def update_reminder(self, data: UpdateReminderInput) -> dict[str, Any]:
        reminder = await self.session.scalar(
            select(Reminder).where(
                Reminder.id == _uuid(data.reminder_id), Reminder.user_id == self.user_id
            )
        )
        if reminder is None:
            raise ValueError("Reminder not found")
        if data.title is not None:
            reminder.title = data.title
        if data.remind_at is not None:
            reminder.scheduled_at = data.remind_at
        if data.enabled is not None:
            reminder.status = ReminderStatus.scheduled if data.enabled else ReminderStatus.cancelled
        return {
            "ok": True,
            "reminder": {
                "id": str(reminder.id),
                "scheduled_at": reminder.scheduled_at,
                "status": reminder.status.value,
            },
        }

    async def get_today_tasks(self, _: BaseModel) -> dict[str, Any]:
        now = datetime.now(UTC)
        return await self.list_tasks(
            ListTasksInput(
                due_from=datetime.combine(now.date(), time.min, tzinfo=UTC),
                due_to=datetime.combine(now.date(), time.max, tzinfo=UTC),
                limit=30,
            )
        )

    async def get_upcoming_tasks(self, _: BaseModel) -> dict[str, Any]:
        return await self.list_tasks(ListTasksInput(due_from=datetime.now(UTC), limit=20))

    async def search_memory(self, data: SearchMemoryInput) -> dict[str, Any]:
        memories = (
            await self.session.scalars(
                select(Memory)
                .where(Memory.user_id == self.user_id, Memory.content.ilike(f"%{data.query}%"))
                .order_by(Memory.importance.desc(), Memory.updated_at.desc())
                .limit(data.limit)
            )
        ).all()
        return {
            "memories": [
                {"id": str(item.id), "content": item.content, "category": item.category}
                for item in memories
            ]
        }

    async def save_memory(self, data: SaveMemoryInput) -> dict[str, Any]:
        memory = Memory(
            user_id=self.user_id,
            content=data.content,
            category=data.category,
            importance=data.importance,
        )
        self.session.add(memory)
        await self.session.flush()
        return {"ok": True, "memory": {"id": str(memory.id), "content": memory.content}}

    async def create_task_event(self, data: CreateTaskEventInput) -> dict[str, Any]:
        task = await self._task(data.task_id)
        await self._event(task, data.event_type, data.detail)
        return {"ok": True}

    async def record_blocker(self, data: RecordBlockerInput) -> dict[str, Any]:
        task = await self._task(data.task_id)
        task.status = TaskStatus.blocked
        task.blocker_category = data.category.value
        task.blocker_note = data.detail
        await self._event(task, "blocked", data.detail)
        return {"ok": True, "task": _task_data(task)}

    async def create_daily_review(self, data: CreateDailyReviewInput) -> dict[str, Any]:
        review = await self.session.scalar(
            select(DailyReview).where(
                DailyReview.user_id == self.user_id, DailyReview.review_date == data.review_date
            )
        )
        structured = {
            "notes": data.notes,
            "blockers": data.blockers,
            "commitments": data.commitments,
        }
        if review:
            review.summary, review.structured_data = data.summary, structured
        else:
            review = DailyReview(
                user_id=self.user_id,
                review_date=data.review_date,
                summary=data.summary,
                structured_data=structured,
            )
            self.session.add(review)
            await self.session.flush()
        return {"ok": True, "review_id": str(review.id)}

    async def productivity_context(self, _: BaseModel) -> dict[str, Any]:
        return await self.analyze_progress(AnalyzeProgressInput(period="week"))

    async def analyze_progress(self, data: AnalyzeProgressInput) -> dict[str, Any]:
        days = {"day": 1, "week": 7, "month": 30}[data.period]
        cutoff = datetime.now(UTC).date().toordinal() - days
        # created_at is used for deterministic counts; due dates alone do not imply work happened.
        counts = (
            await self.session.execute(
                select(Task.status, func.count(Task.id))
                .where(Task.user_id == self.user_id)
                .group_by(Task.status)
            )
        ).all()
        return {
            "period": data.period,
            "status_counts": {status.value: count for status, count in counts},
            "window_days": days,
            "window_start_ordinal": cutoff,
        }

    def registry(self) -> ToolRegistry:
        names = (
            "create_task",
            "update_task",
            "complete_task",
            "postpone_task",
            "cancel_task",
            "get_task",
            "list_tasks",
            "create_goal",
            "update_goal",
            "create_project",
            "create_commitment",
            "create_reminder",
            "update_reminder",
            "get_today_tasks",
            "get_upcoming_tasks",
            "search_memory",
            "save_memory",
            "create_task_event",
            "record_blocker",
            "create_daily_review",
            "analyze_progress",
        )
        handlers: dict[str, ToolHandler] = {name: getattr(self, name) for name in names}
        handlers["get_productivity_context"] = self.productivity_context
        return ToolRegistry(handlers)
