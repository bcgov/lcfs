"""Regression tests for LCFS-SEC-024: X-Content-Type-Options on API responses."""

import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute
from httpx import ASGITransport, AsyncClient

from lcfs.db.dependencies import get_async_db_session
from lcfs.services.redis.dependency import get_redis_client
from lcfs.settings import settings
from lcfs.web.application import get_app

pytestmark = pytest.mark.anyio


@pytest.fixture
def real_auth_app(dbsession, dbsession_factory, fake_redis_client) -> FastAPI:
    """The application with its real authentication middleware, not the mock."""
    application = get_app()
    application.dependency_overrides[get_async_db_session] = lambda: dbsession
    application.dependency_overrides[get_redis_client] = lambda: fake_redis_client
    application.state.redis_client = fake_redis_client
    application.state.db_session_factory = dbsession_factory
    application.state.settings = settings
    return application


@pytest.fixture
async def anonymous_client(real_auth_app, anyio_backend):
    async with AsyncClient(
        transport=ASGITransport(app=real_auth_app), base_url="http://test"
    ) as ac:
        yield ac


async def test_successful_response_sets_nosniff(anonymous_client):
    """A normal, successful API response carries X-Content-Type-Options."""
    response = await anonymous_client.get("/api/health")

    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"


async def test_unauthenticated_error_response_sets_nosniff(anonymous_client):
    """401 responses raised via the authentication middleware still get the header."""
    response = await anonymous_client.get("/api/users/current")

    assert response.status_code == 401
    assert response.headers["X-Content-Type-Options"] == "nosniff"


async def test_oversized_body_response_sets_nosniff(anonymous_client, monkeypatch):
    """The 413 sent by the body limit middleware itself gets the header."""
    monkeypatch.setattr(settings, "max_request_body_bytes", 10)

    response = await anonymous_client.post("/api/health", content=b"x" * 11)

    assert response.status_code == 413
    assert response.headers["X-Content-Type-Options"] == "nosniff"


async def test_rejected_host_response_sets_nosniff(anonymous_client):
    """The 400 sent by the host check itself gets the header."""
    response = await anonymous_client.get(
        "/api/health", headers={"Host": "not a host/x"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid host header"
    assert response.headers["X-Content-Type-Options"] == "nosniff"


async def test_uncaught_exception_response_sets_nosniff(real_auth_app):
    """The 500 for an uncaught exception, sent outside the middleware, gets it."""

    async def fail():
        raise RuntimeError("unexpected")

    # A public path, so the request gets past authentication to the endpoint.
    real_auth_app.router.routes.insert(
        0, APIRoute("/api/calculator/fail", fail, methods=["GET"])
    )

    async with AsyncClient(
        # The test transport re-raises app errors unless told not to.
        transport=ASGITransport(app=real_auth_app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/calculator/fail")

    assert response.status_code == 500
    assert response.json()["detail"] == "Internal Server Error"
    assert response.headers.get_list("X-Content-Type-Options") == ["nosniff"]
