# Home Physical Media Organizer — Action Plan

**Status:** Long-term planning document. v1 is **implemented**; its authoritative scope is [`requirements-v1.md`](requirements-v1.md), and decisions are recorded in [`decisions/`](decisions/). Where this plan and v1 disagree (notably: v1 has no separate notes field — tags hold short comments), v1 wins for the current code.
**Date:** 2026-12-12 (updated 2026-12-13)
**Input analysed:** `first_shelf_20261212.ods`, sheet `Hoja1` (26 items)
**Scope now:** books. Designed from day one to absorb comics, pamphlets, leaflets, maps and videogames.

**Resolved 2026-12-13:** primary job is ownership tracking to avoid duplicate purchases; the solution will be custom-built; scale is hundreds of items, books first; physical location and rearrangement are later goals.

---

## 1. What the draft file tells us

The file is a good capture tool and a poor database. That is normal: it is a notebook, not a schema.

### 1.1 Measured contents

| Dimension | Observed |
|---|---|
| Items | 26 |
| Sheets | 1 (`Hoja1`); the "first page" is the whole file |
| Languages | Spanish 9, English 15, Dutch 1, Japanese 1 |
| Read status | `no` 20, `sí` 2, `un poco` 2, blank 2 |
| Size | `pequeño` 8, `mediano` 15, one `panfleto pequeño`, one `pequeño, casi mediano`, one `mediano, casi grande` |
| Notes | 24 of 26 filled; free text |
| ISBN / barcode | **absent** |
| Publisher / year / pages | absent (one year appears inside a note: `1966`) |
| Physical location | absent |
| Media type | absent (one item is already a museum programme, not a book) |

### 1.2 The most important gap: no ISBN

Everything else is secondary. An ISBN barcode is the key that unlocks automated metadata. Without it, every lookup is a title/author fuzzy match against a global catalogue, and those matches are frequently wrong (wrong edition, wrong translation, wrong author spelling). Adding an `isbn` column and scanning the 26 books is a ~10-minute job that will save hours later.

### 1.3 The sheet mixes several different concerns

The notes column alone contains at least five kinds of information:

| Note fragment | What it really is |
|---|---|
| `regalo de una amiga` | provenance / acquisition source |
| `prestado por un amigo` | custody: borrowed, not owned |
| `escrito por un familiar` | contributor relationship |
| `tengo el audiolibro en algún lugar` | alternate format + unknown location |
| `aprendizaje, socializar` | subject tags |
| `Inspirador, ... hay que leerlo de vez en cuando` | review / reading intention |
| `fotos de viaje y otras imágenes interesantes` | content description |

If these stay in one text field, the catalogue can never answer questions like "who gave me this?", "what have I lent out?", or "show me all unread social-skills books".

### 1.4 Other data-model signals already present

- **`leido? = un poco`**: reading is not a boolean. It needs at least `unread / reading / read / abandoned / reference / unknown`, plus optional progress.
- **`Tamaño relativo`**: useful for shelving, but not measurable. Replace with millimetres (height/width/thickness) and derive a size class. Height is the field that matters most for shelf planning.
- **`Programa de un festival`**: a programme/flyer. Forcing it into a book schema will break. Ephemera needs `media_type`, `event`, `venue`, `date_range`, and probably `ephemera = true`.
- **Un libro de arte japonés**: art book, Japanese, mostly images, possibly no useful online record outside Japan. It needs a national-library lookup (NDL), not Open Library.
- **Author names are inconsistent**: lowercase names, missing accents, inconsistent spacing and missing co-authors. A single `autor` string cannot represent roles, co-authors or authority control.
- **Language names are display strings** (`español`, `ingles`, `dutch`, `japonés`). Store BCP 47 codes (`es`, `en`, `nl`, `ja`) and render labels in the UI. Also distinguish *original language* from *language of this edition*: a Japanese novel read in English is `original_language=ja`, `edition_language=en`.
- **Title casing and accents are inconsistent**. This is not a cosmetic issue: it affects sorting, matching and search.

### 1.5 What is already good

- Titles are recorded in their original language. Keep that. Do not overwrite them with translations.
- The tags are genuinely useful and personal (`aprendizaje`, `vida`, `socializar`, `fe`). They will become the primary browsing axis.
- The size column shows you are already thinking physically, not just bibliographically. That instinct is the core of a home catalogue.

---

## 2. Feasibility verdict

