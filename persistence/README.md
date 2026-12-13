# Persistence — SQLite schema and migrations

Purpose: own the storage layer. The database is a single file at
`data/library.db`, opened with Python's standard-library `sqlite3`. There is no
ORM and no runtime schema generation: every table comes from a numbered SQL
migration.

## Layout

```
persistence/
├── README.md
├── schema.sql              # human-readable snapshot of the current schema
└── migrations/
    └── 001_initial.sql     # applied once, recorded in schema_migrations
```

A migration is applied by `backend/app/db.py::init_db`, which runs at app start
and after migrations records the version in `schema_migrations`. Seeding of
formats and starter tags is idempotent and also runs there.

## Tables

| Table | Purpose |
|---|---|
| `items` | One row per owned copy. Scalar fields plus `name_key`, `author_key`, `editorial_key`, `got_from_key` used for accent-insensitive matching. `format_id` references `formats`. `completion` is `yes/no/started/abandoned`; `worth_revisiting` is `NULL/0/1`. `deleted_at` implements soft delete. |
| `formats` | Reusable, case-insensitively unique format names. Display casing is preserved; `name_key` is the unique normalized key. |
| `tags` | Reusable, case-insensitively unique verbose tags (≤ 25 characters enforced by the app). Same display/key split. |
| `tag_words` | Reverse word index: one row per normalized word in a tag. Enables matching `amiga` inside `regalo de una amiga`. |
| `item_tags` | Many-to-many join; primary key `(item_id, tag_id)` prevents duplicates per item. |
| `schema_migrations` | Applied migration versions and timestamps. |

Indexes cover item name/author/format/completion/ISBN/deleted rows, tag words,
and the tag side of `item_tags`.

## Rules

- **Append-only.** Add `002_description.sql`; never change an applied migration.
- **No destructive deletes of items.** Soft delete by setting `deleted_at`.
- **Normalized keys are derived.** Recompute `*_key` columns with
  `backend/app/text.py::normalize_text`; never use them for display.
- **Tag words stay in sync.** Insert them when a tag is created. There is no
  rename path in v1; a future rename must refresh `tag_words`.
- **Foreign keys are on.** The connection sets `PRAGMA foreign_keys = ON`.
- **WAL is off** so the database remains a single file that can be copied while
  the app is stopped.

## Adding a migration

1. Create `migrations/002_your_change.sql` with plain SQL (use
   `IF NOT EXISTS` where sensible).
2. Update `schema.sql` so the snapshot stays truthful.
3. Start the app or run the tests; the migration runner applies it.
4. Note the change in `docs/requirements-v1.md` or a new ADR if it changes
   behavior.

## Backup and restore

Stop the server, then:

```powershell
Copy-Item data\library.db data\library-backup-YYYYMMDD.db
```

Restore by copying a backup back to `data\library.db`. See
[`docs/user-manual.md`](../docs/user-manual.md#backup-and-restore).

`schema.sql` is a reference snapshot. If it ever disagrees with the migration
chain, the migrations are authoritative.
