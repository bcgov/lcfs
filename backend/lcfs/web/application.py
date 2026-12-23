import logging
import os
import re
import uuid

import structlog
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from starlette.authentication import (
    AuthenticationBackend,
    AuthCredentials,
    UnauthenticatedUser,
)
from starlette._utils import get_route_path
from starlette.middleware.authentication import AuthenticationMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import HTTPConnection, Request
from starlette.responses import JSONResponse

from lcfs.logging_config import setup_logging, correlation_id_var
from lcfs.services.keycloak.authentication import UserAuthentication
from lcfs.settings import settings
from lcfs.web.api.router import api_router
from lcfs.web.core.host_check import HostHeaderMiddleware, parse_allowed_hosts
from lcfs.web.exception.exceptions import ValidationErrorException
from lcfs.web.exception.exception_handler import (
    validation_error_exception_handler_no_details,
    validation_exception_handler,
    global_exception_handler,
    http_exception_handler,
)
from lcfs.web.lifetime import register_shutdown_event, register_startup_event

origins = [
    "http://localhost",
    "http://localhost:3000",
    "https://lcfs-dev.apps.silver.devops.gov.bc.ca",
    "https://lcfs-test.apps.silver.devops.gov.bc.ca",
    "https://lcfs-prod.apps.silver.devops.gov.bc.ca",
    "https://lcfs.apps.silver.devops.gov.bc.ca",
    "https://lowcarbonfuels.gov.bc.ca",
]

if settings.environment == "dev":
    frontend_port = os.getenv("LCFS_FRONTEND_PUBLISHED_PORT", "3000")
    frontend_origin = f"http://localhost:{frontend_port}"
    if frontend_origin not in origins:
        origins.append(frontend_origin)

# PR preview frontends: lcfs-dev-<N> (Helm pr-build) and lcfs-pr-<N>
# (quickstart pr-open). Shared by CORSMiddleware and the error-response
# wrapper below so the two can't drift apart.
PR_ORIGIN_REGEX = r"^https://lcfs-(?:dev|pr)-\d+\.apps\.silver\.devops\.gov\.bc\.ca$"
pr_origin_pattern = re.compile(PR_ORIGIN_REGEX)

logger = structlog.get_logger(__name__)


class MiddlewareExceptionWrapper(BaseHTTPMiddleware):
    """
    Catches HTTP exception from other middlewares, returns JSON responses, and adds CORS headers.
    """

    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
        except HTTPException as exc:
            response = JSONResponse(
                status_code=exc.status_code,
                content={"status": exc.status_code, "detail": exc.detail},
                headers=exc.headers or None,
            )

            # Check if the request origin is in the allowed origins or is a PR preview
            for name, value in _cors_error_headers(
                request.headers.get("origin")
            ).items():
                response.headers[name] = value

            return response


_READ_METHODS = frozenset({"GET", "HEAD"})
_POST = frozenset({"POST"})
_LINK_KEY_FORM = r"/api/forms/[a-zA-Z0-9_-]{1,50}/[A-Za-z0-9_-]{16,128}"

# Routes anyone may call without signing in: the methods each one serves and a
# pattern for the whole path. Every other method on these paths, and every
# other path, needs a signed-in user.
PUBLIC_ROUTES: tuple[tuple[frozenset[str], re.Pattern[str]], ...] = (
    (_READ_METHODS, re.compile(r"/api/health")),
    (_READ_METHODS, re.compile(r"/api/calculator(?:/.*)?")),
    (_READ_METHODS, re.compile(r"/api/credit-market/public-(?:overview|report)")),
    (_READ_METHODS, re.compile(r"/api/login-bg-images/active")),
    (_READ_METHODS, re.compile(r"/api/login-bg-images/\d+/stream")),
    (_READ_METHODS, re.compile(r"/api/release-notes/overrides")),
    (_POST, re.compile(r"/api/fuel-codes/bulletins(?:/export)?")),
    # Anonymous form access through a link key
    (_READ_METHODS, re.compile(_LINK_KEY_FORM)),
    (_POST, re.compile(_LINK_KEY_FORM + r"/export")),
)

# Paths the platform probes by pod address, so they skip the Host allow-list.
HOST_CHECK_EXEMPT_PATHS = frozenset({"/api/health"})


def is_public_route(scope) -> bool:
    """
    Whether a request may skip authentication.

    The path is computed the way the router computes it, so the two agree
    even when the application is mounted under a root path.
    """
    path = get_route_path(scope).rstrip("/")
    method = scope["method"]
    return any(
        method in methods and pattern.fullmatch(path)
        for methods, pattern in PUBLIC_ROUTES
    )


def is_cors_preflight(conn: HTTPConnection) -> bool:
    return (
        conn.scope["method"] == "OPTIONS"
        and "origin" in conn.headers
        and "access-control-request-method" in conn.headers
    )


def _cors_error_headers(request_origin: str | None) -> dict:
    """CORS headers for error responses produced outside the CORS middleware."""
    if request_origin in origins or (
        request_origin and pr_origin_pattern.match(request_origin)
    ):
        return {"Access-Control-Allow-Origin": request_origin}
    return {}


class RequestBodyTooLarge(HTTPException):
    def __init__(self, max_bytes: int):
        super().__init__(
            status_code=413,
            detail=(
                "Request body exceeds the maximum allowed size of "
                f"{max_bytes // (1024 * 1024)} MB."
            ),
        )


