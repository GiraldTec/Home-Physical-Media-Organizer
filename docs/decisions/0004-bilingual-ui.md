# ADR-0004 — Bilingual UI with JSON Lookup Tables

**Date:** 2026-12-13
**Status:** Accepted

## Context

The owner reads Spanish and English. The data is mostly Spanish, the original columns are Spanish, and the UI must be tinkerable by hand. The API should not embed presentation language.

## Decision

- The UI supports Spanish and English, defaulting to **Spanish**.
- All interface strings live in `frontend/locales/es.json` and `frontend/locales/en.json`.
- Static text uses `data-i18n*` attributes; dynamic text uses a `t(key, params)` helper.
- The chosen locale persists in `localStorage`; the document `lang` attribute updates.
- Stored enum values are language-neutral codes (`yes`, `no`, `started`, `abandoned`; `yes`, `no`, unset) and are translated only at render time.
- User-entered data (titles, authors, publishers, tags, formats, got-from names) is **not** translated.
- Backend errors use stable codes and parameters; the frontend owns the messages.
- A test compares both locale key sets and fails on missing keys.

## Consequences

- Adding a third language is a JSON file plus one UI list entry, not a code rewrite.
- Format seed values are Spanish data, not UI strings; the owner can add English equivalents manually if desired.
- Dynamic strings must be centralized; hard-coded UI text is a defect.
- Locale files can be edited without rebuilding anything.

## Alternatives considered

- Spanish-only: less work, but the owner explicitly wants both.
- Backend-localized messages: couples API responses to presentation and complicates tests.
- A full i18n framework: unnecessary for this size.
