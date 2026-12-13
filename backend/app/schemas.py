"""Pydantic API models.

Field types enforce shape and basic ranges. Domain rules that need custom
error codes (tag length, ISBN checksum, duplicate detection) live in the
repository.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from . import config

Completion = Literal["yes", "no", "started", "abandoned"]


class FormatOut(BaseModel):
    id: int
    name: str


class TagOut(BaseModel):
    id: int
    name: str


class ItemIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=config.NAME_MAX_LENGTH)
    author: str | None = Field(default=None, max_length=config.AUTHOR_MAX_LENGTH)
    editorial: str | None = Field(default=None, max_length=config.EDITORIAL_MAX_LENGTH)
    release_year: int | None = Field(
        default=None,
        ge=config.RELEASE_YEAR_MIN,
        le=config.RELEASE_YEAR_MAX,
    )
    format: str = Field(min_length=1, max_length=config.FORMAT_MAX_LENGTH)
    completion: Completion
    worth_revisiting: bool | None = None
    tags: list[str] = Field(default_factory=list)
    got_from: str | None = Field(default=None, max_length=config.GOT_FROM_MAX_LENGTH)
    isbn: str | None = Field(default=None, max_length=config.ISBN_MAX_LENGTH)
    force: bool = False


class ItemOut(BaseModel):
    id: int
    name: str
    author: str | None
    editorial: str | None
    release_year: int | None
    format: FormatOut
    completion: Completion
    worth_revisiting: bool | None
    tags: list[TagOut]
    got_from: str | None
    isbn: str | None
    created_at: str
    updated_at: str


class ItemListOut(BaseModel):
    items: list[ItemOut]
    total: int


class GotFromOut(BaseModel):
    values: list[str]


class ConfigOut(BaseModel):
    default_locale: str
    supported_locales: list[str]
    tag_max_length: int
    format_max_length: int
    max_tags_per_item: int
    release_year_min: int
    release_year_max: int