**Technically: high.** A catalogue is a solved class of software: relational data, search, barcode input, labels, exports. Nothing here requires novel technology.

**In practice: medium.** The difficulty is not the app. It is:

1. **Metadata coverage and ambiguity.** In-print books with ISBNs resolve well. Small-press Spanish poetry, family publications, a 1966 collection, a Dutch museum programme and a Japanese art book will need manual work. A realistic expectation for the current 26 is roughly two-thirds clean automatic matches and one-third guided/manual entry. Do not design as if 100% automation is achievable.
2. **A model that survives mixed media.** A book-only schema will need surgery when comics (series/issue/variant), games (platform/region/completeness) and maps (scale/place) arrive. Design the core now; add type-specific details later.
3. **Physical discipline.** A catalogue is only as good as its location data. If labels, shelf codes and audits are not part of the workflow, the catalogue becomes a list of things you own but cannot find.

**For 26 books, building software is overkill. For the stated long-term goal — one documented, mixed-media, location-first catalogue — a thin custom app is justified, provided it is built in small vertical slices and not as a grand platform.**

**Effort estimate (rough, AI-assisted):** a useful MVP in 3–5 focused sessions; a polished personal system over several weeks of sporadic work. The estimate is dominated by metadata enrichment and UI polish, not by the database.

---

## 3. Recommended product shape

### 3.1 Primary job (to confirm)

The hypothesis to validate:

> "Tell me what I own, where it physically is, and what I have read or lent — quickly, from my phone, in front of the shelf."

A home catalogue is **location-first**, unlike a library catalogue which is author/title-first. Most home catalogues fail because they model bibliographic data beautifully and then cannot answer "which shelf?".

### 3.2 MVP (v0.1) — the smallest thing that is genuinely useful

- Import the existing 26 items without retyping.
- Add an item by ISBN scan, barcode scan, or manual entry.
- Hierarchical locations: home → room → bookcase → shelf → position (and boxes/binders/frames for non-shelf storage).
- Printable QR labels for shelves and items.
- Search and filter by title, author, tag, language, reading status and location.
- Item detail and edit; reading status; private notes; provenance.
- Export to CSV/JSON; one-command backup.
- A "shelf walk" mode: scan a shelf label, then scan items in physical order to assign locations.

### 3.3 Explicit non-goals for v0.1

- Loan management UI (model it, do not build the screens yet).
- Ratings, reviews, quotes, reading dates (store them when easy; do not block on them).
- Insurance valuation, market prices, condition grading.
- Cover-art gallery, public sharing, social features.
- Native mobile app.
- Ebook/audiobook file management (link to Calibre/Audiobookshelf later if needed).
- Multi-user accounts and permissions.

### 3.4 Success criteria for v0.1

1. All 26 existing items are in the database, with ISBNs where they exist.
2. Any item can be found by title, author or tag in under 5 seconds.
3. The result tells you the exact shelf/box and position.
4. A new book can be added by scanning its ISBN and confirming the match in under 30 seconds.
5. The full catalogue can be exported and restored from backup.
6. The schema and conventions are documented well enough for a future agent to add a media type without re-reading this conversation.

---

## 4. Domain model

### 4.1 Core principle: FRBR-lite

Separate the **abstract work** from the **physical item**. This one decision prevents most future pain.

- A *work* is "Deep Work" by Cal Newport.
- An *item* is *your* physical copy: condition, location, acquisition, loan status.
- A second copy is a second item under the same work.
- An audiobook or ebook is a separate *holding/asset* linked to the same work — not a note in a text field.
- A comic series is a work with a series and issue number; a game is a work with a platform-specific item; a map is a work with a scale/place and an item that may be rolled or framed.

```mermaid
erDiagram
    MEDIA_TYPE ||--o{ WORK : classifies
    WORK ||--o{ WORK_CONTRIBUTOR : has
    CONTRIBUTOR ||--o{ WORK_CONTRIBUTOR : writes
    WORK ||--o{ ITEM : manifested_as
    LOCATION ||--o{ ITEM : stores
    ITEM ||--o{ ITEM_IDENTIFIER : identified_by
    ITEM ||--o{ ITEM_TAG : tagged
    TAG ||--o{ ITEM_TAG : labels
    ITEM ||--o{ READING : has
    ITEM ||--o{ LOAN : has
    ITEM ||--o{ ASSET : has
    WORK ||--o{ SERIES_ENTRY : part_of
```

