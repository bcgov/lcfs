from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI, HTTPException
from httpx import AsyncClient
from starlette.authentication import UnauthenticatedUser
from starlette.requests import Request

from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.feature_flag.schema import (
    FeatureFlagChange,
    FeatureFlagHistoryEntrySchema,
    FeatureFlagOverrideDetailSchema,
    FeatureFlagOverrideSchema,
    ManagedFeatureFlag,
)
from lcfs.web.api.feature_flag.services import FeatureFlagService
from lcfs.web.application import LazyAuthenticationBackend

UNAUTHORIZED_ROLES = [role for role in RoleEnum if role is not RoleEnum.SYSTEM_ADMIN]


def use_service(fastapi_app: FastAPI, service):
    fastapi_app.dependency_overrides[FeatureFlagService] = lambda: service


def make_request(path: str, method: str = "GET") -> Request:
    return Request({"type": "http", "method": method, "path": path, "headers": []})


# GET /feature-flags/overrides (public)


@pytest.mark.anyio
async def test_get_overrides_without_authentication(
    client: AsyncClient, fastapi_app: FastAPI, mock_feature_flag_service
):
    mock_feature_flag_service.get_overrides = AsyncMock(
        return_value=[FeatureFlagOverrideSchema(name="ciApplications", enabled=True)]
    )
    use_service(fastapi_app, mock_feature_flag_service)

    response = await client.get(fastapi_app.url_path_for("get_feature_flag_overrides"))

    assert response.status_code == 200
    # Only the value: who changed a flag is not public
    assert response.json() == [{"name": "ciApplications", "enabled": True}]


@pytest.mark.anyio
@pytest.mark.parametrize(
    "path", ["/api/feature-flags/overrides", "/api/feature-flags/overrides/"]
)
async def test_overrides_endpoint_bypasses_authentication(path):
    backend = LazyAuthenticationBackend(app=MagicMock())

    credentials, user = await backend.authenticate(make_request(path))

    assert isinstance(user, UnauthenticatedUser)
    assert credentials.scopes == []


@pytest.mark.anyio
@pytest.mark.parametrize("method", ["PUT", "DELETE"])
async def test_changing_a_flag_requires_authentication(method):
    backend = LazyAuthenticationBackend(app=MagicMock())

    with pytest.raises(HTTPException) as exc_info:
        await backend.authenticate(
            make_request("/api/feature-flags/ciApplications", method=method)
        )

    assert exc_info.value.status_code == 401


# GET /feature-flags (System Admin only)


@pytest.mark.anyio
async def test_get_override_details_for_system_admin(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_feature_flag_service,
):
    set_mock_user(fastapi_app, [RoleEnum.SYSTEM_ADMIN])
    mock_feature_flag_service.get_override_details = AsyncMock(
        return_value=[
            FeatureFlagOverrideDetailSchema(
                name="lcjfip",
                enabled=True,
                changed_by="Sys Admin",
                changed_at=datetime(2026, 12, 16, 18, tzinfo=timezone.utc),
            )
        ]
    )
    use_service(fastapi_app, mock_feature_flag_service)

    url = fastapi_app.url_path_for("get_feature_flag_override_details")
    response = await client.get(url)

    assert response.status_code == 200
    assert response.json() == [
        {
            "name": "lcjfip",
            "enabled": True,
            "changedBy": "Sys Admin",
            "changedAt": "2026-12-16T18:00:00Z",
        }
    ]


@pytest.mark.anyio
async def test_override_details_require_authentication():
    backend = LazyAuthenticationBackend(app=MagicMock())

    with pytest.raises(HTTPException) as exc_info:
        await backend.authenticate(make_request("/api/feature-flags"))

    assert exc_info.value.status_code == 401


@pytest.mark.anyio
@pytest.mark.parametrize("role", UNAUTHORIZED_ROLES)
async def test_override_details_forbidden_for_other_roles(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_feature_flag_service,
    role,
):
    set_mock_user(fastapi_app, [role])
    use_service(fastapi_app, mock_feature_flag_service)

    url = fastapi_app.url_path_for("get_feature_flag_override_details")
    response = await client.get(url)

    assert response.status_code == 403
    mock_feature_flag_service.get_override_details.assert_not_called()


# PUT /feature-flags/{flag} (System Admin only)


@pytest.mark.anyio
@pytest.mark.parametrize("enabled", [True, False])
async def test_update_flag_for_system_admin(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_feature_flag_service,
    enabled,
):
    set_mock_user(fastapi_app, [RoleEnum.SYSTEM_ADMIN])
    mock_feature_flag_service.set_flag = AsyncMock(
        return_value=FeatureFlagOverrideSchema(name="ciApplications", enabled=enabled)
    )
    use_service(fastapi_app, mock_feature_flag_service)

    url = fastapi_app.url_path_for("update_feature_flag", flag="ciApplications")
    response = await client.put(url, json={"enabled": enabled})

    assert response.status_code == 200
    assert response.json()["enabled"] is enabled
    mock_feature_flag_service.set_flag.assert_called_once_with(
        ManagedFeatureFlag.CI_APPLICATIONS, enabled
    )


