import socket
from collections.abc import AsyncIterator

import asyncpg
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

engine_options: dict[str, object] = {"pool_pre_ping": True}


def _resolve_ipv4_hosts(hostname: str, port: int) -> list[str]:
    """Return fresh, de-duplicated IPv4 addresses for a PostgreSQL hostname."""
    addresses = socket.getaddrinfo(hostname, port, socket.AF_INET, socket.SOCK_STREAM)
    return list(dict.fromkeys(item[4][0] for item in addresses))


def _neon_endpoint_id(hostname: str) -> str:
    """Neon accepts its endpoint id as a startup option when SNI is unavailable."""
    return hostname.split(".", 1)[0]


database_url = make_url(settings.database_url)
is_neon_pooled_postgres = bool(
    database_url.drivername == "postgresql+asyncpg"
    and database_url.host
    and database_url.host.endswith(".neon.tech")
)


async def _connect_neon_over_ipv4() -> asyncpg.Connection:
    """Avoid an unreachable IPv6 route while retaining Neon endpoint routing."""
    assert database_url.host is not None
    port = database_url.port or 5432
    ipv4_hosts = _resolve_ipv4_hosts(database_url.host, port)
    if not ipv4_hosts:
        raise OSError(f"No IPv4 addresses available for {database_url.host}")

    return await asyncpg.connect(
        host=ipv4_hosts,
        port=port,
        user=database_url.username,
        password=database_url.password,
        database=database_url.database,
        ssl=database_url.query.get("ssl", "require"),
        server_settings={"options": f"endpoint={_neon_endpoint_id(database_url.host)}"},
        timeout=settings.database_connect_timeout_seconds,
    )

# Neon uses a pooled PostgreSQL endpoint. Keeping a small, bounded application
# pool avoids opening a burst of TLS connections when Uvicorn reloads or a phone
# retries a request on an unreliable network. SQLite is used only by tests and
# does not accept QueuePool options.
if not settings.database_url.startswith("sqlite"):
    engine_options.update(
        pool_size=5,
        max_overflow=0,
        pool_timeout=15,
        pool_recycle=1_800,
        connect_args={"timeout": settings.database_connect_timeout_seconds},
    )
    if is_neon_pooled_postgres:
        # asyncpg otherwise tries this host's unreachable IPv6 addresses before
        # its working IPv4 records. `async_creator` owns only connection setup;
        # SQLAlchemy continues to manage the regular bounded session pool.
        engine_options["async_creator"] = _connect_neon_over_ipv4

engine = create_async_engine(settings.database_url, **engine_options)
SessionFactory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as session:
        yield session
