"""FastAPI application factory and error handling."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import api, config, db
from .errors import AppError


def create_app(db_path: Path | None = None) -> FastAPI:
    resolved_db_path = Path(db_path or config.DB_PATH)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Importing the module must not touch the filesystem; only starting the
        # server (or entering a TestClient context) creates/migrates the DB.
        db.init_db(app.state.db_path)
        yield

    app = FastAPI(
        title="Home Physical Media Organizer",
        version="0.1.0",
        description="Local ownership catalogue for physical media.",
        lifespan=lifespan,
    )
    app.state.db_path = resolved_db_path

    app.include_router(api.router, prefix="/api")
    app.mount(
        "/static",
        StaticFiles(directory=config.FRONTEND_DIR),
        name="static",
    )

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(config.FRONTEND_DIR / "index.html")

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        error: dict[str, Any] = {"code": exc.code}
        if exc.params:
            error["params"] = exc.params
        candidates = getattr(exc, "candidates", None)
        if candidates is not None:
            error["candidates"] = candidates
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": error},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        fields: dict[str, str] = {}
        for error in exc.errors():
            location = error.get("loc", ())
            field = str(location[-1]) if location else "body"
            error_type = error.get("type", "invalid")
            if error_type in ("missing", "string_too_short"):
                code = "required"
            elif error_type == "string_too_long":
                code = "too_long"
            elif error_type == "literal_error":
                code = "invalid_option"
            elif error_type in (
                "greater_than_equal",
                "less_than_equal",
                "greater_than",
                "less_than",
            ):
                code = "out_of_range"
            else:
                code = "invalid"
            fields.setdefault(field, code)
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "validation_error", "fields": fields}},
        )

    return app


app = create_app()
