"""Structured error responses. Internal details go to the log, never to the client."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("api")


class AppError(Exception):
    status_code, code = 500, "INTERNAL_ERROR"

    def __init__(self, message: str, code: str | None = None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.code = code or self.code
        self.status_code = status_code or self.status_code


class ValidationError(AppError):
    status_code, code = 400, "INVALID_INPUT"


class ModelUnavailableError(AppError):
    status_code, code = 503, "MODEL_UNAVAILABLE"


class InferenceError(AppError):
    status_code, code = 500, "INFERENCE_FAILED"


def _resp(status, code, msg):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": msg}})


def register_handlers(app: FastAPI):
    @app.exception_handler(AppError)
    async def _app(_: Request, e: AppError):
        log.warning("%s: %s", e.code, e.message)
        return _resp(e.status_code, e.code, e.message)

    @app.exception_handler(RequestValidationError)
    async def _val(_: Request, e: RequestValidationError):
        return _resp(422, "BAD_REQUEST", "Invalid request. Send multipart/form-data with a 'file' field.")

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, e: StarletteHTTPException):
        return _resp(e.status_code, "HTTP_ERROR", str(e.detail))

    @app.exception_handler(Exception)
    async def _any(_: Request, e: Exception):
        log.exception("Unhandled error")
        return _resp(500, "INTERNAL_ERROR", "Unexpected server error. Please try again.")