### 4.2 Tables (initial)

| Table | Purpose | Key fields |
|---|---|---|
| `media_type` | book, comic, game, map, leaflet, programme, board game… | `code`, `name`, `parent_id` |
| `work` | abstract title | `media_type_id`, `title`, `subtitle`, `sort_title`, `original_language`, `original_year`, `description` |
| `contributor` | people and organisations | `name`, `sort_name`, `authority_id` |
| `work_contributor` | roles | `work_id`, `contributor_id`, `role` (author/translator/illustrator/editor), `position` |
| `series` / `series_entry` | comics, games, maps | `name`, `work_id`, `index` |
| `item` | physical copy | `work_id`, `label_code`, `status`, `condition`, `location_id`, `acquired_on`, `acquired_from`, `price_cents`, `currency`, dimensions, `needs_review` |
| `item_identifier` | ISBN, UPC, internal barcode, provider IDs | `scheme`, `value`, `source`, `confidence` |
| `location` | physical hierarchy | `parent_id`, `code`, `name`, `kind`, `sort_order` |
| `tag` / `item_tag` | controlled-ish labels | `namespace` (genre/topic/mood/audience/place), `name` |
| `reading` | reading state | `status`, `started_on`, `finished_on`, `progress`, `rating`, `review` |
| `loan` | custody | `borrower`, `loaned_on`, `due_on`, `returned_on` |
| `asset` | photos, covers, scans | `kind`, `path`, `sha256`, `source`, `license` |
| `event` | audit log | `entity`, `entity_id`, `action`, `payload_json`, `created_at` |

### 4.3 Media-specific attributes

Do **not** create a giant table with every possible column, and do **not** go full entity-attribute-value either. Use a hybrid:

- Common fields that are always queried (title, language, location, status) live in real columns.
- Media-specific fields live in a validated `attributes_json` column, with a JSON Schema per media type (e.g. `game`: platform, region, completeness; `map`: scale, place, folded/rolled; `comic`: issue, variant, grading).
- Promote a JSON attribute to a real column only when it becomes a frequent filter or index. Document that rule.

### 4.4 Location model

A flat "shelf" string will not survive. Use a hierarchy with a short, human-readable code:

```
Home
├── Living room
│   ├── Bookcase A
│   │   ├── A-1  (top shelf)
│   │   ├── A-2
│   │   └── A-3
│   └── Bookcase B
├── Bedroom
│   └── Shelf C
├── Storage
│   ├── Box 3 (comics)
│   └── Binder 1 (leaflets)
└── On loan → person
```

Kinds: `building`, `room`, `unit`, `shelf`, `box`, `binder`, `frame`, `with_person`, `unknown`, `lost`. A `with_person` location is how loans stay consistent with physical location. A `shelf_order` field (integer or fractional index) records exact position when order matters.

### 4.5 Identifiers and labels

- Internal item ID: immutable, e.g. ULID.
- Human label: short, unique, printable, e.g. `BOOK-0001` or `A7K2`.
- QR payload: a stable local URL or custom URI containing the label code, never a database row ID.
- Shelf labels encode the location code.
- ISBN-10 and ISBN-13 are normalized; both can be stored, with ISBN-13 canonical. Check digits validated.
- Generic `item_identifier` handles ISBN, UPC (games/comics), provider IDs (Open Library, Google Books, IGDB, Metron) and internal barcodes.

### 4.6 Provenance and quality

Every enriched field needs `source` and `fetched_at`. Every imported row gets a `needs_review` flag and a confidence score. A catalogue that silently guesses is worse than one that admits uncertainty. The review queue is a first-class feature, not an afterthought.

### 4.7 Conventions

- UTF-8, Unicode NFC normalization; preserve original scripts.
- BCP 47 language codes; ISO 8601 dates; ISO 4217 currencies; integer cents for money.
- `snake_case` in the database, `kebab-case` for URL slugs.
- UTC timestamps; display in local time.
- Soft delete (`deleted_at`), never hard-delete user data.
- IDs immutable; labels stable; renames allowed on display fields.
- No personal data in QR codes or public URLs.

---

## 5. Technology: buy, build, or hybrid

### 5.1 Off-the-shelf options

