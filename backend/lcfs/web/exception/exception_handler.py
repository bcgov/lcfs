import structlog
from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from lcfs.web.exception.exceptions import ValidationErrorException
from starlette.requests import Request
from starlette.responses import JSONResponse
from lcfs.logging_config import correlation_id_var, request_log_context


def _reference_number() -> str | None:
    return correlation_id_var.get() or None


def _make_json_serializable(errors: list) -> list:
    """Convert validation errors to JSON-serializable format."""
    serializable_errors = []
    for error in errors:
        serializable_error = dict(error)
        # Convert ctx values to strings if they contain non-serializable objects
        if "ctx" in serializable_error:
            ctx = serializable_error["ctx"]
            if isinstance(ctx, dict):
                serializable_error["ctx"] = {
                    k: (
                        str(v)
                        if not isinstance(
                            v, (str, int, float, bool, type(None), list, dict)
                        )
                        else v
                    )
                    for k, v in ctx.items()
                }
        serializable_errors.append(serializable_error)
    return serializable_errors


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    standard_errors = []
    for error in errors:
        loc = error.get("loc", ())
        # Use the request payload field, not Pydantic's internal union branch
        # marker (for example ``str`` in ``field.0.str``).
        payload_loc = [part for part in loc if part != "body"]
        field = next(
            (part for part in payload_loc if isinstance(part, str)),
            "__root__",
        )
        if field == "body":
            field = "__root__"
        msg = error.get("msg", "")
        # Pydantic v2 prefixes ValueError messages with "Value error, " — strip it.
        if msg.startswith("Value error, "):
            msg = msg[len("Value error, "):]
        standard_errors.append({"fields": [field], "message": msg})
    content = {
        "message": "Validation failed",
        "details": _make_json_serializable(errors),
        "errors": standard_errors,
    }
    ref = _reference_number()
    if ref:
        content["reference_number"] = ref
    return JSONResponse(status_code=422, content=content)


async def validation_error_exception_handler_no_details(
    request: Request, exc: ValidationErrorException
):
    """Handler for ValidationErrorException that returns content without 'detail' wrapping"""
    return JSONResponse(status_code=422, content=exc.errors)


async def http_exception_handler(request: Request, exc: HTTPException):
    content = (
        dict(exc.detail) if isinstance(exc.detail, dict) else {"detail": exc.detail}
    )
    ref = _reference_number()
    if ref:
        content["reference_number"] = ref
    return JSONResponse(
        status_code=exc.status_code,
        content=content,
        headers=exc.headers or None,
    )


async def global_exception_handler(request: Request, exc: Exception):
    """Handle uncaught exceptions."""
    logger = structlog.get_logger(__name__)
    logger.error(
        "Unhandled exception",
        error=str(exc),
        exc_info=True,
        request=request_log_context(request),
        correlation_id=correlation_id_var.get(),
    )
    ref = _reference_number()
    content = {"detail": "Internal Server Error"}
    if ref:
        content["reference_number"] = ref
    # This response is sent outside the application's middleware, so
    # SecurityHeadersMiddleware never sees it.
    return JSONResponse(
        status_code=500,
        content=content,
        headers={"X-Content-Type-Options": "nosniff"},
    )
