"""LCFS-SEC-042 regression: request bodies over the configured limit must be
rejected before they are buffered or spooled to disk."""

from io import BytesIO
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from lcfs.db.models.user.Role import RoleEnum
from lcfs.settings import settings
from lcfs.web.api.login_bg_image.services import LoginBgImageService
from lcfs.web.application import (
    ContextMiddleware,
    RequestBodyLimitMiddleware,
    get_app,
)

LIMIT = 1024


@pytest.fixture
def small_body_limit(monkeypatch):
    monkeypatch.setattr(settings, "max_request_body_bytes", LIMIT)


def _http_scope(headers):
    return {
        "type": "http",
        "method": "POST",
        "path": "/upload",
        "headers": [(k.encode(), v.encode()) for k, v in headers.items()],
    }


async def _run(scope, chunks):
    """Drive the middleware around an app that reads the whole body."""
    state = {"receive_calls": 0, "body_seen": 0, "app_called": False}
    sent = []
    pending = list(chunks)

    async def receive():
        state["receive_calls"] += 1
        body = pending.pop(0) if pending else b""
        return {"type": "http.request", "body": body, "more_body": bool(pending)}

    async def send(message):
        sent.append(message)

    async def app(scope, receive, send):
        state["app_called"] = True
        more = True
        while more:
            message = await receive()
            state["body_seen"] += len(message.get("body", b""))
            more = message.get("more_body", False)
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    await RequestBodyLimitMiddleware(app)(scope, receive, send)
    status = next(m["status"] for m in sent if m["type"] == "http.response.start")
    return status, state


@pytest.mark.anyio
async def test_declared_oversized_body_is_rejected_without_reading(small_body_limit):
    status, state = await _run(
        _http_scope({"content-length": str(LIMIT + 1)}), [b"x" * (LIMIT + 1)]
    )

    assert status == 413
    assert state["app_called"] is False
    assert state["receive_calls"] == 0


@pytest.mark.anyio
async def test_chunked_oversized_body_is_cut_off_at_the_limit(small_body_limit):
    chunks = [b"x" * 512] * 10  # 5120 bytes, no Content-Length

    status, state = await _run(_http_scope({}), chunks)

    assert status == 413
    # The third chunk crosses the limit; nothing after it is read.
    assert state["receive_calls"] == 3
    assert state["body_seen"] <= LIMIT


@pytest.mark.anyio
async def test_body_at_the_limit_is_accepted(small_body_limit):
    status, state = await _run(
        _http_scope({"content-length": str(LIMIT)}), [b"x" * LIMIT]
    )

    assert status == 200
    assert state["body_seen"] == LIMIT


def test_app_installs_body_limit_outside_the_other_middleware():
    # Starlette keeps the outermost middleware first in user_middleware.
    # Only the metrics middleware, which never reads the body, sits outside it.
    classes = [m.cls for m in get_app().user_middleware]
    assert classes.index(RequestBodyLimitMiddleware) < classes.index(ContextMiddleware)


@pytest.fixture
def upload_service(fastapi_app: FastAPI, set_mock_user):
    # set_mock_user rebuilds the middleware stack, so put the limit back on
    # the outside, where get_app() installs it.
    set_mock_user(fastapi_app, [RoleEnum.SYSTEM_ADMIN])
    fastapi_app.add_middleware(RequestBodyLimitMiddleware)
    mock_login_bg_image_service = MagicMock(spec=LoginBgImageService)
    mock_login_bg_image_service.upload = AsyncMock(
        side_effect=AssertionError("upload must not be reached")
    )
    fastapi_app.dependency_overrides[LoginBgImageService] = (
        lambda: mock_login_bg_image_service
    )
    return mock_login_bg_image_service


@pytest.mark.anyio
async def test_oversized_upload_returns_413_before_reaching_the_endpoint(
    client: AsyncClient, fastapi_app: FastAPI, small_body_limit, upload_service
):
    response = await client.post(
        fastapi_app.url_path_for("upload_image"),
        files={"file": ("big.jpg", BytesIO(b"x" * (LIMIT * 4)), "image/jpeg")},
        data={"display_name": "Too big"},
    )

    assert response.status_code == 413
    assert "maximum allowed size" in response.json()["detail"]
    upload_service.upload.assert_not_called()


@pytest.mark.anyio
async def test_oversized_chunked_upload_returns_413(
    client: AsyncClient, fastapi_app: FastAPI, small_body_limit, upload_service
):
    boundary = "x-test-boundary"

    async def body():
        yield (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="display_name"\r\n\r\n'
            "Too big\r\n"
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="big.jpg"\r\n'
            "Content-Type: image/jpeg\r\n\r\n"
        ).encode()
        for _ in range(8):
            yield b"x" * 512
        yield f"\r\n--{boundary}--\r\n".encode()

    response = await client.post(
        fastapi_app.url_path_for("upload_image"),
        content=body(),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )

    assert response.status_code == 413
    upload_service.upload.assert_not_called()