| Option | Strong at | Weak at | Fit |
|---|---|---|---|
| **Libib** | fast SaaS catalogue, mobile scanning, tags, mixed media | limited custom schema/export, SaaS lock-in, location depth varies by plan | Best "working this weekend" |
| **CLZ Books / Collectorz** | best-in-class scanning and metadata, locations, loans, values | subscription, closed ecosystem, separate apps per media | Best polish if buying |
| **LibraryThing / TinyCat** | book depth, tags, legacy import, small-library features | home locations and mixed media are secondary | Good for books-only |
| **Calibre / Calibre-Web** | ebook metadata and conversion | physical inventory, mobile capture, mixed media | Companion, not system of record |
| **Data Crow / Tellico** | free, mixed-media modules, custom fields, loans | dated UX, desktop-centric, setup effort | Prior art; power-user option |
| **Homebox** | self-hosted locations, QR labels, photos, custom fields, API | not bibliographic; book UX is manual | Good location/label backbone |
| **Custom app** | exact model, location-first workflows, local-first, exports, agentic extensibility | build and maintenance time; metadata plumbing | Justified by the long-term goal |

### 5.2 Recommendation

**Run a short spike before committing.** For 2–3 hours, put 10 of your books through Libib (or CLZ) and through Open Library/Google Books. Record: match rate, field quality, how locations feel, how fast capture is. This is cheaper than discovering the requirements after building.

Then choose:

- **If the goal is simply "know what I own and where it is, soon"** → buy Libib/CLZ and stop. This is a legitimate outcome.
- **If the goal includes a unified mixed-media model, custom workflows (shelf walk/audit), local-first privacy, full export, and documented schema for future development** → build a thin custom app. The spike still informs the design.

My default recommendation for *this* project is the second path, but only with a deliberately small MVP. The stated requirement to document decisions for future agentic development strongly suggests you want to own the model, not rent it.

### 5.3 Recommended stack (to confirm)

| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.12/3.13 (via `uv`) | best ecosystem for metadata, normalization, ETL; Python 3.14 is installed but some libraries lag |
| Database | SQLite + FTS5 | single-user, portable, backup is a file, FTS5 search, JSON1 for attributes |
| Migrations | numbered SQL files + a tiny runner (or Alembic if preferred) | transparent and agent-friendly |
| Web | FastAPI + Jinja2 + HTMX | mobile-first server-rendered UI, no build step, low maintenance |
| Validation | Pydantic | import contracts and provider payloads |
| HTTP | httpx | provider adapters with timeouts/retries |
| Matching | RapidFuzz | duplicate/author/title matching |
| Labels | `qrcode` + ReportLab (or HTML/CSS print) | shelf and item labels to PDF |
| Images | Pillow | thumbnails, EXIF stripping, content-addressed storage |
| Tests | pytest | golden-file import tests, provider fixtures |
| Barcode | browser `BarcodeDetector` with `zxing-wasm` fallback | phone camera, no native app |
| Hosting | localhost; later LAN with auth | privacy by default |

Alternative: TypeScript/SvelteKit + Drizzle + SQLite, if you prefer JS. The decisive factor should be your comfort, not the framework. The data work is the same.

### 5.4 Search details worth designing now

- Spanish accents: search must match `felicidad` when the user types `felicidad` or `felicidad` with/without accents. Maintain a normalized search column (lowercase, diacritics stripped) and index it with FTS5 `unicode61 remove_diacritics 2`.
- Japanese: FTS5's default tokenizer does not segment CJK. Keep a romanized/transliterated search field and/or use the `trigram` tokenizer for CJK fields. This is a known issue; do not pretend it is solved by default.
- Sort titles: `"The Subtle Art..."` should sort under `S`, not `T`; `"Las gafas..."` under `G` if you follow Spanish conventions, or under `L` if you prefer strict title order. Decide once and store `sort_title`.

### 5.5 Hardware (high ROI, low cost)

- A USB/Bluetooth barcode scanner that acts as a keyboard wedge (~€25) is far faster than a phone for batch entry. It also works with any text field, including a spreadsheet.
- A small label printer (Niimbot/Brother/Dymo) makes shelf and item labels practical. Paper + tape works for a pilot.
- Start with the phone camera; buy hardware only if the workflow sticks.

---

## 6. Metadata sources by media type

