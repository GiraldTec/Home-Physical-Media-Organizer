# v1 Web App — Requirements and Scope

**Status:** Approved for implementation (2026-12-13)
**Related:** [`action-plan.md`](action-plan.md), [`decisions/`](decisions/)

---

## 1. Context and primary job

The immediate job is **ownership tracking**: know what physical media is already at home so you do not buy it again. Reading progress is useful but secondary. Finding exact shelf locations and rearranging the collection are explicit future goals, not v1.

The project is a custom solution, expected to grow to hundreds of items and to other media later. Books are the only populated type for now, but the model must not assume that a "book" is the only kind of thing that exists.

## 2. v1 scope

A local web application with:

1. A registration dialog for a new item.
2. A persistent list of registered items.
3. Filtering on the list.
4. A local SQLite database file inside the project directory (not browser storage).
5. Documentation: module READMEs, design decisions, and a user manual.

Explicit non-goals for v1:

- Physical locations, shelf codes, labels and audits.
- Loans and borrower tracking.
- Barcode scanning hardware.
- Import of the existing ODS (can be added immediately after v1).
- Multi-user accounts, authentication, cloud hosting.
- Reading dates, ratings, reviews, cover images.
- Rearranging the collection.
- Native mobile app.
- A separate free-text notes field. Tags are the only free-form text field (see §3.5).

The schema should leave room for these without implementing them.

## 3. Registration dialog

### 3.1 Fields

| Field | UI control | Required | Notes |
|---|---|---|---|
| Name | text | **yes** | Title of the item. Trim whitespace; max 300 characters. |
| Author | text | no | Single text field for v1; comma-separated is acceptable. Max 200 characters. |
| Editorial | text | no | Publisher / imprint. Max 200 characters. |
| Release year | number | no | Four digits, 1000–2100. Leave empty if unknown. |
| Format | combobox (type + choose existing, or create new) | **yes** | Seed values in Spanish: libro, cómic, libro de arte, revista, manual, folleto, mapa, videojuego. New values persist. Max 50 characters. |
| Have I read it? / completion | dropdown, fixed values | **yes** | `Yes`, `No`, `Started`, `Abandoned halfway`. Stored as `yes`, `no`, `started`, `abandoned`. |
| Worth revisiting | dropdown, optional | no | `Yes`, `No`, or unset. Unset is not "No". |
| Tags | multi-value verbose tag input with autocomplete and `+` | no | Reusable labels, also used for small comments. Max **25 characters per tag**. New tags persist. No duplicate tags on one item. Same column as the old "notes" idea. |
| Got from | text | no | Person who gave it to you. Free text with suggestions from previous values. Max 200 characters. |
| ISBN | text | no | Optional. Accepts ISBN-10 or ISBN-13; normalized to ISBN-13. Validated. Searchable. |
| Date added | automatic | — | Set by the server; shown as an optional column. |

There is deliberately **no separate notes field**. A comment such as "regalo de una amiga" or "releer de vez en cuando" is entered as a verbose tag. This keeps one place for free-form context and makes every comment searchable and reusable.

### 3.2 Format combobox behavior

- Typing filters previously defined formats.
- The user can select an existing format or create a new one inline.
- New formats are stored in their own table and appear in later registrations.
- Comparison is case-insensitive for uniqueness; display casing is preserved.
- The item is saved atomically with its format: if the item fails validation, no orphan format is created.
- Deleting/renaming formats is out of scope for v1 (future management screen).

### 3.3 Tag input behavior

- Displays selected tags as removable chips.
- A `+` control adds the current text as a tag.
- Typing shows matching existing tags, matched by **word**, not only by prefix of the whole tag. For example, typing `amiga` finds `regalo de una amiga`; typing `regalo` also finds it.
- Enter (or the `+` action) accepts the typed value; if it does not exist, it is created on save.
- Duplicate tags on the same item are rejected client-side and deduplicated server-side.
- Tag uniqueness is case-insensitive; display casing is preserved.
- Tags may be multi-word.
- Maximum length is **25 characters**, defined by a single backend constant and exposed to the frontend via `/api/config`. The limit is validated on the server; the frontend shows a counter and prevents over-typing.
- Existing tags longer than a future lowered limit remain valid; the limit applies to creating/editing a tag value.

