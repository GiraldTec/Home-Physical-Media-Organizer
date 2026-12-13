# User Manual — Home Physical Media Organizer

A local web app for the physical media you own. Its main job is to stop you from
buying the same book twice. Nothing leaves your computer: the library is a
SQLite file inside the project.

---

## 1. Setup (once)

Requirements: Windows with Python 3.11 or newer. The project was developed with
Python 3.14.

Open a terminal in the project folder and run:

```bat
run.cmd
```

or double-click `run.cmd` in File Explorer.

On first run this creates `.venv`, installs FastAPI and Uvicorn, creates
`data\library.db` and seeds the Spanish formats and starter tags. Later runs skip
straight to starting the server.

`run.cmd` works in Command Prompt and is not affected by the PowerShell
execution policy. If you prefer PowerShell, `.\run.ps1` is equivalent when
scripts are allowed. Windows blocks `.ps1` files by default; that is a policy
setting, not an administrator-permission problem. Either use `run.cmd`, or allow
the script for one process only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\run.ps1
```

Or invoke it directly without changing any setting:

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

Manual setup instead:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m backend.app
```

## 2. Running and stopping

- Start: `run.cmd` (or double-click it)
- Open: <http://127.0.0.1:8000>
- Stop: `Ctrl+C` in the console window, or close the window.

The app binds to `127.0.0.1` only, so other machines on your network cannot reach
it. Do not expose it to the internet: there is no login.

Use a different port if 8000 is busy:

```bat
run.cmd --port 8010
```

Use a different database (for experiments) with an environment variable:

```bat
set MEDIA_DB_PATH=data\scratch.db
run.cmd
```

In PowerShell the same is `$env:MEDIA_DB_PATH = "data\scratch.db"` followed by
`.\run.ps1` (if script execution is allowed).

## 3. Registering an item

Click **Añadir / Add** (or the **+** button).

| Field | Required | What to know |
|---|---|---|
| Nombre / Name | Yes | Title. The only field you cannot skip. |
| Autor / Author | No | One text field; separate multiple authors with commas. |
| Editorial / Publisher | No | Publisher or imprint. |
| Año de publicación / Release year | No | Four digits, 1000–2100. Leave empty if unknown. |
| Formato / Format | Yes | Type to filter existing values, or type a new one; it is created when you save. Defaults to the last format you used, or `libro`. |
| ¿Leído? / Read / completion | Yes | `Sí`, `No`, `Empezado`, `Abandonado a medias`. Defaults to `No`. |
| ¿Volver a leer? / Worth revisiting | No | `Sí`, `No` or unset. Unset is not the same as `No`. |
| Etiquetas / Tags | No | Reusable short phrases; see §4. |
| Obtenido de / Got from | No | Person or place. Previous values are suggested. |
| ISBN | No | ISBN-10 or ISBN-13. Hyphens are fine; it is normalized to ISBN-13 and checked. |

Press **Guardar / Save**. The dialog closes, the list refreshes and a short
confirmation appears. If something is wrong, the dialog stays open and the
offending fields are marked.

### Possible duplicates

Before saving, the server compares the ISBN and the normalized name+author
against existing items. On a match it shows **Posible duplicado / Possible
duplicate** with the candidates.

- **Seguir editando / Keep editing** returns to the form.
- **Guardar de todas formas / Save anyway** creates the item regardless.

The warning is deliberately generous: identical names with different authors do
not trigger it, but the same name and author do even if accents or capitals
differ.

## 4. Tags: verbose labels and small comments

There is no separate notes field. A tag is the place for any short free-form
context, for example:

- `regalo de una amiga`
- `releer de vez en cuando`
- `audiolibro en casa`
- `poesía`
- `aprendizaje`

Rules:

- Maximum **25 characters per tag** by default. The limit is one constant in
  `backend/app/config.py` and is shown live under the input.
- Tags can contain spaces and punctuation and are shared across items.
- Typing suggests existing tags that contain the typed **word** anywhere, so
  `amiga`, `regalo` and `de` all find `regalo de una amiga`.
- Press **Enter** or **+** to add the typed text as a chip. If it matches an
  existing tag case-insensitively, the existing one is reused.
- Click **×** on a chip to remove it.
- The same tag cannot appear twice on one item.