| Media | Primary sources | Reality check |
|---|---|---|
| Books with ISBN | Open Library, Google Books, Hardcover, ISBNdb (paid), publisher sites | Good for in-print; patchy for small press, old editions, translations |
| Spanish books | Google Books, Open Library, datos.bne.es (BNE), publisher sites | Better than Open Library alone; still manual for self-published |
| Japanese books | NDL Search API, CiNii, publisher sites | Open Library is weak; NDL is the right first stop |
| Books without ISBN | Manual + OCR + national library catalogues | Expect manual entry; do not block on automation |
| Comics / manga | Metron, Comic Vine, GCD data, publisher sites; MangaUpdates/AniList for manga | Series/issue/variant model needed; cover images often licensed |
| Videogames | IGDB (free via Twitch credentials), MobyGames (paid), PriceCharting (paid), BGG for tabletop | Platform/region/completeness matter more than author |
| Maps | Manual; library catalogues; geocoding (Nominatim) for place; David Rumsey for antiquarian | Little API coverage; scale/place/date are the useful fields |
| Pamphlets / leaflets / programmes | Manual; OCR for text; event/venue/date | Treat as ephemera, not failed books |
| Covers | Open Library Covers, Google Books, provider images | Store locally with source/licence; do not hotlink |

**Rules for the adapter layer:**

- One interface per provider: `lookup_by_isbn`, `search`, returning a canonical `WorkCandidate`.
- Provider precedence and merge rules are explicit (e.g. prefer Open Library for IDs, Google Books for descriptions, publisher for dimensions).
- Cache responses locally; respect rate limits and terms of service; no scraping of sites that forbid it.
- Every candidate carries `source`, `confidence` and `fetched_at`.
- Tests use recorded fixtures, never live network calls.

---

## 7. Phased plan

Estimates are rough and assume focused sessions with agent assistance. Each phase must leave the system usable.

### Phase 0 — Decisions and spike (2–3 h)

- Answer the open questions in §10.
- Preserve the raw file: `git init`, copy the ODS to `data/raw/`, record a SHA-256, commit.
- Run the 10-book spike against Libib/CLZ and Open Library/Google Books.
- Write ADR-001 (scope and primary job) and ADR-002 (build/buy and stack).

**Exit:** a chosen path and two short decision records.

### Phase 1 — Preserve and normalize the existing 26 (2–4 h)

- Add ISBNs by scanning every book that has one.
- Convert the sheet to a canonical import CSV: `media_type`, `title`, `contributors`, `language`, `original_language`, `reading_status`, dimensions/size, `tags`, `provenance`, `notes`, `needs_review`.
- Split free-text notes into structured fields only where the meaning is unambiguous. Keep the raw note as `notes_raw`.
- Do not auto-parse prose into tags; curate the 26 by hand. It is a small set and the exercise will reveal the real vocabulary.
- Freeze the raw ODS. From now on, the database is the source of truth; the spreadsheet becomes an export/import format.

**Exit:** `data/import/books.csv` validated, plus a one-page data dictionary.

### Phase 2 — Core schema, import and search (2–3 sessions)

- Create SQLite schema + migrations.
- Build an idempotent importer: staging → validate → normalize → dedupe → commit, with an audit log.
- Implement FTS5 search with accent folding and sort titles.
- CLI first: `catalog import`, `catalog list`, `catalog search`, `catalog show`, `catalog export`.
- Golden-file tests for import and search.

**Exit:** all 26 items importable from scratch with one command; search works; export works.

### Phase 3 — Locations, labels and shelf audit (1–2 sessions)

- Location hierarchy and codes.
- Shelf-walk mode: scan shelf label, then items in order.
- Printable QR labels (item + shelf), with human-readable codes.
- Shelf audit: scan a shelf, diff against expected, flag missing/misplaced/unknown.

**Exit:** you can label a bookcase, assign items, and recover a misplaced book by scanning.

### Phase 4 — Enrichment and review queue (3–5 sessions)

- Provider adapters for Open Library, Google Books, NDL, BNE; later Hardcover/IGDB/Metron.
- ISBN normalization and lookup.
- Candidate merge/confirm flow; manual override; provenance tracking.
- Cover fetch and local storage; thumbnails.
- Review queue for low-confidence rows.

**Exit:** a new ISBN resolves to a candidate with cover and metadata in under 30 seconds, or lands in the review queue without blocking entry.

### Phase 5 — Mobile-first web UI (3–5 sessions)

- List/filter/search, item detail/edit, location browser.
- Camera ISBN scan and shelf-label scan.
- Import/export, label printing, backup status.
- Responsive layout for phone use in front of the shelf.