### 3.4 Validation and feedback

- Name, format and completion are mandatory.
- Completion defaults to `no` for new items to speed entry, but remains an explicit field.
- Inline field errors; no page reload on submit.
- On success: close dialog, clear the form, refresh the list, show a brief confirmation.
- On failure: keep the dialog open and preserve entered values.
- Backend returns stable error codes; the frontend translates them.
- If an item with the same ISBN, or the same normalized name + author, already exists, the API returns a **409 possible duplicate** with the existing candidates. The dialog lists them and offers "Save anyway". The override is explicit.

### 3.5 Tags as verbose labels (resolved decision)

Tags and small comments are the same concept in v1. A tag is a short, reusable phrase of at most 25 characters. Examples:

- `regalo de una amiga`
- `releer de vez en cuando`
- `audiolibro en casa`
- `poesía`
- `aprendizaje`

To keep verbose tags discoverable, the persistence layer maintains a **reverse word index**: every tag is tokenized into normalized words in `tag_words`. Autocomplete and tag filtering can therefore match any word inside a tag, not just its first letters.

Consequences:

- No separate notes column; the list shows tags one after another and wraps.
- Tags are reusable across items; selecting an existing tag is preferred over creating a near-duplicate.
- A 25-character cap keeps tags short enough to remain labels rather than paragraphs. The constant is easy to tune later.
- If longer prose is needed later, a separate notes field can be added without changing the tag model.

## 4. Library list

### 4.1 Table

**Always visible:**
- Name
- Author
- Format
- Completion

**Toggleable (checkboxes):**
- Editorial
- Release year
- Worth revisiting
- Tags
- Got from
- ISBN
- Date added

The table must remain readable without horizontal scrolling. On narrow screens the table becomes a stacked card layout. Tag values are listed one after another and wrap; no horizontal scroll is required to read them.

### 4.2 Filtering

Confirmed v1 filters:

- One text search across name, author, editorial, got-from, ISBN and tag names. Search is accent-insensitive and matches any word inside a tag.
- Format filter (dropdown, including "all").
- Completion filter (all / yes / no / started / abandoned halfway).
- Tag filter (choose one or more tags; match items containing all selected tags).

Filters combine (AND). Clear-all control. Result count visible. A worth-revisiting filter is future work.

### 4.3 Ordering

Default: newest registered first. Column sorting is future work.

### 4.4 Bilingual UI

The interface is bilingual Spanish/English.

- Default language: **Spanish**. A header toggle switches to English; the choice persists.
- All strings live in a lookup table: `frontend/locales/es.json` and `frontend/locales/en.json`. Adding a locale means adding a JSON file and one entry in the locale list.
- Static text uses `data-i18n` attributes; dynamic text uses `t(key, params)`.
- Every static string is translated: labels, buttons, dialog titles, empty states, validation messages, filter options and confirmations.
- Completion and worth-revisiting values are stored as stable codes (`yes`, `no`, `started`, `abandoned`; `yes`, `no`, unset) and translated only for display. Changing language never changes stored data.
- User data is not auto-translated: titles, authors, publishers, tags, formats and "got from" values stay exactly as entered.
- Backend validation returns stable error codes; the frontend maps them to localized messages. The API is language-neutral.
- A test compares the key sets of both locale files and fails on missing keys.

## 5. Persistence

- SQLite database file at `data/library.db`.
- A real file in the project, not cookies/localStorage/IndexedDB.
- Schema changes are migration files; no ad-hoc table creation in application code.
- Tables:
  - `items` — scalar fields, normalized search keys, `format_id`, `completion`, `worth_revisiting`, `isbn`, timestamps.
  - `formats` — unique case-insensitive name.
  - `tags` — unique case-insensitive name.
  - `tag_words` — reverse word index for verbose tags.
  - `item_tags` — many-to-many, unique per item/tag.
  - `schema_migrations` — applied migration versions.
- `items` carry `created_at`, `updated_at` and soft-delete `deleted_at`.
- Deletes are soft deletes; deleted items disappear from lists and duplicate checks.
- The DB file is not committed to git. `data/raw/` (source files) and migrations are.
- Backup: stop the app and copy `data/library.db`; restore by replacing it. The user manual documents this.

