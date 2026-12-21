import io
import logging
import re
from types import SimpleNamespace

import pytest
import structlog
from fastapi import FastAPI, Request
from httpx import ASGITransport, AsyncClient
from starlette.authentication import UnauthenticatedUser

from lcfs import logging_config
from lcfs.logging_config import censor_sensitive_data_processor, setup_logging
from lcfs.web.core.decorators import (
    extract_context,
    public_view_handler,
    request_var,
    service_handler,
    session_var,
    user_var,
)
from lcfs.web.core.rate_limit import RATE_LIMIT_EXEMPT
from lcfs.web.exception.exception_handler import global_exception_handler

JWT = "eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiJsZWFrIn0.c2lnbmF0dXJlLXZhbHVl"
LINK_KEY = "Zx9LinkKeyVALUE-4f2a8c1e7b"
EMAIL = "jane.doe@example.com"
PHONE = "250-555-0199"
COOKIE_VALUE = "session=cookie-secret-123"
CLIENT_IP = "203.0.113.77"
QUERY_SECRET = "query-secret-456"

REDACTED = "***"

SECRETS = [JWT, LINK_KEY, EMAIL, PHONE, "cookie-secret-123", CLIENT_IP, QUERY_SECRET]
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")


@pytest.fixture
def rendered_logs(monkeypatch):
    """
    Run the production logging pipeline and return a reader for everything it
    rendered, with colour codes stripped and no line wrapping, so a secret cannot
    hide behind highlighting or a wrapped line.
    """
    monkeypatch.setenv("COLUMNS", "10000")
    root = logging.getLogger()
    saved_handlers, saved_level = root.handlers[:], root.level
    saved_config = structlog.get_config()
    # The test client's own request log line is not application output.
    client_logger = logging.getLogger("httpx")
    saved_client_level = client_logger.level
    buffer = io.StringIO()

    setup_logging()
    root.handlers[0].setStream(buffer)
    client_logger.setLevel(logging.WARNING)
    try:
        yield lambda: ANSI_ESCAPE.sub("", buffer.getvalue())
    finally:
        structlog.configure(**saved_config)
        root.handlers, root.level = saved_handlers, saved_level
        client_logger.setLevel(saved_client_level)


@service_handler
async def failing_service(contact_email, link_key):
    raise RuntimeError(f"could not notify {contact_email} at {PHONE}")


def build_app():
    app = FastAPI()
    app.add_exception_handler(Exception, global_exception_handler)

    @app.middleware("http")
    async def anonymous_user(request: Request, call_next):
        request.scope["user"] = UnauthenticatedUser()
        return await call_next(request)

    @app.get("/api/forms/{form_slug}/{link_key}")
    @public_view_handler(rate_limit=RATE_LIMIT_EXEMPT)
    async def view_failure(request: Request, form_slug: str, link_key: str):
        contact_email, contact_phone, access_token = EMAIL, PHONE, JWT
        raise RuntimeError(f"lookup failed for {contact_email} / {contact_phone}")

    @app.get("/api/forms/{form_slug}/{link_key}/notify")
    @public_view_handler(rate_limit=RATE_LIMIT_EXEMPT)
    async def service_failure(request: Request, form_slug: str, link_key: str):
        return await failing_service(contact_email=EMAIL, link_key=link_key)

    @app.get("/api/forms/{form_slug}/{link_key}/raw")
    async def unhandled_failure(form_slug: str, link_key: str):
        raise RuntimeError(f"raw failure for {EMAIL} using {JWT}")

    return app


