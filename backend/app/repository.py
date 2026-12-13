"""Data access and domain rules.

The repository owns normalization, tag/format get-or-create, duplicate
detection, soft deletes and the SQL used by the API. It knows nothing about
HTTP; errors are raised as AppError so the API can serialize stable codes.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from . import config
from .db import utc_now_iso
from .errors import AppError, PossibleDuplicate
from .schemas import ItemIn
from .text import clean_optional, clean_text, normalize_isbn, normalize_text, tokenize

COMPLETIONS = ("yes", "no", "started", "abandoned")


def _tags_for_item(connection: sqlite3.Connection, item_id: int) -> list[dict[str, Any]]:
    rows = connection.execute(
        """
        SELECT t.id, t.name
        FROM tags t
        JOIN item_tags it ON it.tag_id = t.id
        WHERE it.item_id = ?
        ORDER BY t.name COLLATE NOCASE, t.id
        """,
        (item_id,),
    ).fetchall()
    return [{"id": row["id"], "name": row["name"]} for row in rows]


def _row_to_item(connection: sqlite3.Connection, row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "author": row["author"],
        "editorial": row["editorial"],
        "release_year": row["release_year"],
        "format": {"id": row["format_id"], "name": row["format_name"]},
        "completion": row["completion"],
        "worth_revisiting": (
            None if row["worth_revisiting"] is None else bool(row["worth_revisiting"])
        ),
        "tags": _tags_for_item(connection, row["id"]),
        "got_from": row["got_from"],
        "isbn": row["isbn"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def get_item(connection: sqlite3.Connection, item_id: int) -> dict[str, Any] | None:
    row = connection.execute(
        """
        SELECT i.*, f.name AS format_name
        FROM items i
        JOIN formats f ON f.id = i.format_id
        WHERE i.id = ? AND i.deleted_at IS NULL
        """,
        (item_id,),
    ).fetchone()
    return None if row is None else _row_to_item(connection, row)


def _clean_tags(tags: list[str]) -> list[str]:
    cleaned_tags: list[str] = []
    seen: set[str] = set()
    for raw in tags:
        cleaned = clean_text(raw)
        if not cleaned:
            continue
        if len(cleaned) > config.TAG_MAX_LENGTH:
            raise AppError(
                "tag_too_long",
                422,
                params={"max": config.TAG_MAX_LENGTH},
            )
        key = normalize_text(cleaned)
        if key in seen:
            continue
        seen.add(key)
        cleaned_tags.append(cleaned)
    if len(cleaned_tags) > config.MAX_TAGS_PER_ITEM:
        raise AppError(
            "too_many_tags",
            422,
            params={"max": config.MAX_TAGS_PER_ITEM},
        )
    return cleaned_tags


def _clean_fields(data: ItemIn) -> dict[str, Any]:
    name = clean_text(data.name)
    if not name:
        raise AppError("name_required", 422)

    format_name = clean_text(data.format)
    if not format_name:
        raise AppError("format_required", 422)

    if data.release_year is not None and not (
        config.RELEASE_YEAR_MIN <= data.release_year <= config.RELEASE_YEAR_MAX
    ):
        raise AppError(
            "out_of_range",
            422,
            params={
                "min": config.RELEASE_YEAR_MIN,
                "max": config.RELEASE_YEAR_MAX,
            },
        )

    try:
        isbn = normalize_isbn(data.isbn)
    except ValueError:
        raise AppError("invalid_isbn", 422) from None

    return {
        "name": name,
        "name_key": normalize_text(name),
        "author": clean_optional(data.author),
        "author_key": normalize_text(data.author) or None,
        "editorial": clean_optional(data.editorial),
        "editorial_key": normalize_text(data.editorial) or None,
        "release_year": data.release_year,
        "format_name": format_name,
        "completion": data.completion,
        "worth_revisiting": data.worth_revisiting,
        "tags": _clean_tags(data.tags),
        "got_from": clean_optional(data.got_from),
        "got_from_key": normalize_text(data.got_from) or None,
        "isbn": isbn,
    }


def _get_or_create_format(connection: sqlite3.Connection, name: str) -> dict[str, Any]:
    cleaned = clean_text(name)
    if not cleaned:
        raise AppError("format_required", 422)
    if len(cleaned) > config.FORMAT_MAX_LENGTH:
        raise AppError(
            "format_too_long",
            422,
            params={"max": config.FORMAT_MAX_LENGTH},
        )
    key = normalize_text(cleaned)
    connection.execute(
        "INSERT OR IGNORE INTO formats (name, name_key) VALUES (?, ?)",
        (cleaned, key),
    )
    row = connection.execute(
        "SELECT id, name FROM formats WHERE name_key = ?",
        (key,),
    ).fetchone()
    return {"id": row["id"], "name": row["name"]}


def _get_or_create_tag(connection: sqlite3.Connection, name: str) -> dict[str, Any]:
    cleaned = clean_text(name)
    if not cleaned:
        raise AppError("tag_required", 422)
    if len(cleaned) > config.TAG_MAX_LENGTH:
        raise AppError(
            "tag_too_long",
            422,
            params={"max": config.TAG_MAX_LENGTH},
        )
    key = normalize_text(cleaned)
    connection.execute(
        "INSERT OR IGNORE INTO tags (name, name_key) VALUES (?, ?)",
        (cleaned, key),
    )
    row = connection.execute(
        "SELECT id, name FROM tags WHERE name_key = ?",
        (key,),
    ).fetchone()
    for word in tokenize(cleaned):
        connection.execute(
            "INSERT OR IGNORE INTO tag_words (tag_id, word) VALUES (?, ?)",
            (row["id"], word),
        )
    return {"id": row["id"], "name": row["name"]}


def _replace_item_tags(
    connection: sqlite3.Connection,
    item_id: int,
    tag_names: list[str],
) -> None:
    connection.execute("DELETE FROM item_tags WHERE item_id = ?", (item_id,))
    seen: set[int] = set()
    for name in tag_names:
        tag = _get_or_create_tag(connection, name)
        if tag["id"] in seen:
            continue
        seen.add(tag["id"])
        connection.execute(
            "INSERT OR IGNORE INTO item_tags (item_id, tag_id) VALUES (?, ?)",
            (item_id, tag["id"]),
        )


def find_duplicates(
    connection: sqlite3.Connection,
    *,
    name_key: str,
    author_key: str | None,
    isbn: str | None,
    exclude_id: int | None = None,
) -> list[dict[str, Any]]:
    conditions: list[str] = []
    params: list[Any] = []

    if isbn:
        conditions.append("i.isbn = ?")
        params.append(isbn)

    if name_key:
        title_condition = "(i.name_key = ?"
        params.append(name_key)
        if author_key:
            title_condition += (
                " AND (i.author_key = ? OR i.author_key IS NULL OR i.author_key = '')"
            )
            params.append(author_key)
        title_condition += ")"
        conditions.append(title_condition)

    if not conditions:
        return []

    exclude_sql = ""
    if exclude_id is not None:
        exclude_sql = " AND i.id <> ?"
        params.append(exclude_id)

    rows = connection.execute(
        f"""
        SELECT i.id, i.name, i.author, i.release_year, i.isbn, i.completion,
               f.name AS format_name
        FROM items i
        JOIN formats f ON f.id = i.format_id
        WHERE i.deleted_at IS NULL AND ({" OR ".join(conditions)}){exclude_sql}
        ORDER BY i.created_at DESC, i.id DESC
        LIMIT 5
        """,
        params,
    ).fetchall()

    return [
        {
            "id": row["id"],
            "name": row["name"],
            "author": row["author"],
            "release_year": row["release_year"],
            "isbn": row["isbn"],
            "completion": row["completion"],
            "format": row["format_name"],
        }
        for row in rows
    ]


def create_item(connection: sqlite3.Connection, data: ItemIn) -> dict[str, Any]:
    fields = _clean_fields(data)

    if not data.force:
        candidates = find_duplicates(
            connection,
            name_key=fields["name_key"],
            author_key=fields["author_key"],
            isbn=fields["isbn"],
        )
        if candidates:
            raise PossibleDuplicate(candidates)

    now = utc_now_iso()
    with connection:
        fmt = _get_or_create_format(connection, fields["format_name"])
        cursor = connection.execute(
            """
            INSERT INTO items (
                name, name_key, author, author_key, editorial, editorial_key,
                release_year, format_id, completion, worth_revisiting,
                got_from, got_from_key, isbn, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fields["name"],
                fields["name_key"],
                fields["author"],
                fields["author_key"],
                fields["editorial"],
                fields["editorial_key"],
                fields["release_year"],
                fmt["id"],
                fields["completion"],
                None
                if fields["worth_revisiting"] is None
                else int(fields["worth_revisiting"]),
                fields["got_from"],
                fields["got_from_key"],
                fields["isbn"],
                now,
                now,
            ),
        )
        item_id = int(cursor.lastrowid)
        _replace_item_tags(connection, item_id, fields["tags"])

    item = get_item(connection, item_id)
    if item is None:
        raise AppError("item_not_found", 500)
    return item


