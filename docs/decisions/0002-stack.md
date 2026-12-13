# ADR-0002 — Stack and Architecture

**Date:** 2026-12-13
**Status:** Accepted

## Context

The environment is Windows with Python 3.14.7 and Node 24 available. The app must be local-first, easy to run, easy for future agents to extend, and split into persistence, backend and frontend modules.

## Decision

- **Backend:** Python 3.14 + FastAPI + Uvicorn.
- **Persistence:** SQLite via the standard-library `sqlite3` module.
- **Frontend:** server-served static HTML/CSS/vanilla JavaScript ES modules. No build step, no framework, no CDN.
- **Communication:** JSON REST API under `/api`.
- **Validation:** Pydantic at the API boundary plus explicit domain checks in the repository.
- **Tests:** pytest with FastAPI's TestClient and temporary SQLite files.

## Why

- Python has the strongest ecosystem for later metadata/enrichment work (Open Library, Google Books, national libraries, normalization, fuzzy matching).
- SQLite is a single portable file, has no server to administer, and is more than adequate for hundreds or low thousands of items.
- Vanilla JS avoids a toolchain that future agents must understand and maintain. The UI is a single page; a framework would add cost without benefit at this size.
- The module split keeps the database schema, HTTP API and presentation independently replaceable.

## Consequences

- The frontend is intentionally not componentized. If it grows, migrate to a framework behind the same API.
- Raw SQL is used rather than an ORM. Queries are explicit and easy to audit; migrations are plain SQL.
- Python 3.14 is new; if a dependency lacks wheels, pin a compatible version or use 3.13. The app itself uses only the standard library for persistence.
- No authentication is built. The server binds to localhost and must not be exposed publicly.

## Alternatives considered

- Node + Express: viable, but weaker for the future metadata pipeline and would split language ecosystems.
- Standard-library-only HTTP: fewer dependencies, but hand-rolled routing and validation would slow future development.
- React/Svelte + build tooling: unnecessary for one page and adds maintenance.
