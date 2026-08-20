# Dayra

A voice-first personal productivity companion. Talk to it the way you would talk
to a person — "I need to finish the retry logic before Friday, and remind me to
call the dentist" — and it turns that into tasks, goals, commitments, and
reminders that stay linked to the context you gave it.

Dayra is an [Expo](https://expo.dev) React Native app backed by a
[FastAPI](https://fastapi.tiangolo.com) server and PostgreSQL. It works with
Groq, OpenAI, Anthropic, or Google Gemini — you pick the provider with one
environment variable.

**License:** MIT · **Status:** working prototype, actively developed

---

## What it does

- **Speak instead of typing.** Recordings are transcribed server-side, then
  interpreted by a model that can call typed productivity tools.
- **Keeps the distinctions that matter.** Goals are outcomes, projects group
  related work, tasks are concrete actions, commitments are things you said you
  would do, and reminders are scheduled nudges.
- **Remembers context selectively.** Durable facts are saved to a memory store
  and fed back into later conversations — not everything you ever said.
- **Notices when work stalls.** Postponements, blockers, and overdue items are
  recorded as task events, which drive daily and weekly reviews and a
  notification policy that respects quiet hours.
- **Never lets the model touch the database.** Every tool call is validated
  against a strict schema and executed through a user-scoped service layer.

## Architecture

```
dayra-mobile-application/
├── backend/          FastAPI + SQLAlchemy (async) + Alembic + PostgreSQL
│   ├── app/
│   │   ├── agents/     Provider-agnostic AI layer: contracts, tools, tool loop
│   │   ├── api/        HTTP routes (13 routers, all mounted under /api)
│   │   ├── core/       Config, database engine, password hashing and JWTs
│   │   ├── models/     SQLAlchemy models — 16 tables, all user-scoped
│   │   ├── schemas/    Pydantic request and response models
│   │   └── services/   Business logic, agent tool implementations, voice, auth
│   ├── migrations/   Alembic revisions
│   └── tests/        pytest
└── frontend/         Expo Router app (React Native)
    ├── app/            Screens, file-system routed
    ├── components/     UI primitives and feature components
    ├── constants/      The design system — colors, type, spacing, radius
    ├── hooks/          Data fetching and screen-level logic
    ├── providers/      Auth and theme context
    └── services/       API client and notification registration
```

The model never writes to the database directly. It requests a tool; the tool's
arguments are validated by a Pydantic schema; the handler then runs a query
scoped to the authenticated user. Ownership always comes from the access token,
never from a client-supplied ID.

---

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.12+ | |
| [uv](https://docs.astral.sh/uv/) | latest | Manages the Python environment |
| Node.js | 20+ | |
| PostgreSQL | any | [Neon](https://neon.tech) works out of the box |
| AI provider key | one of | Groq, OpenAI, Anthropic, or Gemini |

Groq is the default and covers both chat and voice transcription, so a single
`GROQ_API_KEY` is enough to run everything.

---

## Quick start

### 1. Backend

```bash
cd backend
cp .env.example .env
```

Edit `.env` and set at minimum:

- `DATABASE_URL` — your PostgreSQL connection string
- `SECRET_KEY` — at least 32 random characters (`openssl rand -base64 32`)
- `GROQ_API_KEY` — or the key matching whichever `AI_PROVIDER` you choose

Then install, migrate, and run:

```bash
uv sync --all-groups
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

> **Run this from inside `backend/`.** Settings load `.env` relative to the
> current working directory. Starting the server from the repository root
> appears to work — it prints "Application startup complete" — but silently
> falls back to defaults: no database, no API key, and a placeholder signing
> key. The failure only surfaces on the first real request.

> **`--host 0.0.0.0` is required to test on a phone.** The default binds to
> `127.0.0.1`, which only your development machine can reach.

Verify it:

```bash
curl http://localhost:8000/health   # {"status":"ok"}    — server is up
curl http://localhost:8000/ready    # {"status":"ready"} — database reachable
```

API documentation is at <http://localhost:8000/docs> (disabled when
`ENVIRONMENT=production`).

### 2. Mobile app

```bash
cd frontend
cp .env.example .env
npm install --legacy-peer-deps
npx expo start
```

Set `EXPO_PUBLIC_API_URL` in `frontend/.env` to an address the device can reach.
On a simulator `http://localhost:8000` is fine. On a physical phone it is not —
`localhost` there means the phone itself. Use your computer's LAN address:

```bash
ip -4 addr show scope global | grep inet    # Linux
ipconfig getifaddr en0                      # macOS
```

```env
EXPO_PUBLIC_API_URL=http://192.168.1.42:8000
```

`EXPO_PUBLIC_*` variables are inlined at bundle time, so restart Expo after
changing them.

> `--legacy-peer-deps` is currently required: `expo-router` pulls in web
> dependencies that expect `react-dom`, which this native-only app does not
> install.

---

## Configuration

All backend settings live in `backend/.env`. Secrets belong there and nowhere
else — never in the frontend, which ships to user devices.

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | — | PostgreSQL connection string. `postgres://` and `postgresql://` are rewritten to the async driver automatically. |
| `SECRET_KEY` | — | Signs JWTs. Minimum 32 characters. |
| `ENVIRONMENT` | `development` | `production` disables the `/docs` endpoint. |
| `ALLOWED_ORIGINS` | `*` | Comma-separated CORS origins. Set explicitly in production. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Access token lifetime. |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `30` | Refresh token lifetime. |
| `AI_PROVIDER` | `groq` | One of `groq`, `openai`, `anthropic`, `gemini`. |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Model for the selected provider. |
| `VOICE_TRANSCRIPTION_PROVIDER` | `groq` | `groq` or `openai`. |
| `VOICE_TRANSCRIPTION_MODEL` | `whisper-large-v3-turbo` | Speech-to-text model. |
| `DATABASE_CONNECT_TIMEOUT_SECONDS` | `20` | Connection timeout. |

Neon users: the pooled connection string is handled automatically, including
rewriting libpq's `sslmode` to asyncpg's `ssl` and forcing IPv4 where an
unreachable IPv6 route would otherwise be tried first.

---

## Tests

```bash
cd backend
uv run pytest
uv run ruff check .

cd ../frontend
npm run typecheck
npm test
```

The frontend suite includes design-token tests that assert every text and
surface pair in all five themes meets WCAG AA contrast, so a palette change
cannot silently regress accessibility.

---

## Database migrations

Schema changes go through Alembic. The application deliberately does not call
`Base.metadata.create_all()` at startup.

```bash
cd backend
uv run alembic revision --autogenerate -m "describe the change"
uv run alembic upgrade head
```

---

## Security

- Passwords are hashed with Argon2 and never returned by the API.
- Usernames are normalised and unique. No email address is required.
- Short-lived access tokens pair with rotating refresh sessions. Reusing a
  revoked refresh token revokes the entire session family — a stolen token
  cannot be replayed silently.
- Every protected query derives ownership from the authenticated user.
- AI keys, database credentials, and signing secrets stay on the server. Voice
  is transcribed server-side; speech synthesis runs on-device, so no speech key
  ships with the app.

Found a security issue? Please open a private report rather than a public issue.

---

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for setup,
conventions, and what to run before opening a pull request.

## License

MIT — see [LICENSE](LICENSE).
