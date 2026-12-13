"""Text normalization, tokenization and ISBN helpers.

Search keys are accent-insensitive and case-folded. Display values are never
rewritten here; normalization only produces keys and index words.
"""

from __future__ import annotations

import re
import unicodedata

_WHITESPACE_RE = re.compile(r"\s+")
_NON_ALNUM_RE = re.compile(r"[^\W_]+", re.UNICODE)
_ISBN_CLEAN_RE = re.compile(r"[^0-9Xx]")


def clean_text(value: str) -> str:
    """Collapse whitespace and trim, preserving the display text."""
    return _WHITESPACE_RE.sub(" ", value).strip()


def clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = clean_text(value)
    return cleaned or None


def normalize_text(value: str | None) -> str:
    """Accent-insensitive, case-folded key used for matching and search."""
    if not value:
        return ""
    decomposed = unicodedata.normalize("NFKD", value)
    without_marks = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return _WHITESPACE_RE.sub(" ", without_marks.casefold()).strip()


def tokenize(value: str) -> list[str]:
    """Split a tag into normalized words for the reverse index."""
    return _NON_ALNUM_RE.findall(normalize_text(value))


def _isbn13_check_digit(first12: str) -> str:
    total = sum((1 if index % 2 == 0 else 3) * int(char) for index, char in enumerate(first12))
    return str((10 - total % 10) % 10)


def _valid_isbn10(value: str) -> bool:
    if len(value) != 10 or not value[:9].isdigit():
        return False
    if value[9] not in "0123456789X":
        return False
    total = sum(
        (10 - index) * (10 if char == "X" else int(char))
        for index, char in enumerate(value)
    )
    return total % 11 == 0


def _valid_isbn13(value: str) -> bool:
    if len(value) != 13 or not value.isdigit():
        return False
    if not value.startswith(("978", "979")):
        return False
    total = sum(
        (1 if index % 2 == 0 else 3) * int(char)
        for index, char in enumerate(value[:12])
    )
    return (10 - total % 10) % 10 == int(value[12])


def isbn10_to_13(value: str) -> str:
    first12 = "978" + value[:9]
    return first12 + _isbn13_check_digit(first12)


def normalize_isbn(raw: str | None) -> str | None:
    """Return a canonical ISBN-13, or None when empty.

    Raises ValueError for a non-empty invalid value.
    """
    if raw is None:
        return None
    value = _ISBN_CLEAN_RE.sub("", raw.strip()).upper()
    if not value:
        return None
    if len(value) == 10:
        if not _valid_isbn10(value):
            raise ValueError("invalid_isbn")
        return isbn10_to_13(value)
    if len(value) == 13:
        if not _valid_isbn13(value):
            raise ValueError("invalid_isbn")
        return value
    raise ValueError("invalid_isbn")
