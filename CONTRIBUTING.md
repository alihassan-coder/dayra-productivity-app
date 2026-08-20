# Contributing to Dayra

Thanks for taking an interest. Bug reports, fixes, and focused features are all
welcome.

## Getting set up

Follow the [Quick start](README.md#quick-start) in the root README. Two things
trip people up more than anything else:

- Run backend commands **from `backend/`**. Settings load `.env` relative to the
  working directory, and starting from the repository root gives you a server
  with no database and no API key that still reports a successful startup.
- Start uvicorn with `--host 0.0.0.0` if you are testing on a phone.

You do not need PostgreSQL to run the backend tests — they use SQLite.

## Before opening a pull request

```bash
cd backend
uv run pytest
uv run ruff check .

cd ../frontend
npm run typecheck
npm test
```

All of these should pass. If a change makes a test fail, fix the change or
update the test deliberately — please don't delete a failing assertion.

## Conventions

**Never commit secrets.** `.env` is ignored; `.env.example` is the file that
belongs in the repository. If you add a setting, add it to `.env.example` and to
the configuration table in the root README.

**Python.** Ruff enforces style (line length 100, target 3.12). Type hints on
anything public. Business logic belongs in `app/services/`, not in route
handlers — routes should validate, delegate, and return.

**Database access is always user-scoped.** Every query filters on the
authenticated user's ID. Ownership comes from the access token, never from a
client-supplied value. Schema changes go through an Alembic revision.

**Agent tools.** A new tool needs a strict input model in
`app/agents/contracts.py` (inherit `StrictToolInput`), an entry in `TOOL_MODELS`
and `TOOL_DESCRIPTIONS`, and a handler in `app/services/agent_tools.py`. The
model must never reach the database except through that validated path.

**TypeScript.** No `any`. Every colour, spacing value, radius, and font size
comes from `constants/theme.ts` — if you find yourself typing a hex code or a
raw pixel number in a component, add a token instead.

**Design changes.** If you touch a palette, run `npm test`. The contrast suite
will tell you if a value drops below WCAG AA or if a surface ladder stops being
monotonic.

**Commits.** Present tense, explaining why rather than what: "reject refresh
tokens after family revocation" rather than "update auth.py".

## Reporting bugs

Include what you expected, what happened, and enough detail to reproduce it —
platform, whether you used Expo Go or a development build, and the relevant part
of the server log. Please redact keys and connection strings.

## Security issues

Please report privately rather than in a public issue, and allow time for a fix
before disclosing.
