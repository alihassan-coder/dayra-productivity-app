from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.context import ProductivityContext
from app.agents.contracts import AgentMessage, AgentResponse
from app.agents.provider import AIProviderError, ProviderConfig, build_provider
from app.agents.service import ProductivityAgent
from app.core.config import Settings
from app.models import (
    Commitment,
    Conversation,
    Goal,
    ItemStatus,
    Memory,
    Message,
    Task,
    TaskEvent,
    TaskStatus,
    User,
    UserPreference,
)
from app.services.agent_tools import AgentToolService, _task_data


def provider_config(settings: Settings) -> ProviderConfig:
    provider = settings.ai_provider
    key = getattr(settings, f"{provider}_api_key")
    model = getattr(settings, f"{provider}_model")
    if not key:
        raise AIProviderError(f"{provider.upper()}_API_KEY is not configured")
    return ProviderConfig(provider=provider, api_key=key, model=model)


class DayraService:
    def __init__(self, session: AsyncSession, user: User, settings: Settings):
        self.session = session
        self.user = user
        self.settings = settings

    async def _current_task_context(self, task_id: UUID | None) -> dict | None:
        if task_id is None:
            return None
        task = await self.session.scalar(
            select(Task).where(Task.id == task_id, Task.user_id == self.user.id)
        )
        if task is None:
            raise ValueError("Current task not found")
        events = (
            await self.session.scalars(
                select(TaskEvent)
                .where(TaskEvent.task_id == task.id, TaskEvent.user_id == self.user.id)
                .order_by(TaskEvent.created_at.desc())
                .limit(20)
            )
        ).all()
        return {
            **_task_data(task),
            "notes": task.notes,
            "blocker_category": task.blocker_category,
            "blocker_note": task.blocker_note,
            "history": [
                {
                    "type": event.event_type,
                    "note": event.note,
                    "created_at": event.created_at,
                }
                for event in reversed(events)
            ],
        }

    async def _context(self, current_task_id: UUID | None = None) -> ProductivityContext:
        preference = await self.session.scalar(
            select(UserPreference).where(UserPreference.user_id == self.user.id)
        )
        timezone_name = preference.timezone if preference else "UTC"
        try:
            zone = ZoneInfo(timezone_name)
        except ZoneInfoNotFoundError:
            timezone_name, zone = "UTC", ZoneInfo("UTC")
        now = datetime.now(zone)
        day_start = datetime.combine(now.date(), time.min, tzinfo=zone).astimezone(UTC)
        day_end = day_start + timedelta(days=1)
        today = (
            await self.session.scalars(
                select(Task)
                .where(
                    Task.user_id == self.user.id,
                    Task.due_at >= day_start,
                    Task.due_at < day_end,
                    Task.status.not_in((TaskStatus.completed, TaskStatus.cancelled)),
                )
                .order_by(Task.priority.desc(), Task.due_at)
                .limit(15)
            )
        ).all()
        overdue = (
            await self.session.scalars(
                select(Task)
                .where(
                    Task.user_id == self.user.id,
                    Task.due_at < datetime.now(UTC),
                    Task.status.not_in((TaskStatus.completed, TaskStatus.cancelled)),
                )
                .order_by(Task.due_at.desc())
                .limit(8)
            )
        ).all()
        goals = (
            await self.session.scalars(
                select(Goal)
                .where(Goal.user_id == self.user.id, Goal.status == ItemStatus.active)
                .order_by(Goal.deadline.asc().nullslast())
                .limit(8)
            )
        ).all()
        commitments = (
            await self.session.scalars(
                select(Commitment)
                .where(
                    Commitment.user_id == self.user.id,
                    Commitment.cancelled_at.is_(None),
                    Commitment.fulfilled_at.is_(None),
                )
                .order_by(Commitment.due_at.asc().nullslast())
                .limit(8)
            )
        ).all()
        memories = (
            await self.session.scalars(
                select(Memory)
                .where(Memory.user_id == self.user.id)
                .order_by(Memory.importance.desc(), Memory.updated_at.desc())
                .limit(6)
            )
        ).all()
        events = (
            await self.session.scalars(
                select(TaskEvent)
                .where(TaskEvent.user_id == self.user.id)
                .order_by(TaskEvent.created_at.desc())
                .limit(10)
            )
        ).all()
        return ProductivityContext(
            user_name=self.user.name,
            timezone=timezone_name,
            now=now,
            today_tasks=[_task_data(task) for task in today],
            overdue_tasks=[_task_data(task) for task in overdue],
            active_goals=[
                {"id": str(goal.id), "title": goal.title, "deadline": goal.deadline}
                for goal in goals
            ],
            recent_commitments=[
                {"id": str(item.id), "text": item.text, "due_at": item.due_at}
                for item in commitments
            ],
            relevant_memories=[
                {"id": str(item.id), "content": item.content, "category": item.category}
                for item in memories
            ],
            recent_events=[
                {"task_id": str(item.task_id), "type": item.event_type, "note": item.note}
                for item in events
            ],
            current_task=await self._current_task_context(current_task_id),
        )

    async def chat(
        self,
        text: str,
        conversation_id: UUID | None = None,
        current_task_id: UUID | None = None,
    ) -> tuple[Conversation, AgentResponse, Message]:
        conversation = None
        if conversation_id:
            conversation = await self.session.scalar(
                select(Conversation).where(
                    Conversation.id == conversation_id, Conversation.user_id == self.user.id
                )
            )
            if conversation is None:
                raise ValueError("Conversation not found")
        if conversation is None:
            conversation = Conversation(user_id=self.user.id, title=text.strip()[:80])
            self.session.add(conversation)
            await self.session.flush()
        history_rows = (
            await self.session.scalars(
                select(Message)
                .where(Message.conversation_id == conversation.id, Message.user_id == self.user.id)
                .order_by(Message.created_at.desc())
                .limit(12)
            )
        ).all()
        history = [
            AgentMessage(role=row.role, content=row.content)
            for row in reversed(history_rows)
            if row.role in {"user", "assistant"}
        ]
        self.session.add(
            Message(
                user_id=self.user.id,
                conversation_id=conversation.id,
                role="user",
                content=text,
                tool_calls=[],
                created_at=datetime.now(UTC),
            )
        )
        agent = ProductivityAgent(
            build_provider(provider_config(self.settings)),
            AgentToolService(self.session, self.user.id).registry(),
        )
        response = await agent.respond(text, await self._context(current_task_id), history)
        now = datetime.now(UTC)
        assistant_message = Message(
            user_id=self.user.id,
            conversation_id=conversation.id,
            role="assistant",
            content=response.content,
            tool_calls=[call.model_dump(mode="json") for call in response.tool_calls],
            created_at=now,
        )
        self.session.add(assistant_message)
        conversation.last_message_at = now
        await self.session.flush()
        await self.session.commit()
        return conversation, response, assistant_message
