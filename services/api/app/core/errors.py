"""Stable error response format. Internal stack traces are never exposed."""

from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.context import request_id_var
from app.core.middleware import REQUEST_ID_HEADER

_CODES = {
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "validation_error",
}


def error_body(code: str, message: str, details: object | None = None) -> dict[str, object]:
    body: dict[str, object] = {"code": code, "message": message, "request_id": request_id_var.get()}
    if details is not None:
        body["details"] = details
    return {"error": body}


def _response(status: int, body: dict[str, object], headers: Mapping[str, str] | None = None) -> JSONResponse:
    resp = JSONResponse(status_code=status, content=body, headers=headers)
    if (rid := request_id_var.get()) is not None:
        resp.headers[REQUEST_ID_HEADER] = rid
    return resp


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = _CODES.get(exc.status_code, "http_error")
        if isinstance(exc.detail, list):  # e.g. whole-object validation messages
            return _response(
                exc.status_code, error_body(code, "Request validation failed", exc.detail), exc.headers
            )
        return _response(exc.status_code, error_body(code, str(exc.detail)), exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        details = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        return _response(422, error_body("validation_error", "Request validation failed", details))
