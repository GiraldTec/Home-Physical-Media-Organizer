# ADR-0001 — v1 Scope and Primary Job

**Date:** 2026-12-13
**Status:** Accepted

## Context

The collection is currently captured in `first_shelf_20261212.ods` (26 items, one sheet). The long-term project covers books, comics, pamphlets, leaflets, maps and videogames. Physical location and rearrangement are desired eventually.

## Decision

v1 is an **ownership catalogue** whose primary job is to prevent duplicate purchases. It registers items and lets the owner search/filter them. It does **not** implement shelf locations, loans, barcode hardware, ODS import, authentication, covers or reading analytics.

## Consequences

- The first schema is deliberately simpler than the long-term plan in `docs/action-plan.md`.
- The work/item split is deferred, but the item table leaves room for it.
- A follow-up phase can add locations, import and media-specific fields without rewriting v1.
- Success is measured by fast registration and reliable duplicate avoidance, not by cataloguing depth.

## Alternatives considered

- Build the full long-term model first: rejected as scope creep for 26 items.
- Buy an off-the-shelf catalogue: rejected because the project explicitly aims at a documented custom solution that can grow.
