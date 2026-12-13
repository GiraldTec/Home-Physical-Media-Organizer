"""HTTP API routes.

The API is language-neutral: domain errors carry stable codes, and the
frontend owns all translated messages.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from . import config, db, repository
from .errors import AppError
from .schemas import (
    Completion,
    ConfigOut,
    FormatOut,
    GotFromOut,
    ItemIn,
    ItemListOut,
    ItemOut,
    TagOut,
)

router = APIRouter()


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    connection = db.connect(request.app.state.db_path)
    try:
        yield connection
    finally:
        connection.close()


Db = Annotated[sqlite3.Connection, Depends(get_db)]


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/config", response_model=ConfigOut)
def get_config() -> ConfigOut:
    return ConfigOut(
        default_locale=config.DEFAULT_LOCALE,
        supported_locales=list(config.SUPPORTED_LOCALES),
        tag_max_length=config.TAG_MAX_LENGTH,
        format_max_length=config.FORMAT_MAX_LENGTH,
        max_tags_per_item=config.MAX_TAGS_PER_ITEM,
        release_year_min=config.RELEASE_YEAR_MIN,
        release_year_max=config.RELEASE_YEAR_MAX,
    )


@router.get("/items", response_model=ItemListOut)
def get_items(
    connection: Db,
    q: str | None = None,
    format_id: int | None = None,
    completion: Completion | None = None,
    tag_id: Annotated[list[int] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 500,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ItemListOut:
    items, total = repository.list_items(
        connection,
        q=q,
        format_id=format_id,
        completion=completion,
        tag_ids=tag_id,
        limit=limit,
        offset=offset,
    )
    return ItemListOut(items=items, total=total)


@router.post("/items", response_model=ItemOut, status_code=201)
def create_item(connection: Db, payload: ItemIn) -> ItemOut:
    return ItemOut(**repository.create_item(connection, payload))


@router.get("/items/{item_id}", response_model=ItemOut)
def get_item(connection: Db, item_id: int) -> ItemOut:
    item = repository.get_item(connection, item_id)
    if item is None:
        raise AppError("item_not_found", 404)
    return ItemOut(**item)


@router.put("/items/{item_id}", response_model=ItemOut)
def update_item(connection: Db, item_id: int, payload: ItemIn) -> ItemOut:
    return ItemOut(**repository.update_item(connection, item_id, payload))


@router.delete("/items/{item_id}", status_code=204)
def delete_item(connection: Db, item_id: int) -> None:
    repository.delete_item(connection, item_id)


@router.get("/formats", response_model=list[FormatOut])
def get_formats(
    connection: Db,
    q: str | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 500,
) -> list[FormatOut]:
    return [FormatOut(**row) for row in repository.list_formats(connection, q=q, limit=limit)]


@router.get("/tags", response_model=list[TagOut])
def get_tags(
    connection: Db,
    q: str | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
) -> list[TagOut]:
    return [TagOut(**row) for row in repository.list_tags(connection, q=q, limit=limit)]


@router.get("/got-from", response_model=GotFromOut)
def get_got_from(
    connection: Db,
    q: str | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
) -> GotFromOut:
    return GotFromOut(values=repository.list_got_from(connection, q=q, limit=limit))
