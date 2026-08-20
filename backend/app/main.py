import asyncio
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api import (
    ai,
    auth,
    commitments,
    conversations,
    goals,
    insights,
    memories,
    preferences,
    productivity,
    projects,
    reminders,
    reviews,
    tasks,
)
from app.core.config import settings
from app.core.database import SessionFactory

logger = logging.getLogger("dayra")

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url="/docs" if settings.environment != "production" else None,
    redoc_url=None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

for api_router in (
    auth.router,
    projects.router,
    goals.router,
    tasks.router,
    commitments.router,
    reminders.router,
    preferences.router,
    productivity.router,
    reminders.devices_router,
):
    app.include_router(api_router, prefix="/api")

for api_router in (ai.router, conversations.router, memories.router, reviews.router, insights.router):
    app.include_router(api_router, prefix="/api")


@app.get("/health", tags=["System"])
async def health():
    return {"status": "ok"}


@app.get("/ready", tags=["System"])
async def readiness():
    try:
        async with SessionFactory() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(status_code=503, content={"status": "unavailable"})
    return {"status": "ready"}


async def database_unavailable_response(request: Request, exc: Exception) -> JSONResponse:
    logger.warning("Database unavailable on %s: %s", request.url.path, type(exc).__name__)
    return JSONResponse(
        status_code=503,
        content={"detail": "Dayra's database is temporarily unavailable. Please try again shortly."},
    )


app.add_exception_handler(SQLAlchemyError, database_unavailable_response)
app.add_exception_handler(asyncio.TimeoutError, database_unavailable_response)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    logger.exception("Unhandled API error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Something went wrong. Please try again."},
    )