**Exit:** the daily workflow no longer needs a desktop or the spreadsheet.

### Phase 6 — Media expansion (ongoing)

- Add comics (series/issue/variant/grading), then games (platform/region/completeness), then maps and ephemera.
- Add type-specific JSON Schemas and, only where needed, promoted columns.
- Add providers per type.
- Keep the core model unchanged; if a media type forces a core change, write an ADR explaining why.

**Exit:** each new media type is an additive change, not a rewrite.

### Phase 7 — Operations and documentation (ongoing)

- Nightly/backup-on-write: SQLite backup + timestamped copy; optional encrypted off-site copy.
- Export catalogue and media inventory on demand.
- Tests for migrations, import contracts and provider fixtures.
- Keep ADRs, data dictionary and AGENTS.md current.
- Tag releases; record schema version in the DB.

---

## 8. Documentation for future agentic development

Because this project is expected to grow and to be continued by agents without this conversation, the repository must be self-describing. Minimum artefacts:

```
/
├── AGENTS.md                  # commands, conventions, invariants, where things live
├── README.md                  # what this is, how to run it
├── docs/
│   ├── action-plan.md         # this document
│   ├── domain-model.md        # ERD + entity definitions + examples
│   ├── data-dictionary.md     # every field, type, allowed values, examples
│   ├── import-contract.md     # exact CSV columns, required/optional, normalization
│   ├── metadata-providers.md  # endpoints, auth, rate limits, precedence, caching
│   └── decisions/
│       ├── 0001-scope-and-primary-job.md
│       ├── 0002-build-vs-buy-and-stack.md
│       └── ...
├── data/
│   ├── raw/                   # immutable source files (ODS, scans, photos)
│   └── import/                # canonical import CSVs
├── src/
├── tests/
└── media/                     # covers/photos, content-addressed
```

### Invariants to encode in `AGENTS.md`

- `data/raw/` is immutable. Never edit or overwrite source files.
- The database is the system of record; spreadsheets are import/export formats.
- Every schema change goes through a migration; no ad-hoc `ALTER TABLE` in application code.
- IDs and label codes are immutable. Display names may change.
- Every enriched field records `source` and `fetched_at`.
- No personal data (locations, borrower names, reading history) in public URLs or QR codes.
- Tests must not call live provider APIs; use recorded fixtures.
- Search must work with and without Spanish accents; Japanese search uses the transliterated field.
- Exports must round-trip: export → import → same catalogue.
- Keep `docs/domain-model.md` and `docs/data-dictionary.md` in sync with migrations.

### ADR template

Status, context, decision, consequences, alternatives considered, date. Short is fine. The point is that the *why* survives, not just the *what*.

---

## 9. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| No ISBNs → unreliable matching | wrong editions, duplicated works | add ISBNs first; fuzzy match only as fallback; review queue |
| Metadata coverage gaps (small press, ephemera, Japanese) | manual effort, frustration | manual entry is a first-class path; national libraries; do not block import |
| Book-only model | painful rewrite when comics/games arrive | work/item split, `media_type`, typed JSON attributes from day one |
| Location drift | catalogue says shelf A, book is on shelf C | labels, shelf-walk workflow, periodic audit |
| Scope creep | nothing ships | MVP criteria and explicit non-goals; each phase useful on its own |
| Data loss | years of cataloguing gone | raw files in git, DB backups, exports, content-addressed media |
| API/ToS/rate limits | enrichment breaks | adapter isolation, caching, fixtures, no scraping |
| Duplicate editions/works | clutter, wrong counts | ISBN canonical, work-level grouping, fuzzy dedupe with review |
| Encoding/CJK | broken search and display | NFC, UTF-8 everywhere, BCP 47, normalized search column, transliteration |
| Privacy | home layout and reading history exposed | local-first, auth on LAN, no public sharing, strip EXIF |
| Solo-project maintenance | abandonment | small stack, no unnecessary services, docs and tests as part of "done" |

---

## 10. Open decisions (recommended defaults in bold)

**D1. What is the primary job?** Rank the top two: (a) find things at home, (b) track reading, (c) insurance/value, (d) decide what to keep/donate, (e) lend/borrow tracking, (f) avoid buying duplicates. *Default assumption: (a) first, (b) second.*

**D2. Build, buy, or hybrid?** *Default: run the spike, then build a thin custom app if the mixed-media/location-first goals survive contact with Libib/CLZ.*

