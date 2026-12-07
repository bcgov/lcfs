from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI, status
from fastapi_cache import FastAPICache
from httpx import AsyncClient

from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.organizations.schema import OrganizationSummaryResponseSchema
from lcfs.web.api.organizations.services import OrganizationsService
from lcfs.web.api.organizations.views import ORGANIZATION_NAMES_CACHE_SECONDS

GET_NAMES = (
    "lcfs.web.api.organizations.services.OrganizationsService.get_organization_names"
)
NAMES_URLS = ["/api/organizations/names/", "/api/organizations/names/all"]


def _org(name):
    return OrganizationSummaryResponseSchema(
        organization_id=1, name=name, total_balance=500, reserved_balance=10
    )


@pytest.fixture(autouse=True)
async def cache_redis(fastapi_app: FastAPI):
    redis = FastAPICache.get_backend().redis
    await redis.flushall()
    return redis


@pytest.fixture
def get_names():
    with patch(GET_NAMES, new_callable=AsyncMock) as mock:
        mock.return_value = [_org("Org A")]
        yield mock


@pytest.fixture
def stable_service_repr():
    with patch.object(OrganizationsService, "__repr__", lambda self: "service"):
        yield


@pytest.fixture
def switch_user(fastapi_app: FastAPI, set_mock_user):
    def _switch(*roles):
        fastapi_app.middleware_stack = None
        set_mock_user(fastapi_app, list(roles))

    return _switch


@pytest.mark.anyio
@pytest.mark.parametrize("url", NAMES_URLS)
async def test_repeated_government_requests_are_served_from_cache(
    client: AsyncClient, switch_user, get_names, url
):
    switch_user(RoleEnum.GOVERNMENT, RoleEnum.ANALYST)

    first = await client.get(url)
    second = await client.get(url)

    assert first.status_code == second.status_code == status.HTTP_200_OK
    assert first.json() == second.json()
    assert second.json()[0]["totalBalance"] == 500
    assert get_names.await_count == 1


@pytest.mark.anyio
@pytest.mark.parametrize("url", NAMES_URLS)
@pytest.mark.parametrize("role", [RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT])
async def test_role_check_runs_before_cache_hit(
    client: AsyncClient,
    switch_user,
    get_names,
    stable_service_repr,
    url,
    role,
):
    switch_user(RoleEnum.GOVERNMENT, RoleEnum.ANALYST)
    assert (await client.get(url)).status_code == status.HTTP_200_OK

    switch_user(role)
    response = await client.get(url)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert "totalBalance" not in response.text
    assert get_names.await_count == 1


@pytest.mark.anyio
async def test_cache_is_not_shared_between_different_requests(
    client: AsyncClient, switch_user, get_names
):
    get_names.side_effect = lambda order_by, statuses, org_filter, org_filters: [
        _org(f"{org_filter}|{statuses}|{org_filters}")
    ]
    switch_user(RoleEnum.GOVERNMENT, RoleEnum.ANALYST)

    urls = [
        "/api/organizations/names/",
        "/api/organizations/names/all",
        "/api/organizations/names/?statuses=Registered",
        "/api/organizations/names/?statuses=Unregistered",
        "/api/organizations/names/?name=Acme",
        "/api/organizations/names/?name=Other",
    ]
    names = [(await client.get(url)).json()[0]["name"] for url in urls]

    assert len(set(names)) == len(urls)
    assert get_names.await_count == len(urls)


@pytest.mark.anyio
async def test_status_order_does_not_change_the_cache_key(
    client: AsyncClient, switch_user, get_names
):
    switch_user(RoleEnum.GOVERNMENT, RoleEnum.ANALYST)
    base = "/api/organizations/names/"

    await client.get(f"{base}?statuses=Registered&statuses=Suspended")
    await client.get(f"{base}?statuses=Suspended&statuses=Registered")

    assert get_names.await_count == 1


@pytest.mark.anyio
async def test_cache_entry_expires_after_configured_ttl(
    client: AsyncClient, cache_redis, switch_user, get_names
):
    switch_user(RoleEnum.GOVERNMENT, RoleEnum.ANALYST)
    await client.get("/api/organizations/names/")

    keys = [key async for key in cache_redis.scan_iter("lcfs:*")]
    assert len(keys) == 1
    ttl = await cache_redis.ttl(keys[0])
    assert 1 < ttl <= ORGANIZATION_NAMES_CACHE_SECONDS
