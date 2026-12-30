from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient
from starlette.authentication import (
    AuthCredentials,
    SimpleUser,
    UnauthenticatedUser,
)
from starlette.requests import Request

from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.user.Role import Role, RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.db.models.user.UserRole import UserRole
from lcfs.services.redis.dependency import get_redis_client
from lcfs.settings import settings
from lcfs.web.application import LazyAuthenticationBackend, get_app
from lcfs.web.core.decorators import view_handler
from lcfs.web.core.link_key_auth import anonymous_form_handler

# Host headers that are not plain host names.
MALFORMED_HOSTS = [
    "test/api/health?",
    "test/api/health#",
    "test/api/release-notes/overrides?",
    "test/api/calculator/",
]


LINK_KEY = "a" * 32


def make_request(
    path: str,
    method: str = "GET",
    host: str = None,
    headers: dict = None,
    root_path: str = "",
) -> Request:
    raw_headers = [(b"host", host.encode("latin-1"))] if host is not None else []
    raw_headers += [
        (name.encode("latin-1"), value.encode("latin-1"))
        for name, value in (headers or {}).items()
    ]
    return Request(
        {
            "type": "http",
            "method": method,
            "path": path,
            "root_path": root_path,
            "headers": raw_headers,
        }
    )


@pytest.mark.anyio
@pytest.mark.parametrize("host", MALFORMED_HOSTS)
async def test_skip_list_ignores_host_header(host):
    """The public skip-list matches the raw request path, whatever the Host."""
    backend = LazyAuthenticationBackend(app=MagicMock())
    request = make_request("/api/users/current", host=host)

    with pytest.raises(HTTPException) as exc_info:
        await backend.authenticate(request)

    assert exc_info.value.status_code == 401


@pytest.mark.anyio
async def test_skip_list_matches_whole_raw_path():
    """A path that only begins with a public path is not public."""
    backend = LazyAuthenticationBackend(app=MagicMock())
    request = make_request("/api/release-notes/overrides?x", method="PUT")

    with pytest.raises(HTTPException) as exc_info:
        await backend.authenticate(request)

    assert exc_info.value.status_code == 401


@pytest.mark.anyio
async def test_public_path_still_skips_auth_with_ordinary_host():
    backend = LazyAuthenticationBackend(app=MagicMock())
    request = make_request("/api/health", host="lowcarbonfuels.gov.bc.ca")

    credentials, user = await backend.authenticate(request)

    assert isinstance(user, UnauthenticatedUser)
    assert credentials.scopes == []


@pytest.mark.anyio
@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/api/health"),
        ("HEAD", "/api/health"),
        ("GET", "/api/calculator/compliance-periods"),
        ("GET", "/api/calculator/2025/calculate/"),
        ("GET", "/api/credit-market/public-overview"),
        ("GET", "/api/credit-market/public-report"),
        ("GET", "/api/login-bg-images/active"),
        ("GET", "/api/login-bg-images/7/stream"),
        ("GET", "/api/release-notes/overrides"),
        ("GET", "/api/feature-flags/overrides"),
        ("POST", "/api/fuel-codes/bulletins"),
        ("POST", "/api/fuel-codes/bulletins/export"),
        ("GET", f"/api/forms/a-form/{LINK_KEY}"),
        ("POST", f"/api/forms/a-form/{LINK_KEY}/export"),
    ],
)
async def test_public_routes_skip_auth_for_the_methods_they_serve(method, path):
    backend = LazyAuthenticationBackend(app=MagicMock())

    _, user = await backend.authenticate(make_request(path, method=method))

    assert isinstance(user, UnauthenticatedUser)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "method,path",
    [
        ("POST", "/api/health"),
        ("PUT", "/api/calculator/2025"),
        ("DELETE", "/api/calculator/compliance-periods"),
        ("POST", "/api/credit-market/public-report"),
        ("DELETE", "/api/login-bg-images/active"),
        ("PUT", "/api/login-bg-images/7/stream"),
        ("PUT", "/api/release-notes/overrides"),
        ("DELETE", "/api/release-notes/overrides"),
        ("PUT", "/api/feature-flags/overrides"),
        ("DELETE", "/api/feature-flags/overrides"),
        ("GET", "/api/fuel-codes/bulletins"),
        ("DELETE", "/api/fuel-codes/bulletins/export"),
        ("POST", f"/api/forms/a-form/{LINK_KEY}"),
        ("PUT", f"/api/forms/a-form/{LINK_KEY}"),
        ("GET", f"/api/forms/a-form/{LINK_KEY}/export"),
    ],
)
async def test_public_paths_need_auth_for_other_methods(method, path):
    """Only the methods a public route serves skip authentication."""
    backend = LazyAuthenticationBackend(app=MagicMock())

    with pytest.raises(HTTPException) as exc_info:
        await backend.authenticate(make_request(path, method=method))

    assert exc_info.value.status_code == 401


@pytest.mark.anyio
@pytest.mark.parametrize(
    "path", ["/api/calculatorx", "/api/calculator-admin/settings", "/api/healthz"]
)
async def test_public_paths_do_not_match_longer_names(path):
    backend = LazyAuthenticationBackend(app=MagicMock())

    with pytest.raises(HTTPException) as exc_info:
        await backend.authenticate(make_request(path))

    assert exc_info.value.status_code == 401


