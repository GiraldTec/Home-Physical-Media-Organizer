"""Domain errors with stable, language-neutral codes.

The frontend owns the translated messages. The API only returns codes and
parameters, plus duplicate candidates when relevant.
"""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    def __init__(
        self,
        code: str,
        status_code: int = 400,
        *,
        params: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(code)
        self.code = code
        self.status_code = status_code
        self.params = params or {}


class PossibleDuplicate(AppError):
    def __init__(self, candidates: list[dict[str, Any]]) -> None:
        super().__init__("possible_duplicate", 409)
        self.candidates = candidates
