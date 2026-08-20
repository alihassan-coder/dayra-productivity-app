from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Query, Response
from sqlalchemy import select

from app.api.deps import CurrentUser, SessionDep
from app.api.helpers import get_owned_or_404, paginate, validate_owned_reference
from app.models import Commitment, NotificationDevice, Reminder, ReminderStatus, Task
from app.schemas.productivity import (
    NotificationDeviceCreate,
    NotificationDeviceResponse,
    ReminderCreate,
    ReminderResponse,
    ReminderUpdate,
)

router = APIRouter(prefix="/reminders", tags=["Reminders"])

devices_router = APIRouter(prefix="/notifications/devices", tags=["Notifications"])


@devices_router.post("", response_model=NotificationDeviceResponse)
async def register_device(data: NotificationDeviceCreate, user: CurrentUser, session: SessionDep):
    device = await session.scalar(select(NotificationDevice).where(NotificationDevice.push_token == data.push_token))
    if device and device.user_id != user.id:
        device.user_id = user.id
    if device is None:
        device = NotificationDevice(user_id=user.id, **data.model_dump())
        session.add(device)
    else:
        device.platform = data.platform
        device.device_name = data.device_name
        device.active = True
        device.last_seen_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(device)
    return device


@devices_router.delete("/{device_id}", status_code=204)
async def unregister_device(device_id: UUID, user: CurrentUser, session: SessionDep):
    device = await get_owned_or_404(session, NotificationDevice, device_id, user.id)
    device.active = False
    await session.commit()
    return Response(status_code=204)


@router.get("")
async def list_reminders(
    user: CurrentUser,
    session: SessionDep,
    reminder_status: ReminderStatus | None = Query(default=None, alias="status"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    query = select(Reminder).where(Reminder.user_id == user.id)
    if reminder_status:
        query = query.where(Reminder.status == reminder_status)
    return await paginate(session, query.order_by(Reminder.scheduled_at), limit, offset)


@router.post("", response_model=ReminderResponse, status_code=201)
async def create_reminder(data: ReminderCreate, user: CurrentUser, session: SessionDep):
    await validate_owned_reference(session, Task, data.task_id, user.id)
    await validate_owned_reference(session, Commitment, data.commitment_id, user.id)
    reminder = Reminder(user_id=user.id, **data.model_dump())
    session.add(reminder)
    await session.commit()
    await session.refresh(reminder)
    return reminder


@router.patch("/{reminder_id}", response_model=ReminderResponse)
async def update_reminder(reminder_id: UUID, data: ReminderUpdate, user: CurrentUser, session: SessionDep):
    reminder = await get_owned_or_404(session, Reminder, reminder_id, user.id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(reminder, field, value)
    await session.commit()
    await session.refresh(reminder)
    return reminder


@router.delete("/{reminder_id}", status_code=204)
async def delete_reminder(reminder_id: UUID, user: CurrentUser, session: SessionDep):
    await session.delete(await get_owned_or_404(session, Reminder, reminder_id, user.id))
    await session.commit()
    return Response(status_code=204)
