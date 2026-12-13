# ADR-0003 — Verbose Tags as the Only Free-Form Field

**Date:** 2026-12-13
**Status:** Accepted

## Context

The original spreadsheet mixed reusable categories (`aprendizaje`, `poesía`) with one-off comments (`regalo de una amiga`, `tengo el audiolibro en algún lugar`) in one free-text column. The first draft proposed separating tags from notes. The owner instead wants tags to be verbose enough to serve both purposes: "make tags and small comments the same thing", while still being reusable.

## Decision

- There is **no separate notes field** in v1.
- A tag is a reusable phrase of up to **25 characters** (configurable constant, exposed to the frontend).
- Tags are case-insensitively unique and shared across items.
- The persistence layer stores a **reverse word index** (`tag_words`) built by normalizing and tokenizing each tag. Autocomplete and search match any word inside a tag, so `amiga`, `regalo` and `de` can all find `regalo de una amiga`.
- The list displays tags as wrapping chips in one column.

## Consequences

- The tag vocabulary can hold short comments, but long prose does not fit. If that becomes necessary, add a separate notes field later; the tag model does not block it.
- Tag creation must be cheap and well-autocompleted, or near-duplicates will proliferate.
- The 25-character cap is a product decision, not a database constraint. The server validates new values; lowering the cap later does not invalidate existing tags.
- Search must consult the word index in addition to item columns.

## Alternatives considered

- Separate tags and notes: cleaner controlled vocabulary, but rejected because the owner wants one place for free-form context.
- Tags with no length limit: risks paragraph-sized tags and unusable autocomplete.
- Full-text search over a notes blob: does not provide reusable labels or the same filtering behavior.
