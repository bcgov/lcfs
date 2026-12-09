import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient
from fastapi import status

from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.charging_equipment.schema import (
    ChargingEquipmentListSchema,
    ChargingEquipmentBaseSchema,
    BulkActionResponseSchema,
)
from lcfs.web.api.charging_equipment.services import ChargingEquipmentServices


@pytest.mark.anyio
async def test_get_charging_equipment_list_success(
    client: AsyncClient,
    fastapi_app,
    set_mock_user,
    valid_charging_equipment_base_schema,
):
    """Test GET /charging-equipment/list endpoint successfully."""
    # Mock BCeID user with Compliance Reporting access
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    # Mock service response
    mock_list_schema = {
        "items": [
            {
                "charging_equipment_id": 1,
                "charging_site_id": 1,
                "status": "Draft",
                "site_name": "Test Charging Site",
                "registration_number": "TEST1-001",
                "version": 1,
                "allocating_organization_name": "Test Organization",
                "serial_number": "ABC123456",
                "manufacturer": "Tesla",
                "model": "Supercharger V3",
                "latitude": 49.7749,
                "longitude": -123.4194,
                "level_of_equipment_name": "Level 2",
                "created_date": "2024-01-01T00:00:00Z",
                "updated_date": "2024-01-02T00:00:00Z",
            }
        ],
        "pagination": {
            "total": 1,
            "page": 1,
            "total_pages": 1,
            "size": 10,
        },
    }

    # Mock the service dependency
    mock_service = AsyncMock()
    mock_service.get_charging_equipment_list.return_value = mock_list_schema

    # Override the dependency
    fastapi_app.dependency_overrides[ChargingEquipmentServices] = lambda: mock_service

    try:
        # Make request
        response = await client.post(
            "/api/charging-equipment/list",
            json={"page": 1, "size": 10, "sort_orders": []},
        )

        # Verify response
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["pagination"]["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["chargingEquipmentId"] == 1
    finally:
        # Clean up the dependency override
        fastapi_app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_get_charging_equipment_by_id_success(
    client: AsyncClient,
    fastapi_app,
    set_mock_user,
    valid_charging_equipment_base_schema,
):
    """Test GET /charging-equipment/{id} endpoint successfully."""
    # Mock BCeID user with Compliance Reporting access
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    # Mock the service dependency
    mock_service = AsyncMock()
    mock_service.get_charging_equipment_by_id.return_value = (
        valid_charging_equipment_base_schema
    )

    # Override the dependency
    fastapi_app.dependency_overrides[ChargingEquipmentServices] = lambda: mock_service

    try:
        # Make request
        response = await client.get("/api/charging-equipment/1")

        # Verify response
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["chargingEquipmentId"] == 1
        assert data["serialNumber"] == "ABC123456"
    finally:
        # Clean up the dependency override
        fastapi_app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_create_charging_equipment_success(
    client: AsyncClient,
    fastapi_app,
    set_mock_user,
    valid_charging_equipment_base_schema,
    valid_charging_equipment_create_schema,
):
    """Test POST /charging-equipment/ endpoint successfully."""
    # Mock BCeID user with Compliance Reporting access
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    # Mock the service dependency
    mock_service = AsyncMock()
    mock_service.create_charging_equipment.return_value = (
        valid_charging_equipment_base_schema
    )

    # Override the dependency
    fastapi_app.dependency_overrides[ChargingEquipmentServices] = lambda: mock_service

    try:
        # Make request
        response = await client.post(
            "/api/charging-equipment/",
            json=valid_charging_equipment_create_schema.model_dump(),
        )

        # Verify response
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["chargingEquipmentId"] == 1
        assert data["serialNumber"] == "ABC123456"
    finally:
        # Clean up the dependency override
        fastapi_app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_update_charging_equipment_success(
    client: AsyncClient,
    fastapi_app,
    set_mock_user,
    valid_charging_equipment_base_schema,
    valid_charging_equipment_update_schema,
):
    """Test PUT /charging-equipment/{id} endpoint successfully."""
    # Mock BCeID user with Compliance Reporting access
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    # Mock the service dependency
    mock_service = AsyncMock()
    mock_service.update_charging_equipment.return_value = (
        valid_charging_equipment_base_schema
    )

    # Override the dependency
    fastapi_app.dependency_overrides[ChargingEquipmentServices] = lambda: mock_service

    try:
        # Make request
        response = await client.put(
            "/api/charging-equipment/1",
            json=valid_charging_equipment_update_schema.model_dump(exclude_unset=True),
        )

        # Verify response
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["chargingEquipmentId"] == 1
    finally:
        # Clean up the dependency override
        fastapi_app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_delete_charging_equipment_success(
    client: AsyncClient, fastapi_app, set_mock_user
):
    """Test DELETE /charging-equipment/{id} endpoint successfully."""
    # Mock BCeID user with Compliance Reporting access
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    # Mock the service dependency
    mock_service = AsyncMock()
    mock_service.delete_charging_equipment.return_value = True

    # Override the dependency
    fastapi_app.dependency_overrides[ChargingEquipmentServices] = lambda: mock_service

    try:
        # Make request
        response = await client.delete("/api/charging-equipment/1")

        # Verify response
        assert response.status_code == status.HTTP_204_NO_CONTENT
    finally:
        # Clean up the dependency override
        fastapi_app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_bulk_submit_equipment_success(
    client: AsyncClient, fastapi_app, set_mock_user
):
    """Test POST /charging-equipment/bulk/submit endpoint successfully."""
    # Mock BCeID user with Compliance Reporting access
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    mock_response = BulkActionResponseSchema(
        success=True,
        message="Successfully submitted 2 equipment",
        affected_count=2,
        errors=[],
    )

    # Mock the service dependency
    mock_service = AsyncMock()
    mock_service.bulk_submit_equipment.return_value = mock_response

    # Override the dependency
    fastapi_app.dependency_overrides[ChargingEquipmentServices] = lambda: mock_service

    try:
        # Make request
        response = await client.post(
            "/api/charging-equipment/bulk/submit",
            json={"charging_equipment_ids": [1, 2]},
        )

        # Verify response
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert data["affectedCount"] == 2
    finally:
        # Clean up the dependency override
        fastapi_app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_bulk_decommission_equipment_success(
    client: AsyncClient, fastapi_app, set_mock_user
):
    """Test POST /charging-equipment/bulk/decommission endpoint successfully."""
    # Mock BCeID user with Compliance Reporting access
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    mock_response = BulkActionResponseSchema(
        success=True,
        message="Successfully decommissioned 1 equipment",
        affected_count=1,
        errors=[],
    )

    # Mock the service dependency
    mock_service = AsyncMock()
    mock_service.bulk_decommission_equipment.return_value = mock_response

    # Override the dependency
    fastapi_app.dependency_overrides[ChargingEquipmentServices] = lambda: mock_service

    try:
        # Make request
        response = await client.post(
            "/api/charging-equipment/bulk/decommission",
            json={"charging_equipment_ids": [1]},
        )

        # Verify response
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert data["affectedCount"] == 1
    finally:
        # Clean up the dependency override
        fastapi_app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_get_equipment_statuses_success(
    client: AsyncClient, fastapi_app, set_mock_user
):
    """Test GET /charging-equipment/statuses/list endpoint successfully."""
    # Mock BCeID user with Compliance Reporting access
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    mock_statuses = [
        {"status_id": 1, "status": "Draft"},
        {"status_id": 2, "status": "Submitted"},
    ]

    # Mock the service dependency
    mock_service = AsyncMock()
    mock_service.get_equipment_statuses.return_value = mock_statuses

    # Override the dependency
    fastapi_app.dependency_overrides[ChargingEquipmentServices] = lambda: mock_service

    try:
        # Make request
        response = await client.get("/api/charging-equipment/statuses/list")

        # Verify response
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) == 2
        assert data[0]["status"] == "Draft"
    finally:
        # Clean up the dependency override
        fastapi_app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_get_levels_of_equipment_success(
    client: AsyncClient, fastapi_app, set_mock_user
):
    """Test GET /charging-equipment/levels/list endpoint successfully."""
    # Mock BCeID user with Compliance Reporting access
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    mock_levels = [
        {"level_of_equipment_id": 1, "name": "Level 1", "description": "Fast charging"},
        {
            "level_of_equipment_id": 2,
            "name": "Level 2",
            "description": "Standard charging",
        },
    ]

    # Mock the service dependency
    mock_service = AsyncMock()
    mock_service.get_levels_of_equipment.return_value = mock_levels

    # Override the dependency
    fastapi_app.dependency_overrides[ChargingEquipmentServices] = lambda: mock_service

    try:
        # Make request
        response = await client.get("/api/charging-equipment/levels/list")

        # Verify response
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) == 2
        assert data[0]["name"] == "Level 1"
    finally:
        # Clean up the dependency override
        fastapi_app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_get_end_use_types_success(
    client: AsyncClient, fastapi_app, set_mock_user
):
    """Test GET /charging-equipment/end-use-types/list endpoint successfully."""
    # Mock BCeID user with Compliance Reporting access
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    mock_end_use_types = [
        {"end_use_type_id": 1, "type": "Commercial", "sub_type": "Fleet"},
        {"end_use_type_id": 2, "type": "Residential", "sub_type": "Private"},
    ]

    # Mock the service dependency
    mock_service = AsyncMock()
    mock_service.get_end_use_types.return_value = mock_end_use_types

    # Override the dependency
    fastapi_app.dependency_overrides[ChargingEquipmentServices] = lambda: mock_service

    try:
        # Make request
        response = await client.get("/api/charging-equipment/end-use-types/list")

        # Verify response
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) == 2
        assert data[0]["type"] == "Commercial"
    finally:
        # Clean up the dependency override
        fastapi_app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_unauthorized_access_government_role(
    client: AsyncClient, fastapi_app, set_mock_user
):
    """Test that only authorized roles can access supplier-only endpoints."""
    # Mock user with government role (should fail for supplier-only endpoints)
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT])

    # Test create endpoint (supplier only)
    response = await client.post(
        "/api/charging-equipment/",
        json={
            "charging_site_id": 1,
            "serial_number": "TEST123",
            "manufacturer": "Tesla",
            "level_of_equipment_id": 1,
        },
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN

    # Test bulk submit endpoint (supplier only)
    response = await client.post(
        "/api/charging-equipment/bulk/submit", json={"charging_equipment_ids": [1, 2]}
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_create_charging_equipment_fails_with_empty_intended_use_ids(
    client: AsyncClient, fastapi_app, set_mock_user
):
    """Test that create fails when intended_use_ids is empty."""
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    response = await client.post(
        "/api/charging-equipment/",
        json={
            "chargingSiteId": 1,
            "serialNumber": "TEST123",
            "manufacturer": "Tesla",
            "levelOfEquipmentId": 1,
            "intendedUseIds": [],  # Empty - should fail validation
            "intendedUserIds": [1],
        },
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    data = response.json()
    assert "intendedUseIds" in str(data) or "intended_use_ids" in str(data)


@pytest.mark.anyio
async def test_create_charging_equipment_fails_with_empty_intended_user_ids(
    client: AsyncClient, fastapi_app, set_mock_user
):
    """Test that create fails when intended_user_ids is empty."""
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    response = await client.post(
        "/api/charging-equipment/",
        json={
            "chargingSiteId": 1,
            "serialNumber": "TEST123",
            "manufacturer": "Tesla",
            "levelOfEquipmentId": 1,
            "intendedUseIds": [1],
            "intendedUserIds": [],  # Empty - should fail validation
        },
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    data = response.json()
    assert "intendedUserIds" in str(data) or "intended_user_ids" in str(data)


@pytest.mark.anyio
async def test_update_charging_equipment_fails_with_empty_intended_use_ids(
    client: AsyncClient, fastapi_app, set_mock_user
):
    """Test that update fails when intended_use_ids is explicitly set to empty."""
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    response = await client.put(
        "/api/charging-equipment/1",
        json={
            "intendedUseIds": [],  # Empty - should fail validation
        },
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    data = response.json()
    assert "intendedUseIds" in str(data) or "intended_use_ids" in str(data)


@pytest.mark.anyio
async def test_update_charging_equipment_fails_with_empty_intended_user_ids(
    client: AsyncClient, fastapi_app, set_mock_user
):
    """Test that update fails when intended_user_ids is explicitly set to empty."""
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    response = await client.put(
        "/api/charging-equipment/1",
        json={
            "intendedUserIds": [],  # Empty - should fail validation
        },
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    data = response.json()
    assert "intendedUserIds" in str(data) or "intended_user_ids" in str(data)


@pytest.mark.anyio
async def test_create_charging_equipment_with_no_default_ports(
    client: AsyncClient,
    fastapi_app,
    set_mock_user,
    valid_charging_equipment_base_schema,
):
    """Test that ports field has no default value and remains null if not provided."""
    set_mock_user(fastapi_app, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])

    mock_service = AsyncMock()
    mock_service.create_charging_equipment.return_value = (
        valid_charging_equipment_base_schema
    )
    fastapi_app.dependency_overrides[ChargingEquipmentServices] = lambda: mock_service

    try:
        response = await client.post(
            "/api/charging-equipment/",
            json={
                "chargingSiteId": 1,
                "serialNumber": "TEST123",
                "manufacturer": "Tesla",
                "levelOfEquipmentId": 1,
                "intendedUseIds": [1],
                "intendedUserIds": [1],
                # ports not provided - should be None, not defaulted
            },
        )

        assert response.status_code == status.HTTP_201_CREATED
        # Verify the service was called
        mock_service.create_charging_equipment.assert_called_once()
        # Get the call args
        call_args = mock_service.create_charging_equipment.call_args
        equipment_data = call_args[0][1]  # Second positional arg is equipment_data
        assert equipment_data.ports is None
    finally:
        fastapi_app.dependency_overrides.clear()
