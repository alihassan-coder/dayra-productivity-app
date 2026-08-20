from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import CurrentUser, SessionDep
from app.models import NotificationPreference, UserPreference
from app.schemas.productivity import (
    NotificationPreferenceResponse,
    NotificationPreferenceUpdate,
    UserPreferenceResponse,
    UserPreferenceUpdate,
)

router = APIRouter(prefix="/preferences", tags=["Preferences"])


@router.get("", response_model=UserPreferenceResponse)
async def get_preferences(user: CurrentUser, session: SessionDep):
    return await session.scalar(select(UserPreference).where(UserPreference.user_id == user.id))


@router.patch("", response_model=UserPreferenceResponse)
async def update_preferences(data: UserPreferenceUpdate, user: CurrentUser, session: SessionDep):
    item = await session.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    await session.commit()
    await session.refresh(item)
    return item


@router.get("/notifications", response_model=NotificationPreferenceResponse)
async def get_notification_preferences(user: CurrentUser, session: SessionDep):
    return await session.scalar(select(NotificationPreference).where(NotificationPreference.user_id == user.id))


@router.patch("/notifications", response_model=NotificationPreferenceResponse)
async def update_notification_preferences(data: NotificationPreferenceUpdate, user: CurrentUser, session: SessionDep):
    item = await session.scalar(select(NotificationPreference).where(NotificationPreference.user_id == user.id))
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    await session.commit()
    await session.refresh(item)
    return item
