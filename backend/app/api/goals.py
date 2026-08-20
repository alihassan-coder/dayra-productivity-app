from uuid import UUID

from fastapi import APIRouter, Query, Response
from sqlalchemy import case, func, select

from app.api.deps import CurrentUser, SessionDep
from app.api.helpers import get_owned_or_404, paginate, validate_owned_reference
from app.models import Goal, Project, Task, TaskStatus
from app.schemas.productivity import GoalCreate, GoalResponse, GoalUpdate

router = APIRouter(prefix="/goals", tags=["Goals"])


async def with_progress(session: SessionDep, goal: Goal) -> GoalResponse:
    total, complete = (
        await session.execute(
            select(func.count(Task.id), func.sum(case((Task.status == TaskStatus.completed, 1), else_=0))).where(
                Task.goal_id == goal.id, Task.user_id == goal.user_id
            )
        )
    ).one()
    progress = round((complete or 0) * 100 / total) if total else 0
    return GoalResponse.model_validate(goal).model_copy(update={"progress": progress})


@router.get("")
async def list_goals(user: CurrentUser, session: SessionDep, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)):
    return await paginate(session, select(Goal).where(Goal.user_id == user.id).order_by(Goal.updated_at.desc()), limit, offset)


@router.post("", response_model=GoalResponse, status_code=201)
async def create_goal(data: GoalCreate, user: CurrentUser, session: SessionDep):
    await validate_owned_reference(session, Project, data.project_id, user.id)
    goal = Goal(user_id=user.id, **data.model_dump())
    session.add(goal)
    await session.commit()
    await session.refresh(goal)
    return await with_progress(session, goal)


@router.get("/{goal_id}", response_model=GoalResponse)
async def get_goal(goal_id: UUID, user: CurrentUser, session: SessionDep):
    return await with_progress(session, await get_owned_or_404(session, Goal, goal_id, user.id))


@router.patch("/{goal_id}", response_model=GoalResponse)
async def update_goal(goal_id: UUID, data: GoalUpdate, user: CurrentUser, session: SessionDep):
    goal = await get_owned_or_404(session, Goal, goal_id, user.id)
    changes = data.model_dump(exclude_unset=True)
    await validate_owned_reference(session, Project, changes.get("project_id"), user.id)
    for field, value in changes.items():
        setattr(goal, field, value)
    await session.commit()
    await session.refresh(goal)
    return await with_progress(session, goal)


@router.delete("/{goal_id}", status_code=204)
async def delete_goal(goal_id: UUID, user: CurrentUser, session: SessionDep):
    await session.delete(await get_owned_or_404(session, Goal, goal_id, user.id))
    await session.commit()
    return Response(status_code=204)
