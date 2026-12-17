import pytest
from httpx import ASGITransport, AsyncClient
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route

from lcfs.db.dependencies import get_async_db_session
from lcfs.services.redis.dependency import get_redis_client
from lcfs.settings import settings
from lcfs.web.application import get_app
from lcfs.web.core.host_check import (
    HostHeaderMiddleware,
    host_is_allowed,
    parse_allowed_hosts,
    parse_host,
)


@pytest.mark.parametrize(
    "value,expected",
    [
        ("lowcarbonfuels.gov.bc.ca", "lowcarbonfuels.gov.bc.ca"),
        ("LowCarbonFuels.gov.bc.ca", "lowcarbonfuels.gov.bc.ca"),
        ("lowcarbonfuels.gov.bc.ca.", "lowcarbonfuels.gov.bc.ca"),
        ("localhost:8000", "localhost"),
        ("10.1.2.3:8000", "10.1.2.3"),
        ("[::1]:8000", "[::1]"),
        ("lcfs_backend:8000", "lcfs_backend"),
        ("test", "test"),
    ],
)
def test_parse_host_accepts_host_names_and_addresses(value, expected):
    assert parse_host(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "test/api/health?",
        "test/api/calculator/",
        "test#",
        "a b",
        "host:99999",
        "host:0",
        "host:port",
        "host\n",
        "[zz]:8000",
        "-host",
        "user@host",
    ],
)
def test_parse_host_rejects_malformed_values(value):
    assert parse_host(value) is None


def test_parse_allowed_hosts():
    assert parse_allowed_hosts(" A.example.com, *.b.example.com ,") == (
        "a.example.com",
        "*.b.example.com",
    )
    assert parse_allowed_hosts("") == ("*",)
    assert parse_allowed_hosts("*") == ("*",)


@pytest.mark.parametrize(
    "host,allowed",
    [
        ("api.example.com", True),
        ("pr-12.b.example.com", True),
        ("b.example.com", False),
        ("api.example.com.evil.test", False),
        ("evil-b.example.com", False),
    ],
)
def test_host_is_allowed(host, allowed):
    assert host_is_allowed(host, ("api.example.com", "*.b.example.com")) is allowed


async def _ok(request):
    return PlainTextResponse("ok")


def make_client(allowed_hosts, exempt_paths=("/api/health",)) -> AsyncClient:
    app = Starlette(
        routes=[
            Route("/api/health", _ok),
            Route("/api/data", _ok, methods=["GET", "POST"]),
        ]
    )
    app.add_middleware(
        HostHeaderMiddleware, allowed_hosts=allowed_hosts, exempt_paths=exempt_paths
    )
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.mark.anyio
async def test_any_well_formed_host_passes_without_an_allow_list():
    async with make_client(("*",)) as client:
        response = await client.get("/api/data", headers={"Host": "anything.test"})

    assert response.status_code == 200


@pytest.mark.anyio
@pytest.mark.parametrize(
    "host,status",
    [
        ("api.example.com", 200),
        ("API.example.com:443", 200),
        ("pr-5.apps.example.com", 200),
        ("other.example.com", 400),
        ("10.0.0.5:8000", 400),
        ("api.example.com/x", 400),
    ],
)
async def test_allow_list_limits_hosts(host, status):
    async with make_client(("api.example.com", "*.apps.example.com")) as client:
        response = await client.post("/api/data", headers={"Host": host})

    assert response.status_code == status
    if status == 400:
        assert response.json() == {"status": 400, "detail": "Invalid host header"}


@pytest.mark.anyio
async def test_probe_path_accepts_pod_address_but_not_malformed_hosts():
    async with make_client(("api.example.com",)) as client:
        probe = await client.get("/api/health", headers={"Host": "10.0.0.5:8000"})
        probe_slash = await client.get(
            "/api/health/", headers={"Host": "10.0.0.5:8000"}, follow_redirects=False
        )
        malformed = await client.get("/api/health", headers={"Host": "10.0.0.5/x"})
        other_path = await client.get("/api/data", headers={"Host": "10.0.0.5:8000"})

    assert probe.status_code == 200
    assert probe_slash.status_code != 400
    assert malformed.status_code == 400
    assert other_path.status_code == 400


@pytest.fixture
def allow_listed_app(dbsession, dbsession_factory, fake_redis_client, monkeypatch):
    """The application built with a Host allow-list in its settings."""
    monkeypatch.setattr(settings, "allowed_hosts", "api.example.com")
    application = get_app()
    application.dependency_overrides[get_async_db_session] = lambda: dbsession
    application.dependency_overrides[get_redis_client] = lambda: fake_redis_client
    application.state.redis_client = fake_redis_client
    application.state.db_session_factory = dbsession_factory
    application.state.settings = settings
    return application


@pytest.mark.anyio
async def test_application_applies_the_configured_allow_list(allow_listed_app):
    async with AsyncClient(
        transport=ASGITransport(app=allow_listed_app), base_url="http://test"
    ) as client:
        unknown = await client.get(
            "/api/users/current", headers={"Host": "other.example.com"}
        )
        known = await client.get(
            "/api/users/current", headers={"Host": "api.example.com"}
        )
        probe = await client.get("/api/health", headers={"Host": "10.0.0.5:8000"})

    assert unknown.status_code == 400
    # A known host reaches authentication, which needs a token.
    assert known.status_code == 401
    assert probe.status_code == 200
