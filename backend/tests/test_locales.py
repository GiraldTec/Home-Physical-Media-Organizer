"""Locale catalogue tests.

Every UI string must exist in both languages. Missing keys are a test failure,
and unused keys are reported as a warning-free assertion for the Spanish file
(which is the source of truth).
"""

from __future__ import annotations

import json
from pathlib import Path

LOCALES_DIR = Path(__file__).resolve().parents[2] / "frontend" / "locales"


def load(locale: str) -> dict[str, str]:
    return json.loads((LOCALES_DIR / f"{locale}.json").read_text(encoding="utf-8"))


def test_locale_files_have_identical_keys():
    es = load("es")
    en = load("en")
    assert set(es) == set(en), {
        "missing_in_en": sorted(set(es) - set(en)),
        "missing_in_es": sorted(set(en) - set(es)),
    }


def test_locale_values_are_non_empty_strings():
    for locale in ("es", "en"):
        for key, value in load(locale).items():
            assert isinstance(value, str) and value.strip(), f"{locale}:{key} is empty"


def test_placeholders_match_between_locales():
    import re

    es = load("es")
    en = load("en")
    for key in es:
        es_params = set(re.findall(r"\{(\w+)\}", es[key]))
        en_params = set(re.findall(r"\{(\w+)\}", en[key]))
        assert es_params == en_params, f"{key}: {es_params} != {en_params}"


def test_completion_values_are_translated_in_both_locales():
    for locale in ("es", "en"):
        messages = load(locale)
        for code in ("yes", "no", "started", "abandoned"):
            assert f"completion.{code}" in messages