def update_item(
    connection: sqlite3.Connection,
    item_id: int,
    data: ItemIn,
) -> dict[str, Any]:
    existing = connection.execute(
        "SELECT id FROM items WHERE id = ? AND deleted_at IS NULL",
        (item_id,),
    ).fetchone()
    if existing is None:
        raise AppError("item_not_found", 404)

    fields = _clean_fields(data)
    now = utc_now_iso()

    if not data.force:
        candidates = find_duplicates(
            connection,
            name_key=fields["name_key"],
            author_key=fields["author_key"],
            isbn=fields["isbn"],
            exclude_id=item_id,
        )
        if candidates:
            raise PossibleDuplicate(candidates)

    with connection:
        fmt = _get_or_create_format(connection, fields["format_name"])
        connection.execute(
            """
            UPDATE items SET
                name = ?, name_key = ?,
                author = ?, author_key = ?,
                editorial = ?, editorial_key = ?,
                release_year = ?,
                format_id = ?,
                completion = ?,
                worth_revisiting = ?,
                got_from = ?, got_from_key = ?,
                isbn = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                fields["name"],
                fields["name_key"],
                fields["author"],
                fields["author_key"],
                fields["editorial"],
                fields["editorial_key"],
                fields["release_year"],
                fmt["id"],
                fields["completion"],
                None
                if fields["worth_revisiting"] is None
                else int(fields["worth_revisiting"]),
                fields["got_from"],
                fields["got_from_key"],
                fields["isbn"],
                now,
                item_id,
            ),
        )
        _replace_item_tags(connection, item_id, fields["tags"])

    item = get_item(connection, item_id)
    if item is None:
        raise AppError("item_not_found", 404)
    return item


def delete_item(connection: sqlite3.Connection, item_id: int) -> None:
    now = utc_now_iso()
    with connection:
        cursor = connection.execute(
            """
            UPDATE items
            SET deleted_at = ?, updated_at = ?
            WHERE id = ? AND deleted_at IS NULL
            """,
            (now, now, item_id),
        )
        if cursor.rowcount == 0:
            raise AppError("item_not_found", 404)


def list_items(
    connection: sqlite3.Connection,
    *,
    q: str | None = None,
    format_id: int | None = None,
    completion: str | None = None,
    tag_ids: list[int] | None = None,
    limit: int = 500,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    conditions = ["i.deleted_at IS NULL"]
    params: list[Any] = []

    if q:
        for token in tokenize(q):
            like = f"%{token}%"
            conditions.append(
                """
                (
                    i.name_key LIKE ? OR i.author_key LIKE ? OR
                    i.editorial_key LIKE ? OR i.got_from_key LIKE ? OR
                    i.isbn LIKE ? OR
                    EXISTS (
                        SELECT 1
                        FROM item_tags it
                        JOIN tags t ON t.id = it.tag_id
                        WHERE it.item_id = i.id AND t.name_key LIKE ?
                    )
                )
                """
            )
            params.extend([like] * 6)

    if format_id is not None:
        conditions.append("i.format_id = ?")
        params.append(format_id)

    if completion:
        if completion not in COMPLETIONS:
            raise AppError("invalid_option", 422, params={"field": "completion"})
        conditions.append("i.completion = ?")
        params.append(completion)

    for tag_id in dict.fromkeys(tag_ids or []):
        conditions.append(
            "EXISTS (SELECT 1 FROM item_tags it WHERE it.item_id = i.id AND it.tag_id = ?)"
        )
        params.append(tag_id)

    where_sql = " AND ".join(conditions)
    total = connection.execute(
        f"SELECT COUNT(*) AS total FROM items i WHERE {where_sql}",
        params,
    ).fetchone()["total"]

    rows = connection.execute(
        f"""
        SELECT i.*, f.name AS format_name
        FROM items i
        JOIN formats f ON f.id = i.format_id
        WHERE {where_sql}
        ORDER BY i.created_at DESC, i.id DESC
        LIMIT ? OFFSET ?
        """,
        [*params, limit, offset],
    ).fetchall()

    return [_row_to_item(connection, row) for row in rows], int(total)


def list_formats(
    connection: sqlite3.Connection,
    *,
    q: str | None = None,
    limit: int = 500,
) -> list[dict[str, Any]]:
    params: list[Any] = []
    where = ""
    if q:
        where = "WHERE name_key LIKE ?"
        params.append(f"%{normalize_text(q)}%")
    rows = connection.execute(
        f"""
        SELECT id, name
        FROM formats
        {where}
        ORDER BY name COLLATE NOCASE, id
        LIMIT ?
        """,
        [*params, limit],
    ).fetchall()
    return [{"id": row["id"], "name": row["name"]} for row in rows]


def list_tags(
    connection: sqlite3.Connection,
    *,
    q: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    tokens = tokenize(q) if q else []

    if tokens:
        token_conditions = " AND ".join(
            "EXISTS (SELECT 1 FROM tag_words w WHERE w.tag_id = t.id AND w.word LIKE ?)"
            for _ in tokens
        )
        params: list[Any] = [f"{token}%" for token in tokens]
        query = f"""
            SELECT t.id, t.name,
                   (SELECT COUNT(*) FROM item_tags it WHERE it.tag_id = t.id) AS uses
            FROM tags t
            WHERE {token_conditions}
            ORDER BY
                CASE WHEN t.name_key = ? THEN 0
                     WHEN t.name_key LIKE ? THEN 1
                     ELSE 2 END,
                uses DESC,
                t.name COLLATE NOCASE
            LIMIT ?
        """
        params.extend([normalize_text(q), f"{normalize_text(q)}%", limit])
    else:
        query = """
            SELECT t.id, t.name,
                   (SELECT COUNT(*) FROM item_tags it WHERE it.tag_id = t.id) AS uses
            FROM tags t
            ORDER BY uses DESC, t.name COLLATE NOCASE
            LIMIT ?
        """
        params = [limit]

    rows = connection.execute(query, params).fetchall()
    return [{"id": row["id"], "name": row["name"]} for row in rows]


def list_got_from(
    connection: sqlite3.Connection,
    *,
    q: str | None = None,
    limit: int = 100,
) -> list[str]:
    params: list[Any] = []
    where = "deleted_at IS NULL AND got_from IS NOT NULL AND got_from <> ''"
    if q:
        where += " AND got_from_key LIKE ?"
        params.append(f"%{normalize_text(q)}%")
    rows = connection.execute(
        f"""
        SELECT DISTINCT got_from
        FROM items
        WHERE {where}
        ORDER BY got_from COLLATE NOCASE
        LIMIT ?
        """,
        [*params, limit],
    ).fetchall()
    return [row["got_from"] for row in rows]
