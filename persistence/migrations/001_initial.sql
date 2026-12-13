-- 001_initial.sql
-- v1 ownership catalogue: items, formats, tags, and a reverse word index.

CREATE TABLE IF NOT EXISTS schema_migrations (
    version    INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS formats (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    name_key   TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS tags (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    name_key   TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS tag_words (
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    word   TEXT NOT NULL,
    PRIMARY KEY (tag_id, word)
);

CREATE INDEX IF NOT EXISTS idx_tag_words_word ON tag_words(word);

CREATE TABLE IF NOT EXISTS items (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             TEXT NOT NULL,
    name_key         TEXT NOT NULL,
    author           TEXT,
    author_key       TEXT,
    editorial        TEXT,
    editorial_key    TEXT,
    release_year     INTEGER CHECK (release_year BETWEEN 1000 AND 2100),
    format_id        INTEGER NOT NULL REFERENCES formats(id),
    completion       TEXT NOT NULL CHECK (completion IN ('yes', 'no', 'started', 'abandoned')),
    worth_revisiting INTEGER CHECK (worth_revisiting IN (0, 1)),
    got_from         TEXT,
    got_from_key     TEXT,
    isbn             TEXT,
    created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    deleted_at       TEXT
);

CREATE INDEX IF NOT EXISTS idx_items_name_key ON items(name_key);
CREATE INDEX IF NOT EXISTS idx_items_author_key ON items(author_key);
CREATE INDEX IF NOT EXISTS idx_items_format_id ON items(format_id);
CREATE INDEX IF NOT EXISTS idx_items_completion ON items(completion);
CREATE INDEX IF NOT EXISTS idx_items_isbn ON items(isbn);
CREATE INDEX IF NOT EXISTS idx_items_deleted_at ON items(deleted_at);

CREATE TABLE IF NOT EXISTS item_tags (
    item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (item_id, tag_id)
);

CREATE INDEX IF NOT EXISTS idx_item_tags_tag_id ON item_tags(tag_id);
