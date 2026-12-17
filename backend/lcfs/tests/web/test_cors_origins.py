from unittest.mock import MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from lcfs.settings import settings
from lcfs.web.application import get_app

# PR previews run their backend as dev; per-environment origins are covered
# in test_cors.py.
ALLOWED_ORIGINS = [
    # Helm PR previews (pr-build.yaml)
    "https://lcfs-dev-3006.apps.silver.devops.gov.bc.ca",
    # Quickstart PR previews (pr-open.yml)
    "https://lcfs-pr-5642.apps.silver.devops.gov.bc.ca",
]

DISALLOWED_ORIGINS = [
    "https://lcfs-pr-abc.apps.silver.devops.gov.bc.ca",
    "https://lcfs-qa-12.apps.silver.devops.gov.bc.ca",
    "https://evil-lcfs-pr-12.apps.silver.devops.gov.bc.ca",
    "https://lcfs-pr-12.apps.silver.devops.gov.bc.ca.example.com",
    "http://lcfs-pr-12.apps.silver.devops.gov.bc.ca",
    "https://example.com",
]


@pytest.fixture
async def cors_client(anyio_backend, monkeypatch):
    monkeypatch.setattr(settings, "environment", "dev")
    application = get_app()
    # Only the 401 path reaches the auth backend, which reads these but
    # rejects a request with no Authorization header before using them.
    application.state.redis_client = MagicMock()
    application.state.db_session_factory = MagicMock()
    application.state.settings = settings
    async with AsyncClient(
        transport=ASGITransport(app=application), base_url="http://test"
    ) as client:
        yield client


async def preflight(client, origin):
    return await client.options(
        "/api/users/current",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )


@pytest.mark.anyio
@pytest.mark.parametrize("origin", ALLOWED_ORIGINS)
async def test_preflight_allows_known_origins(cors_client, origin):
    response = await preflight(cors_client, origin)

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


@pytest.mark.anyio
@pytest.mark.parametrize("origin", DISALLOWED_ORIGINS)
async def test_preflight_rejects_other_origins(cors_client, origin):
    response = await preflight(cors_client, origin)

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


@pytest.mark.anyio
@pytest.mark.parametrize("origin", ALLOWED_ORIGINS)
async def test_auth_error_carries_cors_header_for_known_origins(cors_client, origin):
    """A 401 raised in middleware must stay readable by the frontend."""
    response = await cors_client.get("/api/users/current", headers={"Origin": origin})

    assert response.status_code == 401
    assert response.headers["access-control-allow-origin"] == origin


@pytest.mark.anyio
@pytest.mark.parametrize("origin", DISALLOWED_ORIGINS)
async def test_auth_error_omits_cors_header_for_other_origins(cors_client, origin):
    response = await cors_client.get("/api/users/current", headers={"Origin": origin})

    assert response.status_code == 401
    assert "access-control-allow-origin" not in response.headers
