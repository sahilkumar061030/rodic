"""One error shape for the whole API: {code, message, details}."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class NotFound(AppError):
    def __init__(self, message: str = "Not found") -> None:
        super().__init__("not_found", message, 404)


class Unauthorized(AppError):
    def __init__(self, message: str = "Invalid or missing credentials") -> None:
        super().__init__("unauthorized", message, 401)


class Forbidden(AppError):
    def __init__(self, message: str = "Not allowed") -> None:
        super().__init__("forbidden", message, 403)


class Conflict(AppError):
    def __init__(self, message: str) -> None:
        super().__init__("conflict", message, 409)


class NotSupported(AppError):
    def __init__(self, message: str) -> None:
        super().__init__("not_implemented", message, 501)


def _payload(code: str, message: str, details: Any = None) -> dict[str, Any]:
    return {"code": code, "message": message, "details": details}


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_payload(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Name the field and the reason: "Request validation failed" alone tells
        # a client nothing about what to send.
        problems = []
        for error in exc.errors():
            field = ".".join(str(part) for part in error.get("loc", ()) if part != "body")
            msg = error.get("msg", "invalid")
            problems.append(f"{field}: {msg}" if field else msg)
        message = "Request validation failed"
        if problems:
            message = f"{message}: {'; '.join(problems)}"
        return JSONResponse(
            status_code=422,
            content=_payload("validation_error", message, exc.errors()),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_payload("http_error", str(exc.detail), None),
        )

    @app.exception_handler(IntegrityError)
    async def _integrity(_: Request, exc: IntegrityError) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content=_payload("conflict", "The operation violates a data constraint", str(exc.orig)),
        )