class RequestBodyLimitMiddleware:
    """
    Rejects oversized request bodies before they are buffered or spooled to disk.

    A declared Content-Length over the limit is refused without reading any of
    the body. Bodies without a usable Content-Length (chunked uploads) are
    counted as they arrive and cut off as soon as they pass the limit, so no
    more than the limit is ever read.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        max_bytes = settings.max_request_body_bytes
        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        origin = headers.get(b"origin", b"").decode("latin-1") or None

        try:
            declared = int(headers.get(b"content-length", b""))
        except ValueError:
            declared = None

        response_started = False

        async def send_wrapper(message):
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        async def reject():
            error = RequestBodyTooLarge(max_bytes)
            response = JSONResponse(
                status_code=error.status_code,
                content={"status": error.status_code, "detail": error.detail},
                headers={"Connection": "close", **_cors_error_headers(origin)},
            )
            await response(scope, receive, send)

        if declared is not None and declared > max_bytes:
            await reject()
            return

        received = 0

        async def receive_wrapper():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > max_bytes:
                    raise RequestBodyTooLarge(max_bytes)
            return message

        try:
            await self.app(scope, receive_wrapper, send_wrapper)
        except RequestBodyTooLarge:
            # Normally the app's own HTTPException handling answers with 413;
            # this covers a body read outside that handling.
            if response_started:
                raise
            await reject()


class LazyAuthenticationBackend(AuthenticationBackend):
    def __init__(self, app):
        self.app = app

    async def authenticate(self, request):
        # CORS preflights carry no credentials; CORSMiddleware answers them.
        if is_cors_preflight(request) or is_public_route(request.scope):
            return AuthCredentials([]), UnauthenticatedUser()

        # Lazily retrieve Redis, session, and settings from app state
        redis_client = self.app.state.redis_client
        session_factory = self.app.state.db_session_factory
        settings = self.app.state.settings

        # Now that we have the dependencies, we can instantiate the real backend
        real_backend = UserAuthentication(
            redis_client=redis_client,
            session_factory=session_factory,
            settings=settings,
        )

        # Call the authenticate method of the real backend
        return await real_backend.authenticate(request)


# Middleware to handle correlation IDs
class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
        correlation_id_var.set(correlation_id)
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response


# Middleware to add security-related response headers (LCFS-SEC-024).
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        # Prevents browsers from MIME-sniffing a response away from its
        # declared Content-Type (e.g. treating a downloaded file as HTML/JS).
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response


# Middleware to set context variables
class ContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request.state.correlation_id = correlation_id_var.get()
        response = await call_next(request)
        return response


def get_app() -> FastAPI:
    """
    Get FastAPI application.

    This is the main constructor of an application.

    :return: application.
    """
    # Check if the application is running in development environment
    # This allows for debug attachment from outside our docker container
    # if os.getenv('APP_ENVIRONMENT') == 'dev':
    #     debugpy.listen(('0.0.0.0', 5678))
    #     print("⏳ Waiting for debugger attach on port 5678...")
    #     debugpy.wait_for_client()

    # Map the string log level to the logging module's integer constants
    log_level = getattr(logging, settings.log_level.value.upper(), logging.DEBUG)
    setup_logging(level=log_level)

    # Create the fastapi instance
    app = FastAPI(
        title="LCFS Backend API Development",
        version="0.1.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    # Set up CORS middleware options
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,  # Allows specific origins
        allow_origin_regex=PR_ORIGIN_REGEX,  # Allows PR preview subdomains
        allow_credentials=True,
        allow_methods=["*"],  # Allows all methods
        allow_headers=["*"],  # Allows all headers
        expose_headers=[
            "Content-Disposition",
            "X-Correlation-ID",
        ],  # Expose so frontend can read ref on error responses
    )

    # Apply middlewares. Starlette treats the most recently added middleware as
    # the outermost layer.
    app.add_middleware(AuthenticationMiddleware, backend=LazyAuthenticationBackend(app))
    app.add_middleware(MiddlewareExceptionWrapper)
    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(ContextMiddleware)
    # Oversized bodies are refused before any other middleware or the
    # multipart parser touches them; only the host check runs earlier.
    app.add_middleware(RequestBodyLimitMiddleware)
    # Runs before authentication or any other work on the request.
    app.add_middleware(
        HostHeaderMiddleware,
        allowed_hosts=parse_allowed_hosts(settings.allowed_hosts),
        exempt_paths=HOST_CHECK_EXEMPT_PATHS,
    )
    # Only annotates responses, so it sits outside the host check and the body
    # limit to cover the 400 and 413 they send themselves. Uncaught exceptions
    # are answered outside all of these; global_exception_handler sets the
    # header on that 500.
    app.add_middleware(SecurityHeadersMiddleware)

    # Register exception handlers
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(
        ValidationErrorException, validation_error_exception_handler_no_details
    )
    app.add_exception_handler(Exception, global_exception_handler)

    # Adds prometheus metrics instrumentation.
    Instrumentator().instrument(app).expose(app)

    # Adds startup and shutdown events.
    register_startup_event(app)
    register_shutdown_event(app)

    # Main router for the API.
    app.include_router(router=api_router, prefix="/api")

    return app
