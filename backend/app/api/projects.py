from uuid import UUID

from fastapi import APIRouter, Query, Response, status
from sqlalchemy import case, func, select

from app.api.deps import CurrentUser, SessionDep
from app.api.helpers import get_owned_or_404, paginate
from app.models import Project, Task, TaskStatus
from app.schemas.productivity import ProjectCreate, ProjectResponse, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["Projects"])


async def project_response(session: SessionDep, project: Project) -> ProjectResponse:
    total, completed = (await session.execute(select(
        func.count(Task.id),
        func.sum(case((Task.status == TaskStatus.completed, 1), else_=0)),
    ).where(Task.project_id == project.id, Task.user_id == project.user_id))).one()
    return ProjectResponse.model_validate(project).model_copy(update={
        "task_count": total or 0,
        "completed_task_count": completed or 0,
    })


@router.get("")
async def list_projects(user: CurrentUser, session: SessionDep, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)):
    query = select(Project).where(Project.user_id == user.id).order_by(Project.updated_at.desc())
    page = await paginate(session, query, limit, offset)
    page["items"] = [await project_response(session, item) for item in page["items"]]
    return page


@router.post("", response_model=ProjectResponse, status_code=201)
async def create_project(data: ProjectCreate, user: CurrentUser, session: SessionDep):
    project = Project(user_id=user.id, **data.model_dump())
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return await project_response(session, project)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: UUID, user: CurrentUser, session: SessionDep):
    return await project_response(session, await get_owned_or_404(session, Project, project_id, user.id))


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: UUID, data: ProjectUpdate, user: CurrentUser, session: SessionDep):
    project = await get_owned_or_404(session, Project, project_id, user.id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    await session.commit()
    await session.refresh(project)
    return await project_response(session, project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: UUID, user: CurrentUser, session: SessionDep):
    project = await get_owned_or_404(session, Project, project_id, user.id)
    await session.delete(project)
    await session.commit()
    return Response(status_code=204)
