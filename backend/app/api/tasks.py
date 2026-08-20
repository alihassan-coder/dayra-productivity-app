from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Query, Response
from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, SessionDep
from app.api.helpers import get_owned_or_404, paginate, validate_owned_reference
from app.models import Goal, Priority, Project, Task, TaskEvent, TaskStatus
from app.schemas.productivity import TaskBlock, TaskCreate, TaskPostpone, TaskResponse, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["Tasks"])


def add_event(session: SessionDep, task: Task, event_type: str, note: str | None = None, metadata: dict | None = None):
    session.add(TaskEvent(task_id=task.id, user_id=task.user_id, event_type=event_type, note=note, metadata_=metadata or {}))


async def owned_task(session: SessionDep, task_id: UUID, user_id: UUID) -> Task:
    task = await session.scalar(
        select(Task)
        .options(selectinload(Task.events))
        .execution_options(populate_existing=True)
        .where(Task.id == task_id, Task.user_id == user_id)
    )
    if task is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("")
async def list_tasks(
    user: CurrentUser,
    session: SessionDep,
    status: TaskStatus | None = None,
    priority: Priority | None = None,
    project_id: UUID | None = None,
    goal_id: UUID | None = None,
    search: str | None = Query(default=None, max_length=100),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    query = select(Task).where(Task.user_id == user.id)
    if status:
        query = query.where(Task.status == status)
    if priority:
        query = query.where(Task.priority == priority)
    if project_id:
        query = query.where(Task.project_id == project_id)
    if goal_id:
        query = query.where(Task.goal_id == goal_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))
    return await paginate(session, query.order_by(Task.due_at.asc().nullslast(), Task.created_at.desc()), limit, offset)


@router.post("", response_model=TaskResponse, status_code=201)
async def create_task(data: TaskCreate, user: CurrentUser, session: SessionDep):
    await validate_owned_reference(session, Project, data.project_id, user.id)
    await validate_owned_reference(session, Goal, data.goal_id, user.id)
    task = Task(user_id=user.id, **data.model_dump())
    session.add(task)
    await session.flush()
    add_event(session, task, "created")
    await session.commit()
    return await owned_task(session, task.id, user.id)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: UUID, user: CurrentUser, session: SessionDep):
    return await owned_task(session, task_id, user.id)


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: UUID, data: TaskUpdate, user: CurrentUser, session: SessionDep):
    task = await owned_task(session, task_id, user.id)
    changes = data.model_dump(exclude_unset=True)
    await validate_owned_reference(session, Project, changes.get("project_id"), user.id)
    await validate_owned_reference(session, Goal, changes.get("goal_id"), user.id)
    old_status = task.status
    for field, value in changes.items():
        setattr(task, field, value)
    if task.status != old_status:
        task.completed_at = datetime.now(UTC) if task.status == TaskStatus.completed else None
        add_event(session, task, task.status.value, task.blocker_note if task.status == TaskStatus.blocked else None)
    else:
        add_event(session, task, "updated", metadata={"fields": list(changes)})
    await session.commit()
    return await owned_task(session, task.id, user.id)


@router.post("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: UUID, user: CurrentUser, session: SessionDep):
    task = await owned_task(session, task_id, user.id)
    if task.status != TaskStatus.completed:
        task.status = TaskStatus.completed
        task.completed_at = datetime.now(UTC)
        add_event(session, task, "completed")
        await session.commit()
    return await owned_task(session, task.id, user.id)


@router.post("/{task_id}/postpone", response_model=TaskResponse)
async def postpone_task(task_id: UUID, data: TaskPostpone, user: CurrentUser, session: SessionDep):
    task = await owned_task(session, task_id, user.id)
    previous = task.due_at.isoformat() if task.due_at else None
    task.due_at = data.due_at
    task.postponement_count += 1
    add_event(session, task, "rescheduled", data.reason, {"previous_due_at": previous, "postponement_count": task.postponement_count})
    await session.commit()
    return await owned_task(session, task.id, user.id)


@router.post("/{task_id}/block", response_model=TaskResponse)
async def block_task(task_id: UUID, data: TaskBlock, user: CurrentUser, session: SessionDep):
    task = await owned_task(session, task_id, user.id)
    task.status = TaskStatus.blocked
    task.blocker_category = data.category
    task.blocker_note = data.note
    add_event(session, task, "blocked", data.note, {"category": data.category})
    await session.commit()
    return await owned_task(session, task.id, user.id)


@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: UUID, user: CurrentUser, session: SessionDep):
    task = await get_owned_or_404(session, Task, task_id, user.id)
    await session.delete(task)
    await session.commit()
    return Response(status_code=204)
