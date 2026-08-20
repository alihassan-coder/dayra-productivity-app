from datetime import UTC, datetime

import httpx
import pytest

from app.agents.contracts import AgentMessage
from app.agents.provider import AIProviderError, ProviderConfig, build_provider
from app.agents.tools import ToolValidationError, validate_tool_call
from app.services.notification_intelligence import (
    NotificationIntelligence,
    NotificationKind,
    NotificationPolicy,
    NotificationTask,
)


def test_tool_validation_rejects_unknown_and_extra_fields() -> None:
    with pytest.raises(ToolValidationError, match="Unknown tool"):
        validate_tool_call("drop_database", {})
    with pytest.raises(ToolValidationError, match="Invalid arguments"):
        validate_tool_call("create_task", {"title": "Ship", "user_id": "someone-else"})


def test_tool_validation_splits_into_explicit_calls_and_normalizes_title() -> None:
    task = validate_tool_call("create_task", {"title": "  Finish authentication  "})
    assert task.title == "Finish authentication"
    assert task.priority.value == "medium"


@pytest.mark.asyncio
async def test_provider_failure_is_safe_and_does_not_leak_provider_body() -> None:
    transport = httpx.MockTransport(
        lambda _: httpx.Response(429, json={"error": {"message": "secret vendor diagnostic"}})
    )
    client = httpx.AsyncClient(transport=transport)
    provider = build_provider(
        ProviderConfig(provider="groq", api_key="test-key", model="test-model"), client
    )
    with pytest.raises(AIProviderError) as raised:
        await provider.complete([AgentMessage(role="user", content="hello")], [])
    assert "temporarily unavailable" in str(raised.value)
    assert "secret vendor diagnostic" not in str(raised.value)
    await client.aclose()


def test_notification_policy_honors_deduplication_and_completed_tasks() -> None:
    engine = NotificationIntelligence()
    now = datetime(2026, 8, 15, 9, tzinfo=UTC)
    task = NotificationTask(
        id="task-1", title="Authentication", due_at=datetime(2026, 8, 15, 12, tzinfo=UTC)
    )
    candidates = engine.for_task(task, NotificationPolicy(), now)
    assert [item.kind for item in candidates] == [NotificationKind.task_session]
    assert engine.for_task(task, NotificationPolicy(), now, {candidates[0].dedupe_key}) == []
    task.status = "completed"
    assert engine.for_task(task, NotificationPolicy(), now) == []


def test_repeated_postponement_generates_accountability_action() -> None:
    now = datetime(2026, 8, 15, 9, tzinfo=UTC)
    task = NotificationTask(
        id="task-1",
        title="Authentication",
        due_at=datetime(2026, 8, 15, 12, tzinfo=UTC),
        postponement_count=3,
    )
    candidates = NotificationIntelligence().for_task(task, NotificationPolicy(), now)
    assert NotificationKind.repeated_postponement in {item.kind for item in candidates}
    assert any(item.deep_link.endswith("?stuck=1") for item in candidates)


@pytest.mark.asyncio
async def test_stuck_mode_rejects_another_users_task(client, auth) -> None:
    owner_headers, _ = auth
    second = await client.post(
        "/api/auth/register",
        json={"name": "Second User", "username": "second", "password": "strong-password"},
    )
    second_headers = {"Authorization": f"Bearer {second.json()['access_token']}"}
    created = await client.post(
        "/api/tasks", json={"title": "Private task"}, headers=second_headers
    )
    response = await client.post(
        "/api/ai/chat",
        json={
            "message": "I do not know what to do next",
            "mode": "stuck",
            "current_task_id": created.json()["id"],
        },
        headers=owner_headers,
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "Current task not found"
