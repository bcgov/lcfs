from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from lcfs.settings import settings
from lcfs.web.application import get_app

PROD = [
    "https://lcfs-prod.apps.silver.devops.gov.bc.ca",
    "https://lcfs.apps.silver.devops.gov.bc.ca",
    "https://lowcarbonfuels.gov.bc.ca",
]
TEST = ["https://lcfs-test.apps.silver.devops.gov.bc.ca"]
DEV = [
    "http://localhost",
    "http://localhost:3000",
    "https://lcfs-dev.apps.silver.devops.gov.bc.ca",
    "https://lcfs-dev-3006.apps.silver.devops.gov.bc.ca",
    "https://lcfs-pr-5642.apps.silver.devops.gov.bc.ca",
]
OTHER = [
    "https://evil.example.com",
    "https://lcfs-dev-3006.apps.silver.devops.gov.bc.ca.evil.example.com",
]
ALL_ORIGINS = PROD + TEST + DEV + OTHER


@pytest.fixture
def client_for(monkeypatch):
    monkeypatch.delenv("LCFS_FRONTEND_PUBLISHED_PORT", raising=False)

    def build(environment):
        monkeypatch.setattr(settings, "environment", environment)
        app = get_app()
        app.state.redis_client = AsyncMock()
        app.state.db_session_factory = MagicMock()
        app.state.settings = settings
        return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")

    return build


@pytest.mark.anyio
@pytest.mark.parametrize(
    "environment,allowed",
    [
        pytest.param("prod", PROD, id="prod"),
        pytest.param("test", TEST, id="test"),
        # The TEST deployment runs with APP_ENVIRONMENT=staging.
        pytest.param("staging", TEST, id="staging"),
        pytest.param("dev", DEV, id="dev"),
        # Unknown or unset environments fall back to the production origins.
        pytest.param("qa", PROD, id="unknown"),
        pytest.param("", PROD, id="unset"),
    ],
)
async def test_cors_allows_only_environment_origins(client_for, environment, allowed):
    async with client_for(environment) as client:
        for origin in ALL_ORIGINS:
            preflight = await client.options(
                "/api/health",
                headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
            )
            # Auth failures are answered by MiddlewareExceptionWrapper, which
            # adds its own CORS header, rather than by CORSMiddleware.
            auth_error = await client.get(
                "/api/users/current", headers={"Origin": origin}
            )

            assert auth_error.status_code == 401, origin
            if origin in allowed:
                assert preflight.status_code == 200, origin
                assert preflight.headers["access-control-allow-origin"] == origin
                assert preflight.headers["access-control-allow-credentials"] == "true"
                assert auth_error.headers["access-control-allow-origin"] == origin
            else:
                assert preflight.status_code == 400, origin
                assert "access-control-allow-origin" not in preflight.headers, origin
                assert "access-control-allow-origin" not in auth_error.headers, origin


@pytest.mark.anyio
async def test_dev_allows_the_published_frontend_port(client_for, monkeypatch):
    monkeypatch.setenv("LCFS_FRONTEND_PUBLISHED_PORT", "3100")

    async with client_for("dev") as client:
        response = await client.options(
            "/api/health",
            headers={
                "Origin": "http://localhost:3100",
                "Access-Control-Request-Method": "GET",
            },
        )

    assert response.headers["access-control-allow-origin"] == "http://localhost:3100"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "environment,allowed",
    [("prod", PROD), ("staging", TEST), ("dev", DEV)],
    ids=["prod", "staging", "dev"],
)
async def test_oversized_body_error_allows_only_environment_origins(
    client_for, monkeypatch, environment, allowed
):
    """The 413 is sent outside CORSMiddleware, so it adds its own CORS header."""
    monkeypatch.setattr(settings, "max_request_body_bytes", 10)

    async with client_for(environment) as client:
        for origin in ALL_ORIGINS:
            response = await client.post(
                "/api/health", content=b"x" * 11, headers={"Origin": origin}
            )

            assert response.status_code == 413, origin
            assert response.headers.get("access-control-allow-origin") == (
                origin if origin in allowed else None
            ), origin
