import uuid
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models import NotificationPreference, RefreshSession, User, UserPreference
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse

INVALID_CREDENTIALS = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Username or password is incorrect.",
)


async def issue_session(
    db: AsyncSession, user: User, device_name: str | None, family_id: uuid.UUID | None = None
) -> TokenResponse:
    session_id = uuid.uuid4()
    family_id = family_id or uuid.uuid4()
    refresh_token, token_digest = create_refresh_token(
        str(user.id), str(session_id), str(family_id)
    )
    db.add(
        RefreshSession(
            id=session_id,
            user_id=user.id,
            family_id=family_id,
            token_hash=token_digest,
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
            device_name=device_name,
        )
    )
    await db.commit()
    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=user,
    )


async def register(db: AsyncSession, data: RegisterRequest) -> TokenResponse:
    existing = await db.scalar(select(User.id).where(User.username == data.username))
    if existing:
        raise HTTPException(status_code=409, detail="That username is already taken.")
    user = User(username=data.username, name=data.name, password_hash=hash_password(data.password))
    db.add(user)
    await db.flush()
    db.add_all([UserPreference(user_id=user.id), NotificationPreference(user_id=user.id)])
    return await issue_session(db, user, data.device_name)


async def login(db: AsyncSession, data: LoginRequest) -> TokenResponse:
    user = await db.scalar(select(User).where(User.username == data.username))
    if not user or not verify_password(data.password, user.password_hash) or not user.is_active:
        raise INVALID_CREDENTIALS
    return await issue_session(db, user, data.device_name)


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


async def rotate(db: AsyncSession, token: str) -> TokenResponse:
    try:
        payload = decode_token(token, "refresh")
        session_id = uuid.UUID(payload["sid"])
        user_id = uuid.UUID(payload["sub"])
        family_id = uuid.UUID(payload["family"])
        token_digest = hash_token(payload["jti"])
    except (ValueError, KeyError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token") from None

    refresh_session = await db.get(RefreshSession, session_id)
    if (
        not refresh_session
        or refresh_session.user_id != user_id
        or refresh_session.token_hash != token_digest
    ):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    if refresh_session.revoked_at is not None:
        await db.execute(
            update(RefreshSession)
            .where(RefreshSession.family_id == family_id, RefreshSession.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )
        await db.commit()
        raise HTTPException(status_code=401, detail="Refresh token reuse detected; session revoked")
    if _as_utc(refresh_session.expires_at) <= datetime.now(UTC):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    user = await db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    new_session_id = uuid.uuid4()
    new_token, new_digest = create_refresh_token(str(user.id), str(new_session_id), str(family_id))
    refresh_session.revoked_at = datetime.now(UTC)
    refresh_session.replaced_by_id = new_session_id
    db.add(
        RefreshSession(
            id=new_session_id,
            user_id=user.id,
            family_id=family_id,
            token_hash=new_digest,
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
            device_name=refresh_session.device_name,
        )
    )
    await db.commit()
    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=new_token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=user,
    )


async def logout(db: AsyncSession, token: str) -> None:
    try:
        payload = decode_token(token, "refresh")
        session_id = uuid.UUID(payload["sid"])
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, KeyError, TypeError):
        return
    refresh_session = await db.get(RefreshSession, session_id)
    if (
        refresh_session
        and refresh_session.user_id == user_id
        and refresh_session.revoked_at is None
    ):
        refresh_session.revoked_at = datetime.now(UTC)
        await db.commit()