@pytest.mark.anyio
async def test_cors_preflight_skips_auth():
    backend = LazyAuthenticationBackend(app=MagicMock())
    request = make_request(
        "/api/users/current",
        method="OPTIONS",
        headers={
            "origin": "https://lowcarbonfuels.gov.bc.ca",
            "access-control-request-method": "GET",
        },
    )

    _, user = await backend.authenticate(request)

    assert isinstance(user, UnauthenticatedUser)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "headers",
    [{}, {"origin": "https://lowcarbonfuels.gov.bc.ca"}],
)
async def test_options_without_preflight_headers_needs_auth(headers):
    backend = LazyAuthenticationBackend(app=MagicMock())
    request = make_request("/api/users/current", method="OPTIONS", headers=headers)

    with pytest.raises(HTTPException) as exc_info:
        await backend.authenticate(request)

    assert exc_info.value.status_code == 401


@pytest.mark.anyio
async def test_skip_list_matches_the_route_path_under_a_root_path():
    """With a root path set, the skip-list sees the same path as the router."""
    backend = LazyAuthenticationBackend(app=MagicMock())

    _, user = await backend.authenticate(
        make_request("/backend/api/health", root_path="/backend")
    )
    assert isinstance(user, UnauthenticatedUser)

    with pytest.raises(HTTPException) as exc_info:
        await backend.authenticate(
            make_request("/backend/api/users/current", root_path="/backend")
        )
    assert exc_info.value.status_code == 401


def make_user_request(user) -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/test",
            "headers": [],
            "user": user,
            "auth": AuthCredentials([]),
        }
    )


def make_user_profile(*roles: RoleEnum) -> UserProfile:
    user = UserProfile(user_profile_id=1, organization_id=1)
    user.user_roles = [UserRole(role=Role(name=role)) for role in roles]
    return user


@pytest.mark.anyio
@pytest.mark.parametrize("required_roles", [["*"], [RoleEnum.GOVERNMENT]])
async def test_view_handler_rejects_unauthenticated_user(required_roles):
    """Every role list, including ["*"], requires a signed-in user profile."""
    endpoint = AsyncMock(return_value="reached")
    wrapped = view_handler(required_roles)(endpoint)

    with pytest.raises(HTTPException) as exc_info:
        await wrapped(make_user_request(UnauthenticatedUser()))

    assert exc_info.value.status_code == 401
    endpoint.assert_not_awaited()


@pytest.mark.anyio
async def test_view_handler_wildcard_admits_user_profile():
    endpoint = AsyncMock(return_value="reached")
    wrapped = view_handler(["*"])(endpoint)

    result = await wrapped(make_user_request(make_user_profile()))

    assert result == "reached"


@pytest.mark.anyio
async def test_view_handler_role_list_admits_matching_user_profile():
    endpoint = AsyncMock(return_value="reached")
    wrapped = view_handler([RoleEnum.GOVERNMENT])(endpoint)

    result = await wrapped(make_user_request(make_user_profile(RoleEnum.GOVERNMENT)))

    assert result == "reached"


@pytest.mark.anyio
async def test_form_handler_treats_only_user_profiles_as_signed_in():
    """A user object that is not a UserProfile does not count as signed in."""
    endpoint = AsyncMock(return_value="reached")
    wrapped = anonymous_form_handler(
        allow_link_key_access=False, require_authenticated_user=True
    )(endpoint)

    with pytest.raises(HTTPException) as exc_info:
        await wrapped(make_user_request(SimpleUser("someone")))

    assert exc_info.value.status_code == 401
    endpoint.assert_not_awaited()


@pytest.mark.anyio
async def test_form_handler_admits_user_profile():
    endpoint = AsyncMock(return_value="reached")
    wrapped = anonymous_form_handler(
        allow_link_key_access=False, require_authenticated_user=True
    )(endpoint)

    result = await wrapped(make_user_request(make_user_profile()))

    assert result == "reached"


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


@pytest.mark.anyio
async def test_protected_wildcard_route_requires_token(anonymous_client):
    response = await anonymous_client.get("/api/users/current")

    assert response.status_code == 401


@pytest.mark.anyio
@pytest.mark.parametrize("host", MALFORMED_HOSTS)
@pytest.mark.parametrize("path", ["/api/users/current", "/api/health"])
async def test_malformed_host_is_rejected(anonymous_client, host, path):
    response = await anonymous_client.get(path, headers={"Host": host})

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid host header"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "path",
    [
        # Public for GET; DELETE is a System Admin route.
        "/api/release-notes/overrides",
        "/api/release-notes/overrides%3Fx",
    ],
)
async def test_protected_route_behind_public_path_requires_token(
    anonymous_client, path
):
    """Anonymous callers get 401 from admin routes that share a public path."""
    response = await anonymous_client.delete(path)

    assert response.status_code == 401


@pytest.mark.anyio
async def test_public_route_still_reachable_without_token(anonymous_client):
    response = await anonymous_client.get("/api/health")

    assert response.status_code == 200