@pytest.mark.anyio
@pytest.mark.parametrize("suffix", ["", "/notify", "/raw"])
async def test_error_logs_contain_no_secrets_or_pii(rendered_logs, suffix):
    async with AsyncClient(
        transport=ASGITransport(app=build_app(), raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        response = await client.get(
            f"/api/forms/test-form/{LINK_KEY}{suffix}?token={QUERY_SECRET}",
            headers={
                "Authorization": f"Bearer {JWT}",
                "Cookie": COOKIE_VALUE,
                "X-Forwarded-For": CLIENT_IP,
                "X-Contact-Email": EMAIL,
                "User-Agent": "pytest-agent",
            },
        )

    assert response.status_code == 500
    output = rendered_logs()
    assert "Unhandled exception" in output
    for secret in SECRETS:
        assert secret not in output, f"{secret!r} leaked into the error log"
    # The useful, non-sensitive request context is still there.
    route = "/api/forms/{form_slug}/{link_key}" + suffix
    assert f"'path': '{route}'" in output
    assert "'user-agent': 'pytest-agent'" in output


def test_extract_context_logs_local_variable_types_not_values():
    request_var.set(None)
    user_var.set(None)
    session_var.set(None)

    def level_one():
        access_token, contact_email = JWT, EMAIL

        def level_two():
            def level_three():
                return extract_context()

            return level_three()

        return level_two()

    context = level_one()

    assert context["local_var_types"]["access_token"] == "str"
    assert JWT not in repr(context)
    assert EMAIL not in repr(context)


def test_request_log_context_uses_route_template_and_allow_listed_headers():
    request = SimpleNamespace(
        scope={
            "route": SimpleNamespace(path_format="/api/forms/{form_slug}/{link_key}")
        },
        url=SimpleNamespace(path=f"/api/forms/test-form/{LINK_KEY}"),
        path_params={"form_slug": "test-form", "link_key": LINK_KEY},
        method="GET",
        headers={
            "authorization": f"Bearer {JWT}",
            "cookie": COOKIE_VALUE,
            "x-forwarded-for": CLIENT_IP,
            "content-type": "application/json",
        },
    )

    assert logging_config.request_log_context(request) == {
        "path": "/api/forms/{form_slug}/{link_key}",
        "method": "GET",
        "headers": {"content-type": "application/json"},
    }


def test_request_log_context_masks_path_params_without_a_route():
    request = SimpleNamespace(
        scope={},
        url=SimpleNamespace(path=f"/api/forms/test-form/{LINK_KEY}"),
        path_params={"link_key": LINK_KEY},
        method="GET",
        headers={},
    )

    assert (
        logging_config.request_log_context(request)["path"]
        == f"/api/forms/test-form/{REDACTED}"
    )


@pytest.mark.parametrize(
    "key",
    [
        "password",
        "access_token",
        "Authorization",
        "Cookie",
        "set-cookie",
        "X-Forwarded-For",
        "x-forwarded-host",
        "link_key",
        "keycloak_email",
        "phone_number",
        "client_secret",
    ],
)
def test_censor_masks_sensitive_keys_at_any_depth(key):
    event = censor_sensitive_data_processor(
        None, None, {"event": "x", "context": {"nested": [{key: "value"}]}}
    )

    assert event["context"]["nested"][0][key] == REDACTED


def test_censor_leaves_exc_info_and_ordinary_fields_alone():
    exc_info = (RuntimeError, RuntimeError("boom"), None)
    event = censor_sensitive_data_processor(
        None,
        None,
        {"event": "x", "exc_info": exc_info, "organization_id": 7, "path": "/api/x"},
    )

    assert event == {
        "event": "x",
        "exc_info": exc_info,
        "organization_id": 7,
        "path": "/api/x",
    }


@pytest.mark.parametrize(
    "text,expected",
    [
        (f"token {JWT} rejected", f"token {REDACTED} rejected"),
        (f"Authorization: Bearer {JWT}", f"Authorization: Bearer {REDACTED}"),
        (
            f"GET /api/forms/test-form/{LINK_KEY}",
            f"GET /api/forms/test-form/{REDACTED}",
        ),
        (
            f"https://lcfs.example/forms/test-form/{LINK_KEY}?x=1",
            f"https://lcfs.example/forms/test-form/{REDACTED}?x=1",
        ),
        (f"Key (email)=({EMAIL}) exists", f"Key (email)=({REDACTED}) exists"),
        ("call (250) 555-0199 or +1 250.555.0199", f"call {REDACTED} or {REDACTED}"),
    ],
)
def test_scrub_text_masks_secrets_and_pii(text, expected):
    assert logging_config.scrub_text(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "POST /api/forms/test-form/export",
        "GET /api/forms/{form_slug}/{link_key}",
        "user abc123@idir logged in",
        "2026-12-07 22:28:08.053310",
        "organization 1234567890 updated",
    ],
)
def test_scrub_text_keeps_ordinary_values(text):
    assert logging_config.scrub_text(text) == text


def test_uvicorn_access_log_masks_link_key_in_path():
    """A failed form request must not leave its link key in the access log."""
    record = logging.LogRecord(
        name="uvicorn.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=0,
        msg='%s - "%s %s HTTP/%s" %d',
        args=(
            f"{CLIENT_IP}:51234",
            "GET",
            f"/api/forms/some-form/{LINK_KEY}",
            "1.1",
            404,
        ),
        exc_info=None,
    )

    output = ANSI_ESCAPE.sub(
        "", logging_config.UvicornFormatter("%(message)s").format(record)
    )

    assert LINK_KEY not in output
    assert f"/api/forms/some-form/{REDACTED}" in output


def test_request_db_engine_hides_bound_parameters():
    """DB errors must not echo bound values such as link keys into the logs."""
    from lcfs.db.dependencies import async_engine

    assert async_engine.sync_engine.hide_parameters is True
