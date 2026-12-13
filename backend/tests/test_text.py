"""Unit tests for normalization, tokenization and ISBN handling."""

from __future__ import annotations

import pytest

from backend.app.text import (
    clean_text,
    normalize_isbn,
    normalize_text,
    tokenize,
)


def test_normalize_text_is_accent_and_case_insensitive():
    assert normalize_text("  Poesía  ") == "poesia"
    assert normalize_text("CÓMIC") == "comic"
    assert normalize_text(None) == ""


def test_tokenize_splits_words_and_punctuation():
    assert tokenize("regalo de Ana") == ["regalo", "de", "ana"]
    assert tokenize("releer de vez en cuando") == ["releer", "de", "vez", "en", "cuando"]
    assert tokenize("  ") == []


def test_clean_text_collapses_whitespace():
    assert clean_text("  a   b \n c ") == "a b c"


def test_isbn10_is_upgraded_to_isbn13():
    assert normalize_isbn("0-306-40615-2") == "9780306406157"


def test_isbn13_is_kept():
    assert normalize_isbn("978-0-306-40615-7") == "9780306406157"


def test_empty_isbn_becomes_none():
    assert normalize_isbn("   ") is None
    assert normalize_isbn(None) is None


@pytest.mark.parametrize("value", ["123", "9780306406158", "0-306-40615-3"])
def test_invalid_isbn_is_rejected(value):
    with pytest.raises(ValueError):
        normalize_isbn(value)
