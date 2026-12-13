# Home Physical Media Organizer

A small, local web app that catalogues the physical media you own — starting with
books — so you can check what you already have before buying it again.

- **Registration dialog** for new items (name, author, publisher, year, format,
  completion, worth revisiting, tags, got from, ISBN).
- **Persistent library list** powered by a SQLite file in this project
  (`data/library.db`), not browser storage.
- **Filters** by free text, format, completion and tags.
- **Bilingual UI**: Spanish by default, English with one click.
- **No accounts, no cloud, no build step.** Runs on localhost.

Design documentation lives in [`docs/`](docs/):

- [Action plan](docs/action-plan.md) — long-term strategy and domain model.
- [v1 requirements](docs/requirements-v1.md) — authoritative scope.
- [User manual](docs/user-manual.md) — setup, daily use, backup and restore.
- [Decision records](docs/decisions/) — why things are the way they are.

## Quick start (Windows)

Double-click `run.cmd`, or run it from a terminal:

```bat
run.cmd
```

The launcher creates `.venv` on first run, installs the two runtime dependencies
and serves the app at <http://127.0.0.1:8000>. Press `Ctrl+C` to stop. It works
in Command Prompt and does not depend on the PowerShell execution policy.

If your machine allows PowerShell scripts, `.\run.ps1` is equivalent. If it
refuses with "running scripts is disabled on this system", either use
`run.cmd` or bypass the policy for one process:

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

Manual equivalent, if you prefer no launcher at all:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m backend.app
```

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

Tests use temporary databases; they never touch `data/library.db`.

## Project structure

| Path | Purpose |
|---|---|
| `backend/` | FastAPI app, validation, API and domain logic. See [README](backend/README.md). |
| `frontend/` | Static HTML/CSS/JS UI and locale files. See [README](frontend/README.md). |
| `persistence/` | SQL schema and numbered migrations. See [README](persistence/README.md). |
| `data/` | Local SQLite database (gitignored) and raw source files. |
| `docs/` | Requirements, decisions and the user manual. |
| `first_shelf_20261212.ods` | Original collection export. Read-only source of truth for the first import. |

## Backups

Stop the server and copy `data/library.db`. To restore, replace the file with a
backup. Details in the [user manual](docs/user-manual.md#backup-and-restore).

## Security note

The server binds to `127.0.0.1` only and has no authentication. Do not expose it
to the public internet.
