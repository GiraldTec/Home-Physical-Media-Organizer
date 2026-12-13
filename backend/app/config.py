"""Application configuration and tunable constants.

Everything a future maintainer is likely to tweak lives here. In particular,
TAG_MAX_LENGTH is the single source of truth for the verbose-tag limit; it is
also exposed to the frontend through GET /api/config.
"""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

BACKEND_DIR = PROJECT_ROOT / "backend"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
PERSISTENCE_DIR = PROJECT_ROOT / "persistence"
MIGRATIONS_DIR = PERSISTENCE_DIR / "migrations"
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DB_PATH = DATA_DIR / "library.db"

# MEDIA_DB_PATH is useful for tests and for running a second copy of the app.
DB_PATH = Path(os.environ.get("MEDIA_DB_PATH", str(DEFAULT_DB_PATH))).expanduser()

# Tunable product rules -----------------------------------------------------
TAG_MAX_LENGTH = 25
FORMAT_MAX_LENGTH = 50
MAX_TAGS_PER_ITEM = 50

NAME_MAX_LENGTH = 300
AUTHOR_MAX_LENGTH = 200
EDITORIAL_MAX_LENGTH = 200
GOT_FROM_MAX_LENGTH = 200
ISBN_MAX_LENGTH = 20

RELEASE_YEAR_MIN = 1000
RELEASE_YEAR_MAX = 2100

DEFAULT_LOCALE = "es"
SUPPORTED_LOCALES = ("es", "en")

# Seed vocabulary -----------------------------------------------------------
DEFAULT_FORMATS = (
    "libro",
    "cómic",
    "libro de arte",
    "revista",
    "manual",
    "folleto",
    "mapa",
    "videojuego",
)

DEFAULT_TAGS = (
    "aprendizaje",
    "vida",
    "socializar",
    "economía",
    "trabajo",
    "fe",
    "religión",
    "poesía",
    "autoayuda",
    "introspección",
)
