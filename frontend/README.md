# Frontend — static bilingual UI

Purpose: one page that registers items and shows the library. Plain HTML, CSS and
ES modules — no framework, no bundler, no CDN. FastAPI serves this directory at
`/static` and `index.html` at `/`.

## Files

| File | Responsibility |
|---|---|
| `index.html` | Markup, `data-i18n*` hooks, dialogs, table/card containers. |
| `styles.css` | Desktop table, mobile cards, dialogs, tags, filters. |
| `app.js` | State, API calls, rendering, dialog logic, tag autocomplete. |
| `i18n.js` | Locale loading, `t(key, params)`, `data-i18n` application, persistence. |
| `locales/es.json` | Spanish strings (default). Source of truth for key names. |
| `locales/en.json` | English strings. Must have the same keys. |
| `favicon.svg` | Icon. |

## Adding or changing a string

1. Add the key to `locales/es.json` and `locales/en.json`.
2. In static markup use `data-i18n="key"`, `data-i18n-placeholder="key"`,
   `data-i18n-title="key"` or `data-i18n-aria-label="key"`.
3. In JavaScript use `t("key", { name: value })` for interpolated strings.
4. Run the backend tests — key parity is enforced.

Never hard-code user-visible text in `app.js` or `index.html`; the Spanish text in
the HTML is only a no-JavaScript/no-locale fallback.

Stored values (`yes`, `no`, `started`, `abandoned`) are codes; only the display is
translated. Titles, authors, publishers, formats, tags and "got from" values are
user data and are never translated.

## UI behavior

- **Header:** language toggle (ES/EN, persisted in `localStorage`) and "Add".
- **Filters:** debounced text search, format, completion, multi-select tag filter,
  clear-all. Tag filter options are searchable.
- **Columns:** Name, Author, Format and Completion are always visible. Publisher,
  year, worth revisiting, tags, got from, ISBN and date added are toggleable; the
  choice persists in `localStorage`.
- **List:** a table on desktop, stacked cards under 860px. Tag chips wrap; no
  horizontal scrolling.
- **Registration dialog:** mandatory name/format/completion; inline errors; format
  and tag typeaheads; tag chips with a counter for the server-provided limit.
- **Duplicate dialog:** shows candidates from a `409` and offers "Save anyway".
- **Delete dialog:** confirmation before the soft delete.

The tag limit and other limits come from `GET /api/config`, so the client never
hard-codes them.

## Run and test

The frontend is served by the backend; see the [project README](../README.md).
There is no separate dev server. For manual checks:

```bat
run.cmd
# http://127.0.0.1:8000
```

## Extending

- New locale: add `locales/xx.json` with the same keys and add `xx` to
  `SUPPORTED` in `i18n.js`.
- New column: add to `COLUMN_DEFS` in `app.js`, add `columns.*` strings, handle
  the value in `cellValue` and the card renderer.
- New field: add the control with an `id`/`data-i18n` key, include it in
  `collectForm`, `openCreateDialog`, `openEditDialog` and the server payload.
- New error code: add `errors.<code>` to both locales; the form maps fields from
  `error.fields`.