@pytest.mark.anyio
@pytest.mark.parametrize("role", UNAUTHORIZED_ROLES)
async def test_update_flag_forbidden_for_other_roles(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_feature_flag_service,
    role,
):
    set_mock_user(fastapi_app, [role])
    use_service(fastapi_app, mock_feature_flag_service)

    url = fastapi_app.url_path_for("update_feature_flag", flag="ciApplications")
    response = await client.put(url, json={"enabled": True})

    assert response.status_code == 403
    mock_feature_flag_service.set_flag.assert_not_called()


@pytest.mark.anyio
@pytest.mark.parametrize("flag", ["unknownFlag", "macroEnabledUploads"])
async def test_update_rejects_unmanaged_flag(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_feature_flag_service,
    flag,
):
    set_mock_user(fastapi_app, [RoleEnum.SYSTEM_ADMIN])
    use_service(fastapi_app, mock_feature_flag_service)

    response = await client.put(f"/api/feature-flags/{flag}", json={"enabled": True})

    assert response.status_code == 422
    mock_feature_flag_service.set_flag.assert_not_called()


@pytest.mark.anyio
@pytest.mark.parametrize("body", [{"enabled": "yes"}, {"enabled": 1}, {}])
async def test_update_rejects_non_boolean_value(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_feature_flag_service,
    body,
):
    set_mock_user(fastapi_app, [RoleEnum.SYSTEM_ADMIN])
    use_service(fastapi_app, mock_feature_flag_service)

    url = fastapi_app.url_path_for("update_feature_flag", flag="ciApplications")
    response = await client.put(url, json=body)

    assert response.status_code == 422
    mock_feature_flag_service.set_flag.assert_not_called()


# DELETE /feature-flags/{flag} (System Admin only)


@pytest.mark.anyio
async def test_reset_flag_for_system_admin(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_feature_flag_service,
):
    set_mock_user(fastapi_app, [RoleEnum.SYSTEM_ADMIN])
    mock_feature_flag_service.reset_flag = AsyncMock(return_value=True)
    use_service(fastapi_app, mock_feature_flag_service)

    url = fastapi_app.url_path_for("reset_feature_flag", flag="lcjfip")
    response = await client.delete(url)

    assert response.status_code == 204
    mock_feature_flag_service.reset_flag.assert_called_once_with(
        ManagedFeatureFlag.LCJFIP
    )


@pytest.mark.anyio
@pytest.mark.parametrize("role", UNAUTHORIZED_ROLES)
async def test_reset_flag_forbidden_for_other_roles(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_feature_flag_service,
    role,
):
    set_mock_user(fastapi_app, [role])
    use_service(fastapi_app, mock_feature_flag_service)

    url = fastapi_app.url_path_for("reset_feature_flag", flag="lcjfip")
    response = await client.delete(url)

    assert response.status_code == 403
    mock_feature_flag_service.reset_flag.assert_not_called()


# GET /feature-flags/{flag}/history (System Admin only)


@pytest.mark.anyio
async def test_get_history_for_system_admin(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_feature_flag_service,
):
    set_mock_user(fastapi_app, [RoleEnum.SYSTEM_ADMIN])
    mock_feature_flag_service.get_history = AsyncMock(
        return_value=[
            FeatureFlagHistoryEntrySchema(
                change=FeatureFlagChange.TURNED_ON,
                changed_by="sys_admin",
                changed_at=datetime(2026, 12, 16, 18, tzinfo=timezone.utc),
            )
        ]
    )
    use_service(fastapi_app, mock_feature_flag_service)

    url = fastapi_app.url_path_for("get_feature_flag_history", flag="lcjfip")
    response = await client.get(url)

    assert response.status_code == 200
    assert response.json() == [
        {
            "change": "turned_on",
            "changedBy": "sys_admin",
            "changedAt": "2026-12-16T18:00:00Z",
        }
    ]
    mock_feature_flag_service.get_history.assert_called_once_with(
        ManagedFeatureFlag.LCJFIP
    )


@pytest.mark.anyio
async def test_history_requires_authentication():
    backend = LazyAuthenticationBackend(app=MagicMock())

    with pytest.raises(HTTPException) as exc_info:
        await backend.authenticate(make_request("/api/feature-flags/lcjfip/history"))

    assert exc_info.value.status_code == 401


@pytest.mark.anyio
@pytest.mark.parametrize("role", UNAUTHORIZED_ROLES)
async def test_get_history_forbidden_for_other_roles(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_feature_flag_service,
    role,
):
    set_mock_user(fastapi_app, [role])
    use_service(fastapi_app, mock_feature_flag_service)

    url = fastapi_app.url_path_for("get_feature_flag_history", flag="lcjfip")
    response = await client.get(url)

    assert response.status_code == 403
    mock_feature_flag_service.get_history.assert_not_called()


@pytest.mark.anyio
async def test_get_history_rejects_unmanaged_flag(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_feature_flag_service,
):
    set_mock_user(fastapi_app, [RoleEnum.SYSTEM_ADMIN])
    use_service(fastapi_app, mock_feature_flag_service)

    response = await client.get("/api/feature-flags/unknownFlag/history")

    assert response.status_code == 422
    mock_feature_flag_service.get_history.assert_not_called()
