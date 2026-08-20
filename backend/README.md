# Dayra API

The FastAPI server behind Dayra. It owns the database, the authentication flow,
and every call to an AI provider. The mobile app holds no credentials.

For the project overview and the mobile client, see the
[root README](../README.md).

## Stack

- **FastAPI** with async **SQLAlchemy 2** over **asyncpg**
- **Alembic** for migrations
- **Pydantic** settings and schemas
- **Argon2** password hashing (via `pwdlib`) and **PyJWT** tokens
- **httpx** for provider calls — no vendor SDKs, so adding a provider is one class

## Running it

```bash
cp .env.example .env          # then fill in DATABASE_URL, SECRET_KEY, and a provider key
uv sync --all-groups
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Run these **from this directory**. Settings resolve `.env` relative to the
current working directory, so launching from the repository root starts a server
with no database, no API key, and a placeholder signing key — and it will still
report a successful startup, because nothing touches the database until the
first request arrives.

Use `--host 0.0.0.0` when testing from a phone; the default `127.0.0.1` binding
is unreachable from other devices.

| Endpoint | Purpose |
|---|---|
| `/health` | Liveness. Does not touch the database. |
| `/ready` | Readiness. Returns 503 if the database is unreachable. |
| `/docs` | Interactive API docs. Disabled when `ENVIRONMENT=production`. |

## Layout

```
app/
├── agents/       The AI layer, independent of any single vendor
│   ├── contracts.py   Pydantic models for every tool input (extra="forbid")
│   ├── provider.py    Groq/OpenAI, Anthropic, and Gemini behind one interface
│   ├── tools.py       Tool registry, schema generation, and validation
│   ├── context.py     The bounded snapshot of the user's world
│   └── service.py     The tool-calling loop, capped at 6 rounds
├── api/          Route handlers, one module per resource
├── core/         Settings, database engine, security primitives
├── models/       SQLAlchemy models — 16 tables, every row user-scoped
├── schemas/      Request and response models
└── services/     Business logic, including the agent's tool implementations
```

### How the agent is kept safe

The model can request 22 typed tools, but it never reaches the database:

1. It emits a tool call with JSON arguments.
2. `agents/tools.py` validates those arguments against a strict Pydantic model.
   Unknown fields are rejected outright.
3. `services/agent_tools.py` executes the request through queries filtered by
   the authenticated user's ID.

A malformed call becomes an error message the model can recover from, not a
failed request. The loop is bounded, so a model that keeps calling tools without
answering is cut off rather than looping indefinitely.

Provider errors are normalised to `AIProviderError` and surface as HTTP 503 with
a message safe to show a user — provider names, keys, and payloads never leak.

## Adding an AI provider

Subclass `AIProvider` in `app/agents/provider.py`, implement
`complete(messages, tools)`, and register it in `build_provider`. Providers that
speak the OpenAI chat-completions dialect can reuse `OpenAICompatibleProvider`
by passing a base URL. Then add the key and model fields to `core/config.py`.

## Tests

```bash
uv run pytest
uv run ruff check .
```

Tests run against SQLite via `aiosqlite`, so no PostgreSQL instance is needed.
Coverage includes authentication and refresh-token rotation, task endpoints,
the AI foundation, database connectivity, and resilience behaviour.

## Migrations

```bash
uv run alembic revision --autogenerate -m "describe the change"
uv run alembic upgrade head
```

The app never calls `Base.metadata.create_all()`. Schema changes are always
explicit revisions, so production and development cannot drift apart.
