# AGENTS.md — working notes for future contributors

This file is for humans and coding agents who pick the project up next. It
describes the invariants and the cheap verification loop.

## Read first

1. [`docs/requirements-v1.md`](docs/requirements-v1.md) — what v1 must do.
2. [`docs/decisions/`](docs/decisions/) — why the stack, schema and UX look the way
   they do.
3. The module README of whatever you are about to change.

## Ground rules

- **The database is data, not code.** Never edit `data/library.db` by hand during
  development, and never commit it. Schema changes go through
  `persistence/migrations/NNN_name.sql`.
- **One constant for the tag limit.** `backend/app/config.py::TAG_MAX_LENGTH` is
  the single source of truth. It is exposed via `GET /api/config`; the frontend
  reads it instead of hard-coding 25. Do not introduce a second limit.
- **Tags are the only free-form text field.** Do not add a notes column without a
  new ADR; tags are intentionally verbose (≤ limit) and shared across items.
- **The API is language-neutral.** Return stable error codes (`tag_too_long`,
  `possible_duplicate`, …); put all human text in `frontend/locales/*.json`.
- **Every UI string lives in a locale file.** Both `es.json` and `en.json` must
  have the same keys; `backend/tests/test_locales.py` enforces this.
- **Normalization is display-preserving.** Use `backend/app/text.py` for search
  keys and word tokens. Never rewrite the stored display text (accent removal is
  key-only).
- **Soft deletes only.** `deleted_at` hides rows from lists and duplicate checks.
  Do not add hard `DELETE FROM items` paths.
- **Keep the frontend framework-free.** Plain ES modules, no bundler, no CDN.
  If that becomes untenable, that is a new ADR.
- **Migrations are append-only.** Edit an old migration only before it has ever
  been applied to a real database; otherwise add a new one.

## Verification loop

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

Smoke-test the UI manually for changes touching `frontend/`:

```bat
run.cmd
```

Then open <http://127.0.0.1:8000>, register an item, toggle language, edit and
delete it.

## Where things live

| Concern | File |
|---|---|
| Tunable limits, seeds, paths | `backend/app/config.py` |
| Accent folding, tokenizing, ISBN checksum | `backend/app/text.py` |
| SQL, duplicate detection, tag get-or-create | `backend/app/repository.py` |
| HTTP routes and dependency wiring | `backend/app/api.py` |
| Pydantic shapes | `backend/app/schemas.py` |
| Error codes and 409 duplicate payload | `backend/app/errors.py` |
| Schema | `persistence/migrations/` |
| UI state and rendering | `frontend/app.js` |
| Locale lookup and persistence | `frontend/i18n.js` |

## Known deliberate limitations

- Single author text field (comma-separated is fine); no author table yet.
- No ODS import yet; the spreadsheet is the seed dataset for a follow-up task.
- No login, no multi-user, no public hosting.
- Formats and tags cannot be renamed or merged in the UI yet.
- List sorting is newest-first only.
