from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.deps import CurrentUser, SessionDep
from app.models import User
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    ProfileUpdate,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.schemas.common import MessageResponse
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(data: RegisterRequest, session: SessionDep):
    return await auth_service.register(session, data)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, session: SessionDep):
    return await auth_service.login(session, data)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest, session: SessionDep):
    return await auth_service.rotate(session, data.refresh_token)


@router.post("/logout", response_model=MessageResponse)
async def logout(data: LogoutRequest, session: SessionDep):
    await auth_service.logout(session, data.refresh_token)
    return MessageResponse(message="Logged out")


@router.get("/me", response_model=UserResponse)
async def me(user: CurrentUser):
    return user


@router.patch("/me", response_model=UserResponse)
async def update_profile(data: ProfileUpdate, user: CurrentUser, session: SessionDep):
    changes = data.model_dump(exclude_unset=True)
    if username := changes.get("username"):
        existing = await session.scalar(
            select(User.id).where(User.username == username, User.id != user.id)
        )
        if existing:
            raise HTTPException(status_code=409, detail="That username is already taken.")
    for field, value in changes.items():
        setattr(user, field, value)
    await session.commit()
    await session.refresh(user)
    return user
