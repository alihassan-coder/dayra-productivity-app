from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, Field


class ProductivityContext(BaseModel):
    user_name: str
    timezone: str = "UTC"
    now: datetime
    today_tasks: list[dict[str, Any]] = Field(default_factory=list)
    overdue_tasks: list[dict[str, Any]] = Field(default_factory=list)
    active_goals: list[dict[str, Any]] = Field(default_factory=list)
    recent_commitments: list[dict[str, Any]] = Field(default_factory=list)
    relevant_memories: list[dict[str, Any]] = Field(default_factory=list)
    recent_events: list[dict[str, Any]] = Field(default_factory=list)
    current_task: dict[str, Any] | None = None

    @classmethod
    def at_now(cls, user_name: str, timezone: str = "UTC", **context: Any) -> ProductivityContext:
        try:
            zone = ZoneInfo(timezone)
        except ZoneInfoNotFoundError:
            timezone, zone = "UTC", ZoneInfo("UTC")
        return cls(user_name=user_name, timezone=timezone, now=datetime.now(zone), **context)

    def prompt_fragment(self) -> str:
        # Bounded context is assembled by the service; never dump full tables here.
        return self.model_dump_json(exclude_none=True)
