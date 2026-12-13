# data — local state

This directory holds the library itself and raw source material. It is not code.

| Path | Committed? | Notes |
|---|---|---|
| `library.db` | **No** (gitignored) | Live SQLite database, created on first run. |
| `raw/` | Yes | Place for future imports or exports. |

The original spreadsheet `first_shelf_20261212.ods` is kept at the repository
root, untouched, as the reference dataset. Because there is no git repository
yet, treat that file as the only copy: copy it before any processing.

## Inspecting the database

Any SQLite client works. With only Python installed:

```powershell
.\.venv\Scripts\python.exe -c "import sqlite3; c=sqlite3.connect('data/library.db'); print(c.execute('select count(*) from items where deleted_at is null').fetchone())"
```

Do not edit the database by hand while the app is running. For schema changes,
write a migration in `persistence/migrations/`.

## Backups

Stop the server, copy `data/library.db` somewhere safe, restart. Restore by
replacing the file. WAL is disabled so a single copied file is complete.