Prefer selecting an existing suggestion over creating a near-duplicate; a tidy
tag vocabulary makes filtering and autocomplete much better. To change the
25-character limit, edit `TAG_MAX_LENGTH` in `backend/app/config.py`, restart the
server, and reload the page. Existing longer tags remain valid; the limit applies
to new writes.

## 5. The library list

Always visible: **Name**, **Author**, **Format**, **Completion**.

Optional, via **Columnas / Columns**:

- Publisher
- Release year
- Worth revisiting
- Tags
- Got from
- ISBN
- Date added

Your column choice is remembered in the browser. The list is newest first.

On a phone-width screen the table becomes stacked cards. Tags are listed one
after another and wrap; nothing requires horizontal scrolling.

## 6. Filtering

| Control | Behavior |
|---|---|
| Search | One box across title, author, publisher, got-from, ISBN and tags. Accent- and case-insensitive; every typed word must match somewhere, possibly in different fields. |
| Format | One format. |
| Completion | All / yes / no / started / abandoned halfway. |
| Tags | Select one or more; an item must contain **all** selected tags. The tag list has its own search box. |
| Limpiar / Clear | Resets all filters. |

Filters combine. The current result count is shown next to the column picker.

Examples:

- Find a gift: search `amiga` → matches the tag `regalo de una amiga`.
- Find unread poetry: completion `No` + tag `poesía`.
- Check a specific edition: type its ISBN digits.

## 7. Editing and deleting

- **Pencil icon** opens the same dialog with the item's values. Save replaces the
  fields and the tag set.
- **Trash icon** asks for confirmation, then removes the item from the library.
  This is a soft delete: the row stays in the database with a deletion timestamp,
  so it is hidden from lists and duplicate checks but not destroyed. Keep a backup
  if you might want it back.

## 8. Language

The interface starts in **Spanish**. The **EN / ES** button in the header switches
to English and the choice is remembered. Only interface labels change: your
titles, authors, publishers, tags, formats and "got from" values are never
translated.

All interface strings live in `frontend/locales/es.json` and
`frontend/locales/en.json`. You can edit them by hand and reload the page. If you
add a key to one file, add it to the other too; the test suite checks parity.

## 9. Where the data lives

```
data\library.db
```

It is a real SQLite file in the project, not browser storage. The database is
gitignored. Formats and starter tags are seeded on first start; items are not.

The original spreadsheet `first_shelf_20261212.ods` is untouched at the project
root. Importing it is a planned follow-up, not a v1 feature.

## 10. Backup and restore

Backup (recommended after a big registration session):

1. Stop the server (`Ctrl+C`).
2. Copy `data\library.db` somewhere safe, for example
   `data\library-backup-20261213.db`.

Restore:

1. Stop the server.
2. Replace `data\library.db` with the backup file.
3. Start the server.

WAL mode is disabled, so one copied file is a complete snapshot. Do not copy the
file while the server is writing if you can avoid it; stopping first is simplest.

## 11. Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `python` not found | Install Python and enable "Add python.exe to PATH", then reopen PowerShell. |
| `run.ps1 cannot be loaded` / "running scripts is disabled on this system" | PowerShell policy, not a missing permission. Use `run.cmd`, or run `powershell -ExecutionPolicy Bypass -File .\run.ps1`. |
| Page says the server cannot be reached | The server stopped or is on another port. Restart `run.cmd` and check the console URL. |
| Port 8000 already in use | `run.cmd --port 8010` and open that port. |
| Changes to `styles.css`/`app.js` do not show | Hard-refresh the browser (`Ctrl+F5`). Locale files are fetched with `no-cache`. |
| "The ISBN is not valid" | Check the check digit; ISBN-10 ending in `X` is accepted. Leave the field empty if unknown. |
| A tag is rejected | It exceeds the current limit (25 by default). Shorten it or raise `TAG_MAX_LENGTH` and restart. |
| The library looks empty | Filters may hide everything; press **Limpiar / Clear**. Confirm you are opening the same `data\library.db`. |
| Python dependency install fails | Ensure a recent Python (3.11+); on very new versions, wait for wheels or install Python 3.13. |

Logs appear in the PowerShell window that runs the server.

## 12. Developing further

- Requirements: [`requirements-v1.md`](requirements-v1.md)
- Decisions: [`decisions/`](decisions/)
- Contributor notes: [`../AGENTS.md`](../AGENTS.md)
- Run the tests:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```