## 6. Project structure and documentation

```
/
├── AGENTS.md
├── README.md
├── requirements.txt
├── requirements-dev.txt
├── run.cmd
├── run.ps1
├── .gitignore
├── backend/
│   ├── README.md
│   ├── app/
│   │   ├── __init__.py
│   │   ├── __main__.py
│   │   ├── main.py
│   │   ├── api.py
│   │   ├── config.py
│   │   ├── db.py
│   │   ├── errors.py
│   │   ├── repository.py
│   │   ├── schemas.py
│   │   └── text.py
│   └── tests/
├── frontend/
│   ├── README.md
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   ├── i18n.js
│   └── locales/
│       ├── es.json
│       └── en.json
├── persistence/
│   ├── README.md
│   ├── schema.sql
│   └── migrations/
│       └── 001_initial.sql
├── data/
│   ├── raw/
│   └── library.db          # gitignored
└── docs/
    ├── action-plan.md
    ├── requirements-v1.md  # this file
    ├── user-manual.md
    └── decisions/
        ├── 0001-v1-scope.md
        ├── 0002-stack.md
        ├── 0003-verbose-tags.md
        ├── 0004-bilingual-ui.md
        └── 0005-local-sqlite.md
```

Each module README explains purpose, entry points, how to run it, boundaries and how to extend it. The user manual covers setup, running, daily use, language, backup/restore and troubleshooting.

## 7. Decisions

| # | Decision | Resolution |
|---|---|---|
| Q1 | Stack | Python + FastAPI + SQLite; vanilla JS/HTML/CSS frontend |
| Q2 | UI language | Bilingual Spanish/English; default Spanish; JSON lookup tables |
| Q3 | Notes vs tags | Tags only; tags are verbose (≤25 chars) and may hold small comments; no separate notes field |
| Q4 | ISBN and duplicate warning | Optional ISBN; 409 duplicate warning on ISBN or normalized name+author; explicit save-anyway |
| Q5 | Edit/delete | Both; edit reuses the dialog; delete is a soft delete with confirmation |
| Q6 | Filters | Text search + format + completion + tags |
| Q7 | Seed format language | Spanish |
| Q8 | Tag length | 25 characters, single configurable constant, exposed via API |

## 8. Assumptions

- Single text field for author; multiple authors can be comma-separated.
- Format is mandatory; `libro` is preselected for speed.
- Tags are case-insensitively unique; display casing is preserved.
- A tag can contain spaces and punctuation; the word index splits on non-alphanumeric characters.
- List defaults to newest first.
- Localhost only; no authentication in v1. Do not expose the server to the public internet.
- Starter tags seeded from the sample: aprendizaje, vida, socializar, economía, trabajo, fe, religión, poesía, autoayuda, introspección.
- UI responsive enough for a phone browser, but desktop-first in v1.
- The first real dataset remains the ODS; import is a separate follow-up task.

## 9. Acceptance criteria

1. The app starts locally and shows an empty library.
2. A new item can be registered with only Name, Format and Completion filled.
3. Format and tags can be created inline and appear in later registrations.
4. Duplicate tags cannot be attached to one item.
5. The item appears in the list immediately after saving.
6. The list can be filtered by text, format, completion and tag.
7. Text search matches a word inside a verbose tag (e.g. `amiga` finds `regalo de una amiga`).
8. Tags longer than the configured limit are rejected by the server and prevented by the UI.
9. All data survives an app restart and is stored in the project's SQLite file.
10. The table is readable without horizontal scrolling; tags wrap; narrow screens use cards.
11. Optional columns can be shown/hidden and the choice persists.
12. Backend validates all required fields and uniqueness rules even if the frontend is bypassed.
13. A backup copy of the database file restores the library.
14. The UI switches between Spanish and English without changing stored data.
15. Every static string exists in both locales; a missing key is a test failure.
16. An existing item can be edited and soft-deleted from the UI.
17. Saving a duplicate title+author or ISBN shows a warning; "save anyway" still works.
18. An optional ISBN can be stored, normalized and found via text search.
19. Each module README and the user manual are present and accurate.
