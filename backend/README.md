# Backend — FastAPI application

Purpose: validate input, enforce domain rules, and expose the library as a
language-neutral JSON API. It also serves the static frontend so the whole app is
one process on `127.0.0.1:8000`.

## Run

From the project root:

```powershell
.\.venv\Scripts\python.exe -m backend.app
# options
.\.venv\Scripts\python.exe -m backend.app --port 8010 --reload
```

Or use `run.cmd` (also works in Command Prompt) or `.\run.ps1` in PowerShell.

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

The suite builds temporary databases via `create_app(tmp_path / "test-library.db")`.

## Layout

| File | Responsibility |
|---|---|
| `app/main.py` | App factory, static mount, error handlers. `create_app(db_path)` is the test hook. |
| `app/api.py` | Routes under `/api`; opens one SQLite connection per request. |
| `app/schemas.py` | Pydantic request/response models. |
| `app/repository.py` | SQL, normalization, duplicate detection, soft delete, tag/format get-or-create. |
| `app/db.py` | Connection factory, migration runner, idempotent seed data. |
| `app/text.py` | Accent-insensitive keys, tag tokenization, ISBN-10 → ISBN-13. |
| `app/config.py` | Paths, tunable constants, seed vocabulary. |
| `app/errors.py` | `AppError` codes and the 409 duplicate payload. |

## API

All responses are JSON. Errors use `{"error": {"code": "...", "params": {...},
"fields": {...}, "candidates": [...]}}`; the frontend translates codes.

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/health` | Liveness check. |
| `GET` | `/api/config` | `tag_max_length`, `format_max_length`, year range, locales. |
| `GET` | `/api/items` | Filters: `q`, `format_id`, `completion`, repeated `tag_id`, `limit`, `offset`. |
| `POST` | `/api/items` | `201`; `409 possible_duplicate` unless `force: true`. |
| `GET` | `/api/items/{id}` | `404` when missing or soft-deleted. |
| `PUT` | `/api/items/{id}` | Full replacement of editable fields and tags. |
| `DELETE` | `/api/items/{id}` | Soft delete, `204`. |
| `GET` | `/api/formats` | `q` filters by name; returns seeded and user formats. |
| `GET` | `/api/tags` | `q` matches any word inside a tag via `tag_words`. |
| `GET` | `/api/got-from` | Distinct previous values for suggestions. |

`q` on `/api/items` matches any word across name, author, publisher, got-from,
ISBN and tag names (accent- and case-insensitive). Multiple words must all match,
possibly in different fields.

## Domain rules enforced here

- Name, format and completion are mandatory; completion is one of
  `yes | no | started | abandoned`.
- Release year, when present, is 1000–2100.
- ISBN is optional; ISBN-10 is converted to ISBN-13; checksum is verified.
- A tag is at most `config.TAG_MAX_LENGTH` characters, deduplicated
  case-insensitively per item, and persisted for reuse.
- A format is created inline if it does not exist; uniqueness is
  case-insensitive and display casing is preserved.
- Duplicate warning triggers on the same ISBN or the same normalized
  name+author among non-deleted items. The client may resend with `force: true`.

## Boundaries

- No HTML strings, no translated messages: localization belongs to `frontend/`.
- No runtime schema creation beyond migrations and seeds in `db.py`.
- No authentication: bind to localhost only.

## Extending

- **New field:** add the column in a new migration, add it to `schemas.ItemIn` /
  `ItemOut`, map it in `repository._clean_fields`, `create_item`,
  `update_item` and `_row_to_item`, then surface it in the frontend.
- **New enum value:** extend the `Completion` literal, the SQL `CHECK`, and both
  locale files under `completion.*`.
- **New filter:** add a parameter to `repository.list_items` and the route, then a
  control in `frontend/index.html` + `app.js`.
- **Changing the tag cap:** edit `TAG_MAX_LENGTH` only. Existing longer tags stay
  valid; new writes are rejected.