**D3. Scale and locations.** Rough total item count and number of rooms/bookcases/shelves. *Default: model a hierarchy now; measure later.*

**D4. Do you want to rearrange the shelves, or catalogue them as they are?** *Default: catalogue in place first; curation is a separate decision.*

**D5. Hardware appetite.** Phone only, or a ~€25 scanner and a label printer? *Default: phone first; buy a scanner if the catalogue exceeds ~100 items.*

**D6. Access model.** Just you, household, or friends? Localhost, home LAN, or cloud? *Default: single-user localhost; LAN later with auth.*

**D7. Language policy.** Spanish UI, English code/docs, original-language titles preserved, optional Spanish translated title? *Default: yes to all four.*

**D8. Next media type and depth.** Comics next, or games? Do you need series/issue and market value, or just "where is it"? *Default: finish books, then comics at series/volume level; games later.*

**D9. Appetite and timeline.** Weekend MVP vs polished system? *Default: MVP in 3–5 sessions; polish after real use.*

**D10. Data sensitivity.** Are photos of shelves and location names acceptable in a local DB only? *Default: yes, local-only, encrypted backups optional.*

---

## 11. Immediate next steps

1. **Preserve the source.** `git init`; copy the ODS to `data/raw/`; record its SHA-256; commit. The spreadsheet is currently the only copy of this data.
2. **Add ISBNs.** Scan all 26 books and add an `isbn` column. This is the single highest-leverage action in the whole plan.
3. **Answer D1–D4.** They determine the model and the buy/build choice.
4. **Run the 2–3 hour spike.** Ten books through Libib/CLZ and Open Library/Google Books; note hit rate and field quality.
5. **Write ADR-001 and ADR-002.** Lock scope and stack before code.
6. **Normalize the 26 rows** into `data/import/books.csv`; keep `notes_raw`.
7. **Build the vertical slice:** schema → import → locations → labels → search. No enrichment, no web UI until that works end to end.

---

## Appendix A — What a normalized row looks like

Input row (as-is):

| Titulo | autor | idioma | leido? | Tamaño relativo | Datos o categorias |
|---|---|---|---|---|---|
| Un libro de ejemplo | Autora de ejemplo | español | no | mediano | aprendizaje, vida, regalo de una amiga |

Normalized (illustrative):

```json
{
  "media_type": "book",
  "title": "Un libro de ejemplo",
  "contributors": [{"name": "Autora de ejemplo", "role": "author"}],
  "edition_language": "es",
  "original_language": "es",
  "reading_status": "unread",
  "size_class": "M",
  "height_mm": null,
  "tags": ["aprendizaje", "vida"],
  "provenance": {"acquired_from": "una amiga", "acquisition_type": "gift"},
  "notes_raw": "aprendizaje, vida, regalo de una amiga",
  "needs_review": true
}
```

Input row with mixed concerns:

| Titulo | autor | idioma | leido? | Tamaño relativo | Datos o categorias |
|---|---|---|---|---|---|
| Otro libro de ejemplo | Autor de ejemplo | ingles | no | mediano | tengo el audiolibro en algún lugar |

Normalized:

```json
{
  "media_type": "book",
  "title": "Otro libro de ejemplo",
  "contributors": [{"name": "Autor de ejemplo", "role": "author"}],
  "edition_language": "en",
  "reading_status": "unread",
  "tags": [],
  "alternate_formats": [{"format": "audiobook", "location": "unknown"}],
  "notes_raw": "tengo el audiolibro en algún lugar",
  "needs_review": true
}
```

## Appendix B — Current vocabulary mapping

| Source value | Canonical | Note |
|---|---|---|
| `español` | `es` | display label in Spanish UI |
| `ingles` | `en` | fix spelling |
| `dutch` | `nl` | |
| `japonés` | `ja` | |
| `no` | `unread` | |
| `sí` | `read` | |
| `un poco` | `reading` or `partial` | choose one; `partial` is more honest for abandoned/partial reads |
| blank | `unknown` | not "unread" |
| `pequeño` | `S` | keep raw `size_class_raw`; add mm when measured |
| `mediano` | `M` | |
| `mediano, casi grande` | `M/L` | manual; do not invent a category |
| `panfleto pequeño` | `ephemera` + size `S` | media type matters more than size |

---

*End of draft. Discussion should resolve §10 before any code is written.*
