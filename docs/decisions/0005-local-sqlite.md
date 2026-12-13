# ADR-0005 — Local SQLite File and Migration Policy

**Date:** 2026-12-13
**Status:** Accepted

## Context

The data must live in a file inside the project directory, not in browser storage. The owner needs a simple backup story and future agents need a predictable schema lifecycle.

## Decision

- The database is `data/library.db`, opened through the standard-library `sqlite3` module.
- Schema changes are numbered SQL files in `persistence/migrations/`, applied once and recorded in `schema_migrations`.
- No application code creates or alters tables at runtime.
- The database connection is opened per request, with `PRAGMA foreign_keys = ON`.
- Deletes are soft deletes (`deleted_at`); lists and duplicate checks ignore deleted rows.
- The database file is gitignored. Source files and migrations are committed.
- Backup: stop the app and copy `data/library.db`; restore by replacing it. The user manual documents this.

## Consequences

- Migrations are explicit and reviewable, which matters for agentic development.
- SQLite's single-writer model is acceptable for a single-user localhost app.
- WAL mode is not used, keeping the database a single file for simple copying. If concurrency grows, revisit this and update the backup instructions.
- The database can later be moved or exported without changing the application model.

## Alternatives considered

- Browser localStorage/IndexedDB: rejected; not a project file, harder to back up, not queryable with SQL.
- PostgreSQL/MySQL: unnecessary operational burden for a local single-user app.
- ORM + auto-migrations: more magic and less transparency than numbered SQL for a small schema.
