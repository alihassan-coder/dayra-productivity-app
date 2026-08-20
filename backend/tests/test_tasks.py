from datetime import UTC, datetime, timedelta


async def test_task_lifecycle_records_history(client, auth):
    headers, _ = auth
    created = await client.post(
        "/api/tasks", headers=headers, json={"title": "Build authentication", "priority": "high"}
    )
    assert created.status_code == 201, created.text
    task = created.json()
    assert [event["event_type"] for event in task["events"]] == ["created"]

    blocked = await client.post(
        f"/api/tasks/{task['id']}/block",
        headers=headers,
        json={"category": "technical_blocker", "note": "Refresh rotation is unclear"},
    )
    assert blocked.status_code == 200
    assert blocked.json()["status"] == "blocked"

    postponed = await client.post(
        f"/api/tasks/{task['id']}/postpone",
        headers=headers,
        json={"due_at": (datetime.now(UTC) + timedelta(days=1)).isoformat(), "reason": "Need docs"},
    )
    assert postponed.json()["postponement_count"] == 1

    complete = await client.post(f"/api/tasks/{task['id']}/complete", headers=headers)
    assert complete.status_code == 200
    assert complete.json()["status"] == "completed"
    assert [e["event_type"] for e in complete.json()["events"]] == [
        "created", "blocked", "rescheduled", "completed"
    ]


async def test_task_and_project_ownership(client, auth):
    first_headers, _ = auth
    project = (await client.post("/api/projects", headers=first_headers, json={"title": "Private"})).json()
    second = (
        await client.post(
            "/api/auth/register",
            json={"name": "Sam", "username": "sam", "password": "another-password"},
        )
    ).json()
    second_headers = {"Authorization": f"Bearer {second['access_token']}"}
    assert (await client.get(f"/api/projects/{project['id']}", headers=second_headers)).status_code == 404
    invalid_task = await client.post(
        "/api/tasks", headers=second_headers, json={"title": "Steal project", "project_id": project["id"]}
    )
    assert invalid_task.status_code == 404


async def test_reminder_must_reference_users_own_task(client, auth):
    headers, _ = auth
    task = (await client.post("/api/tasks", headers=headers, json={"title": "Call Michael"})).json()
    reminder = await client.post(
        "/api/reminders",
        headers=headers,
        json={
            "title": "Call Michael",
            "task_id": task["id"],
            "scheduled_at": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
        },
    )
    assert reminder.status_code == 201, reminder.text
    assert reminder.json()["task_id"] == task["id"]
