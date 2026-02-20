from __future__ import annotations

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400, detail: str | None = None):
        self.message = message
        self.status_code = status_code
        self.detail = detail
        super().__init__(message)


class NotFoundError(AppError):
    def __init__(self, resource: str, resource_id: str | None = None):
        msg = f"{resource} not found"
        if resource_id:
            msg = f"{resource} with id '{resource_id}' not found"
        super().__init__(message=msg, status_code=404)


class ConflictError(AppError):
    def __init__(self, message: str):
        super().__init__(message=message, status_code=409)


class ValidationError(AppError):
    def __init__(self, message: str):
        super().__init__(message=message, status_code=422)


class ExtractionError(AppError):
    def __init__(self, message: str):
        super().__init__(message=message, status_code=500, detail="Extraction failed")


class GenerationError(AppError):
    def __init__(self, message: str):
        super().__init__(message=message, status_code=500, detail="Document generation failed")


class WorkflowError(AppError):
    def __init__(self, message: str):
        super().__init__(message=message, status_code=400, detail="Workflow violation")


async def app_exception_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.message,
            "detail": exc.detail,
        },
    )


async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if not isinstance(exc, HTTPException) else exc.detail,
        },
    )
