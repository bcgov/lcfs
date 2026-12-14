from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from lcfs.db.models import FuelCode
from lcfs.db.models.fuel.AdditionalAttribute import AdditionalAttribute
from lcfs.db.models.fuel.FuelCodeStatus import FuelCodeStatusEnum
from lcfs.db.models.fuel.FuelType import QuantityUnitsEnum
from lcfs.web.api.base import PaginationRequestSchema
from lcfs.web.api.fuel_code.schema import (
    FuelCodeBaseSchema,
    FuelCodeCreateUpdateSchema,
    PaginationResponseSchema,
    FuelCodeStatusEnumSchema,
)
from lcfs.web.api.fuel_type.schema import FuelTypeQuantityUnitsEnumSchema
from lcfs.web.api.fuel_code.services import FuelCodeServices
from lcfs.web.exception.exceptions import DataNotFoundException


@pytest.mark.anyio
async def test_get_fuel_codes_success():
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    mock_fuel_codes = [
        FuelCodeBaseSchema(
            fuel_code_id=1,
            company="XYZ Corp",
            fuel_code_prefix_id=1,
            fuel_suffix="001.0",
            carbon_intensity=10.5,
            fuel_code_status_id=1,
            status="Draft",
            application_date=datetime(2023, 10, 1),
            last_updated=datetime(2023, 10, 1),
            fuel_type="Diesel",
            fuel_type_id=1,
            prefix="BCLCF",
            edrms="EDRMS-123",
            feedstock="Corn oil",
            feedstock_location="Canada",
        )
    ]
    repo_mock.get_fuel_codes_paginated.return_value = (mock_fuel_codes, 1)

    pagination = PaginationRequestSchema(page=1, size=10)

    result = await service.search_fuel_codes(pagination)

    assert isinstance(result.pagination, PaginationResponseSchema)
    assert len(result.fuel_codes) == 1
    assert result.fuel_codes[0].company == "XYZ Corp"
    repo_mock.get_fuel_codes_paginated.assert_called_once_with(
        pagination,
        organization_id=None,
        exclude_archived=False,
        compliance_period_start=None,
    )


@pytest.mark.anyio
async def test_search_fuel_codes_forwards_organization_id_to_repo():
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)
    repo_mock.get_fuel_codes_paginated.return_value = ([], 0)

    pagination = PaginationRequestSchema(page=1, size=10)

    result = await service.search_fuel_codes(pagination, organization_id=42)

    assert result.fuel_codes == []
    assert result.pagination.total == 0
    repo_mock.get_fuel_codes_paginated.assert_called_once_with(
        pagination,
        organization_id=42,
        exclude_archived=False,
        compliance_period_start=None,
    )


@pytest.mark.anyio
async def test_search_fuel_codes_exclude_archived_derives_compliance_period():
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)
    repo_mock.get_fuel_codes_paginated.return_value = ([], 0)

    await service.search_fuel_codes(
        PaginationRequestSchema(page=1, size=10), exclude_archived=True
    )

    kwargs = repo_mock.get_fuel_codes_paginated.call_args.kwargs
    assert kwargs["exclude_archived"] is True
    assert kwargs["compliance_period_start"] is not None
    assert kwargs["compliance_period_start"].month == 3
    assert kwargs["compliance_period_start"].day == 31


@pytest.mark.anyio
async def test_search_fuel_codes_no_compliance_period_when_not_excluding():
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)
    repo_mock.get_fuel_codes_paginated.return_value = ([], 0)

    await service.search_fuel_codes(
        PaginationRequestSchema(page=1, size=10), exclude_archived=False
    )

    kwargs = repo_mock.get_fuel_codes_paginated.call_args.kwargs
    assert kwargs["exclude_archived"] is False
    assert kwargs["compliance_period_start"] is None


def create_mock_fuel_code_model():
    """Helper function to create a properly structured mock fuel code model"""

    # Create a simple object that behaves like a FuelCode model but has all the right attributes
    class MockFuelCode:
        def __init__(self):
            self.fuel_code_id = 1
            self.fuel_status_id = 1
            self.fuel_code = "BCLCF001"
            self.company = "XYZ Corp"
            self.organization_id = None
            self.carbon_intensity = 20.5
            self.fuel_suffix = "001.0"
            self.prefix_id = 1001
            self.fuel_type_id = 1
            self.application_date = date(2023, 10, 1)
            self.approval_date = date(2023, 10, 2)
            self.effective_date = date(2023, 10, 3)
            self.expiration_date = date(2024, 10, 1)
            self.edrms = "EDRMS-123"
            self.feedstock = "Corn oil"
            self.feedstock_location = "Canada"
            self.fuel_production_facility_city = "Victoria"
            self.fuel_production_facility_country = "Canada"
            self.fuel_production_facility_province_state = "BC"
            self.co_processed = "No"
            self.last_updated = datetime(2023, 10, 1)
            self.feedstock_fuel_transport_modes = []
            self.finished_fuel_transport_modes = []
            self.contact_name = None
            self.contact_email = None
            self.feedstock_misc = None
            self.facility_nameplate_capacity = None
            self.facility_nameplate_capacity_unit = None
            self.former_company = None
            self.notes = None
            self.group_uuid = None
            self.version = 0
            self.action_type = None
            self.history_records = []
            self.expiry_notification_sent_at = None

            # Create nested objects as simple classes too
            self.fuel_code_status = self.MockFuelCodeStatus()
            self.fuel_code_prefix = self.MockFuelCodePrefix()
            self.fuel_type = self.MockFuelType()

        class MockFuelCodeStatus:
            def __init__(self):
                self.fuel_code_status_id = 1
                self.status = FuelCodeStatusEnum.Draft

        class MockFuelCodePrefix:
            def __init__(self):
                self.fuel_code_prefix_id = 1001
                self.prefix = "BCLCF"
                self.next_fuel_code = "BCLCF002"

        class MockFuelType:
            def __init__(self):
                self.fuel_type_id = 1
                self.fuel_type = "Diesel"
                self.fossil_derived = True
                self.provision_1_id = None
                self.provision_2_id = None
                self.default_carbon_intensity = None
                self.provision_1 = None
                self.provision_2 = None
                self.units = QuantityUnitsEnum.Litres

    return MockFuelCode()


@pytest.mark.anyio
async def test_create_fuel_code_success():
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    input_data = FuelCodeCreateUpdateSchema(
        fuel_code_id=None,
        fuel_type_id=1,
        prefix_id=1001,
        fuel_suffix="001",
        carbon_intensity=20.5,
        company="XYZ Corp",
        application_date=date(2023, 10, 1),
        approval_date=date(2023, 10, 2),
        effective_date=date(2023, 10, 3),
        expiration_date=date(2024, 10, 1),
        edrms="EDRMS-123",
        feedstock="Corn oil",
        feedstock_location="Canada",
        fuel_production_facility_city="Victoria",
        fuel_production_facility_country="Canada",
        fuel_production_facility_province_state="BC",
        additionalAttributeIds=[7, 9],
    )

    repo_mock.validate_fuel_code.return_value = "001.0"
    repo_mock.get_organization_by_name.return_value = None

    mock_prefix = MagicMock()
    mock_prefix.fuel_code_prefix_id = 1001
    repo_mock.get_fuel_code_prefix.return_value = mock_prefix

    mock_fuel_type = MagicMock()
    mock_fuel_type.fuel_type_id = 1
    repo_mock.get_fuel_type_by_id.return_value = mock_fuel_type

    repo_mock.get_transport_modes.return_value = []
    repo_mock.get_additional_attributes.return_value = [
        AdditionalAttribute(additional_attribute_id=7, key="first", name="First"),
        AdditionalAttribute(additional_attribute_id=9, key="second", name="Second"),
    ]

    mock_status = MagicMock()
    mock_status.fuel_code_status_id = 1
    mock_status.status = FuelCodeStatusEnum.Draft
    repo_mock.get_fuel_status_by_status.return_value = mock_status

    mock_fuel_code = create_mock_fuel_code_model()
    repo_mock.create_fuel_code.return_value = mock_fuel_code
    repo_mock.create_fuel_code_history.return_value = None

    # Act
    result = await service.create_fuel_code(input_data)

    # Assert
    assert result.fuel_code_id == 1
    assert result.company == "XYZ Corp"
    repo_mock.validate_fuel_code.assert_called_once_with("001", 1001)
    repo_mock.create_fuel_code.assert_called_once()
    created = repo_mock.create_fuel_code.await_args.args[0]
    assert [link.additional_attribute_id for link in created.additional_attributes] == [
        7,
        9,
    ]
    # The lookup rows travel with the new links, so the created fuel code
    # serializes without a lazy load.
    assert [
        link.additional_attribute.name for link in created.additional_attributes
    ] == ["First", "Second"]
    repo_mock.create_fuel_code_history.assert_called_once()


@pytest.mark.anyio
async def test_create_fuel_code_rejects_unknown_additional_attribute():
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)
    repo_mock.validate_fuel_code.return_value = "001.0"
    repo_mock.get_additional_attributes.return_value = [
        AdditionalAttribute(additional_attribute_id=7, key="first", name="First")
    ]

    with pytest.raises(HTTPException) as exc:
        await service.create_fuel_code(
            FuelCodeCreateUpdateSchema(
                fuel_type_id=1,
                prefix_id=1001,
                fuel_suffix="001",
                carbon_intensity=20.5,
                company="Example Org",
                application_date=date(2023, 10, 1),
                approval_date=date(2023, 10, 2),
                effective_date=date(2023, 10, 3),
                expiration_date=date(2024, 10, 1),
                edrms="EDRMS-123",
                feedstock="Corn oil",
                feedstock_location="Canada",
                fuel_production_facility_city="Victoria",
                fuel_production_facility_country="Canada",
                fuel_production_facility_province_state="BC",
                additionalAttributeIds=[7, 8],
            )
        )

    assert exc.value.status_code == 400
    repo_mock.create_fuel_code.assert_not_called()


@pytest.mark.anyio
async def test_update_fuel_code_success():
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    fuel_code_id = 1
    mock_fuel_code_data = FuelCodeCreateUpdateSchema(
        fuel_code_id=1,
        fuel_type_id=1,
        prefix_id=1001,
        fuel_suffix="001",
        carbon_intensity=20.5,
        company="XYZ Corp",
        application_date=date(2023, 10, 1),
        approval_date=date(2023, 10, 2),
        effective_date=date(2023, 10, 3),
        expiration_date=date(2024, 10, 1),
        edrms="EDRMS-123",
        feedstock="Corn oil",
        feedstock_location="Canada",
        fuel_production_facility_city="Victoria",
        fuel_production_facility_country="Canada",
        fuel_production_facility_province_state="BC",
        feedstock_fuel_transport_mode=[],
        finished_fuel_transport_mode=[],
    )

    # Mock existing fuel code
    mock_fuel_code = create_mock_fuel_code_model()
    # Add mock methods for the transport modes
    mock_fuel_code.feedstock_fuel_transport_modes = MagicMock()
    mock_fuel_code.feedstock_fuel_transport_modes.clear = MagicMock()
    mock_fuel_code.finished_fuel_transport_modes = MagicMock()
    mock_fuel_code.finished_fuel_transport_modes.clear = MagicMock()
    mock_fuel_code.group_uuid = str(uuid4())
    mock_fuel_code.version = 0
    mock_fuel_code.history_records = [MagicMock(fuel_status_id=1)]  # Draft status

    repo_mock.get_fuel_code.return_value = mock_fuel_code
    repo_mock.get_open_ci_application_id.return_value = None
    repo_mock.update_fuel_code.return_value = mock_fuel_code
    repo_mock.get_fuel_code_history.return_value = None
    repo_mock.create_fuel_code_history.return_value = None

    # Act
    result = await service.update_fuel_code(mock_fuel_code_data)

    # Assert
    assert result.fuel_code_id == 1
    repo_mock.get_fuel_code.assert_called_once_with(fuel_code_id)
    repo_mock.update_fuel_code.assert_called_once()


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("old_org", "new_org", "company", "detached"),
    [
        (1, 2, "Example New Producer", True),
        (1, None, "Example Historical Producer", True),
        (None, 2, "Example New Producer", True),
        (None, None, "Example Other Historical Producer", True),
        (1, 1, "Example Renamed Producer", False),
        (1, 1, "XYZ Corp", False),
    ],
)
async def test_update_fuel_code_contacts_do_not_cross_ownership_boundaries(
    old_org, new_org, company, detached
):
    repo = AsyncMock()
    service = FuelCodeServices(repo=repo)
    code = create_mock_fuel_code_model()
    code.organization_id = old_org
    # A draft the legacy pages started, not owned by a CI application (#5308)
    code.history_records = [MagicMock(fuel_status_id=1)]
    sibling = SimpleNamespace(
        contact_name="Old Contact", contact_email="old@example.com"
    )
    facility = SimpleNamespace(
        organization_id=old_org,
        contact_name="Old Contact",
        contact_email="old@example.com",
        fuel_codes=[code, sibling],
    )
    code.fuel_production_facility = facility
    code.fuel_production_facility_id = 12
    repo.get_fuel_code.return_value = code
    repo.get_open_ci_application_id.return_value = None
    repo.get_organization_by_name.return_value = new_org
    repo.update_fuel_code.return_value = code
    repo.get_fuel_code_history.return_value = None
    payload = FuelCodeCreateUpdateSchema(
        **{
            **vars(code),
            "company": company,
            "contact_name": "New Contact",
            "contact_email": "new@example.com",
        }
    )

    await service.update_fuel_code(payload)

    assert code.organization_id == new_org
    assert code.contact_name == "New Contact"
    assert code.contact_email == "new@example.com"
    if detached:
        assert code.fuel_production_facility_id is None
        assert code.fuel_production_facility is None
        assert facility.contact_name == sibling.contact_name == "Old Contact"
        assert facility.contact_email == sibling.contact_email == "old@example.com"
    else:
        assert code.fuel_production_facility is facility
        assert facility.contact_name == sibling.contact_name == "New Contact"
        assert facility.contact_email == sibling.contact_email == "new@example.com"


@pytest.mark.anyio
async def test_update_fuel_code_notes_required():
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    fuel_code_id = 1
    mock_fuel_code_data = FuelCodeCreateUpdateSchema(
        fuel_code_id=1,
        fuel_type_id=1,
        prefix_id=1001,
        fuel_suffix="001",
        carbon_intensity=20.5,
        company="XYZ Corp",
        application_date=date(2023, 10, 1),
        approval_date=date(2023, 10, 2),
        effective_date=date(2023, 10, 3),
        expiration_date=date(2024, 10, 1),
        edrms="EDRMS-123",
        feedstock="Corn oil",
        feedstock_location="Canada",
        fuel_production_facility_city="Victoria",
        fuel_production_facility_country="Canada",
        fuel_production_facility_province_state="BC",
        notes=None,  # No notes provided
    )

    # Mock existing fuel code with history that requires notes
    mock_fuel_code = MagicMock(spec=FuelCode)
    mock_fuel_code.fuel_code_id = 1
    mock_fuel_code.history_records = [MagicMock(fuel_status_id=2)]  # Not draft status
    mock_fuel_code.fuel_code_status = MagicMock(status=FuelCodeStatusEnum.Draft)

    repo_mock.get_fuel_code.return_value = mock_fuel_code
    repo_mock.get_open_ci_application_id.return_value = None

    # Act & Assert
    with pytest.raises(ValueError, match="Notes is required"):
        await service.update_fuel_code(mock_fuel_code_data)

    repo_mock.get_fuel_code.assert_called_once_with(fuel_code_id)


@pytest.mark.anyio
async def test_delete_fuel_code_success():
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    fuel_code_id = 1
    mock_fuel_code = create_mock_fuel_code_model()
    mock_fuel_code.history_records = [MagicMock(fuel_status_id=1)]
    repo_mock.get_fuel_code.return_value = mock_fuel_code
    repo_mock.get_open_ci_application_id.return_value = None
    repo_mock.delete_fuel_code.return_value = True

    # Act
    result = await service.delete_fuel_code(fuel_code_id)

    # Assert
    assert result is True
    repo_mock.delete_fuel_code.assert_called_once_with(fuel_code_id)


@pytest.mark.anyio
async def test_get_fuel_code_success():
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    fuel_code_id = 1

    # Mock fuel code with all required attributes
    mock_fuel_code = create_mock_fuel_code_model()
    mock_fuel_code.history_records = [MagicMock(fuel_status_id=1)]

    repo_mock.get_fuel_code.return_value = mock_fuel_code
    repo_mock.is_fuel_code_used.return_value = False

    # Act
    result = await service.get_fuel_code(fuel_code_id)

    # Assert
    assert result.fuel_code_id == 1
    assert result.company == "XYZ Corp"
    assert result.can_edit_ci is True
    assert result.is_notes_required is False
    repo_mock.get_fuel_code.assert_called_once_with(fuel_code_id)
    repo_mock.is_fuel_code_used.assert_called_once_with(fuel_code_id)


def _restricted_fuel_code(status, organization_id):
    fuel_code = create_mock_fuel_code_model()
    fuel_code.fuel_code_status.status = status
    fuel_code.organization_id = organization_id
    fuel_code.edrms = "EDRMS-SECRET"
    fuel_code.notes = "internal analyst notes"
    fuel_code.contact_name = "Jane Contact"
    fuel_code.contact_email = "contact@example.com"
    return fuel_code


def _service_returning(fuel_code):
    repo_mock = AsyncMock()
    repo_mock.get_fuel_code.return_value = fuel_code
    repo_mock.is_fuel_code_used.return_value = False
    repo_mock.get_open_ci_application_id.return_value = None
    return FuelCodeServices(repo=repo_mock)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "status",
    [
        FuelCodeStatusEnum.Draft,
        FuelCodeStatusEnum.Recommended,
        FuelCodeStatusEnum.Deleted,
    ],
)
async def test_get_fuel_code_for_user_hides_unapproved_own_org_code(status):
    service = _service_returning(_restricted_fuel_code(status, organization_id=7))
    user = SimpleNamespace(is_government=False, organization_id=7)

    with pytest.raises(DataNotFoundException):
        await service.get_fuel_code_for_user(1, user)


@pytest.mark.anyio
@pytest.mark.parametrize("fuel_code_org_id", [8, None])
async def test_get_fuel_code_for_user_hides_other_org_approved_code(fuel_code_org_id):
    service = _service_returning(
        _restricted_fuel_code(
            FuelCodeStatusEnum.Approved, organization_id=fuel_code_org_id
        )
    )
    user = SimpleNamespace(is_government=False, organization_id=7)

    with pytest.raises(DataNotFoundException):
        await service.get_fuel_code_for_user(1, user)


@pytest.mark.anyio
async def test_get_fuel_code_for_user_hides_code_from_user_without_organization():
    service = _service_returning(
        _restricted_fuel_code(FuelCodeStatusEnum.Approved, organization_id=None)
    )
    user = SimpleNamespace(is_government=False, organization_id=None)

    with pytest.raises(DataNotFoundException):
        await service.get_fuel_code_for_user(1, user)


@pytest.mark.anyio
async def test_get_fuel_code_for_user_not_found():
    service = _service_returning(None)
    user = SimpleNamespace(is_government=False, organization_id=7)

    with pytest.raises(DataNotFoundException):
        await service.get_fuel_code_for_user(1, user)


@pytest.mark.anyio
async def test_get_fuel_code_for_user_own_approved_code_omits_internal_fields():
    service = _service_returning(
        _restricted_fuel_code(FuelCodeStatusEnum.Approved, organization_id=7)
    )
    user = SimpleNamespace(is_government=False, organization_id=7)

    result = await service.get_fuel_code_for_user(1, user)

    assert result.fuel_code_id == 1
    assert result.company == "XYZ Corp"
    assert result.edrms == ""
    assert result.notes is None
    assert result.contact_name is None
    assert result.contact_email is None
    assert result.is_notes_required is False
    assert result.legacy_lock_reason is None
    assert result.open_ci_application_id is None


@pytest.mark.anyio
@pytest.mark.parametrize(
    "status",
    [FuelCodeStatusEnum.Draft, FuelCodeStatusEnum.Approved],
)
async def test_get_fuel_code_for_user_government_gets_full_record(status):
    service = _service_returning(_restricted_fuel_code(status, organization_id=8))
    user = SimpleNamespace(is_government=True, organization_id=None)

    result = await service.get_fuel_code_for_user(1, user)

    assert result.edrms == "EDRMS-SECRET"
    assert result.notes == "internal analyst notes"
    assert result.contact_name == "Jane Contact"
    assert result.contact_email == "contact@example.com"


@pytest.mark.anyio
async def test_update_fuel_code_status_success():
    # Arrange
    repo_mock = AsyncMock()
    notif_service_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock, notification_service=notif_service_mock)

    fuel_code_id = 1
    new_status = FuelCodeStatusEnum.Approved

    # Mock user
    mock_user = MagicMock()
    mock_user.user_profile_id = 1

    # Mock existing fuel code
    mock_fuel_code = create_mock_fuel_code_model()
    mock_fuel_code.group_uuid = None
    mock_fuel_code.version = 0
    mock_fuel_code.history_records = [MagicMock(fuel_status_id=1)]

    # Mock new status
    mock_new_status = MagicMock()
    mock_new_status.fuel_code_status_id = 2
    mock_new_status.status = FuelCodeStatusEnum.Approved

    repo_mock.get_fuel_code.return_value = mock_fuel_code
    repo_mock.get_open_ci_application_id.return_value = None
    repo_mock.get_fuel_code_status.return_value = mock_new_status
    repo_mock.update_fuel_code.return_value = mock_fuel_code
    repo_mock.create_fuel_code_history.return_value = None

    # Act
    result = await service.update_fuel_code_status(fuel_code_id, new_status, mock_user)

    # Assert
    assert result == mock_fuel_code
    repo_mock.get_fuel_code.assert_called_once_with(fuel_code_id)
    repo_mock.get_fuel_code_status.assert_called_once_with(new_status)
    repo_mock.update_fuel_code.assert_called_once_with(mock_fuel_code)
    repo_mock.create_fuel_code_history.assert_called_once()


@pytest.mark.anyio
async def test_update_fuel_code_status_not_found():
    # Arrange
    repo_mock = AsyncMock()
    notif_service_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock, notification_service=notif_service_mock)

    fuel_code_id = 9999
    new_status = FuelCodeStatusEnum.Approved

    # Mock user
    mock_user = MagicMock()
    mock_user.user_profile_id = 1

    repo_mock.get_fuel_code.return_value = None

    # Act & Assert
    with pytest.raises(ValueError, match="Fuel code not found"):
        await service.update_fuel_code_status(fuel_code_id, new_status, mock_user)

    repo_mock.get_fuel_code.assert_called_once_with(fuel_code_id)


@pytest.mark.anyio
async def test_search_fuel_code_success():
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    fuel_code = "AB001"
    prefix = "LCFS"
    distinct_search = False

    repo_mock.get_fuel_code_by_code_prefix.return_value = ["AB001", "AB002"]

    # Act
    result = await service.search_fuel_code(fuel_code, prefix, distinct_search)

    # Assert
    assert result.fuel_codes == ["AB001", "AB002"]
    repo_mock.get_fuel_code_by_code_prefix.assert_called_once_with(fuel_code, prefix)


@pytest.mark.anyio
async def test_search_fuel_code_distinct_success():
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    fuel_code = "AB001"
    prefix = "LCFS"
    distinct_search = True

    repo_mock.get_distinct_fuel_codes_by_code.return_value = ["AB001"]

    # Act
    result = await service.search_fuel_code(fuel_code, prefix, distinct_search)

    # Assert
    assert result.fuel_codes == ["AB001"]
    repo_mock.get_distinct_fuel_codes_by_code.assert_called_once_with(fuel_code, prefix)


@pytest.mark.anyio
async def test_search_company_success():
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    company = "ABC Corp"
    repo_mock.get_distinct_company_names.return_value = ["ABC Corp", "ABC Energy"]
    repo_mock.get_organization_names_like.return_value = []

    # Act
    result = await service.search_company(company)

    # Assert
    assert result == ["ABC Corp", "ABC Energy"]
    repo_mock.get_distinct_company_names.assert_called_once_with(company)


@pytest.mark.anyio
async def test_search_former_company_returns_grouped_sources():
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)
    repo_mock.get_distinct_former_company_names.return_value = [
        "Old Energy Ltd",
        "Acme Fuels",
    ]
    repo_mock.get_organizations_like.return_value = [(7, "Acme Fuels")]

    result = await service.search_former_company("Ac")

    assert [option.source for option in result] == [
        "organization",
        "former_company",
    ]
    assert result[0].label == "Acme Fuels"
    assert result[0].organization_id == 7
    assert result[1].label == "Old Energy Ltd"
    assert result[1].organization_id is None


@pytest.mark.anyio
async def test_get_table_options_includes_gigajoules_unit():
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    class MockFuelType:
        def __init__(self):
            self.fuel_type_id = 1
            self.fuel_type = "Hydrogen"
            self.fossil_derived = False
            self.provision_1_id = None
            self.provision_2_id = None
            self.default_carbon_intensity = None
            self.provision_1 = None
            self.provision_2 = None
            self.units = QuantityUnitsEnum.Kilograms

    class MockTransportMode:
        def __init__(self):
            self.transport_mode_id = 1
            self.transport_mode = "Road"

    class MockPrefix:
        def __init__(self):
            self.fuel_code_prefix_id = 1
            self.prefix = "BCLCF"

    repo_mock.get_fuel_types.return_value = [MockFuelType()]
    repo_mock.get_transport_modes.return_value = [MockTransportMode()]
    repo_mock.get_fuel_code_prefixes.return_value = [MockPrefix()]
    repo_mock.get_latest_fuel_codes.return_value = []
    repo_mock.get_fuel_code_field_options.return_value = []
    repo_mock.get_next_available_fuel_code_by_prefix.return_value = "101.0"

    # Act
    result = await service.get_table_options()

    # Assert
    assert (
        FuelTypeQuantityUnitsEnumSchema.Gigajoules
        in result.facility_nameplate_capacity_units
    )
    assert result.facility_nameplate_capacity_units[0] == "L"
    assert result.facility_nameplate_capacity_units[-1] == "m³ (15°C and 1 atm)"


@pytest.mark.anyio
async def test_get_table_options_uses_shared_next_number_for_bclcf_prefixes():
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    class MockPrefix:
        def __init__(self, prefix_id, name):
            self.fuel_code_prefix_id = prefix_id
            self.prefix = name

    repo_mock.get_fuel_types.return_value = []
    repo_mock.get_transport_modes.return_value = []
    repo_mock.get_fuel_code_prefixes.return_value = [
        MockPrefix(1, "BCLCF"),
        MockPrefix(2, "C-BCLCF"),
    ]
    repo_mock.get_latest_fuel_codes.return_value = []
    repo_mock.get_fuel_code_field_options.return_value = []
    repo_mock.get_next_available_fuel_code_by_prefix.return_value = "1000.0"

    result = await service.get_table_options()

    next_codes = {
        prefix.prefix: prefix.next_fuel_code for prefix in result.fuel_code_prefixes
    }
    assert next_codes == {"BCLCF": "1000.0", "C-BCLCF": "1000.0"}
    assert repo_mock.get_next_available_fuel_code_by_prefix.await_count == 2


@pytest.mark.anyio
async def test_get_table_options_keeps_other_prefixes_when_sequence_is_exhausted():
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    class MockPrefix:
        def __init__(self, prefix_id, name):
            self.fuel_code_prefix_id = prefix_id
            self.prefix = name

    repo_mock.get_fuel_types.return_value = []
    repo_mock.get_transport_modes.return_value = []
    repo_mock.get_fuel_code_prefixes.return_value = [
        MockPrefix(1, "BCLCF"),
        MockPrefix(2, "C-BCLCF"),
        MockPrefix(3, "PROXY"),
    ]
    repo_mock.get_latest_fuel_codes.return_value = []
    repo_mock.get_fuel_code_field_options.return_value = []
    repo_mock.get_next_available_fuel_code_by_prefix.side_effect = [
        None,
        None,
        "001.0",
    ]

    result = await service.get_table_options()

    next_codes = {
        prefix.prefix: prefix.next_fuel_code for prefix in result.fuel_code_prefixes
    }
    assert next_codes == {"BCLCF": None, "C-BCLCF": None, "PROXY": "001.0"}
    assert all(
        call.kwargs == {"return_none_if_exhausted": True}
        for call in repo_mock.get_next_available_fuel_code_by_prefix.await_args_list
    )


@pytest.mark.anyio
async def test_convert_to_model_maps_gj_to_quantity_units_enum():
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    input_data = FuelCodeCreateUpdateSchema(
        fuel_code_id=None,
        fuel_type_id=1,
        prefix_id=1001,
        fuel_suffix="001.0",
        carbon_intensity=20.5,
        company="XYZ Corp",
        application_date=date(2023, 10, 1),
        approval_date=date(2023, 10, 2),
        effective_date=date(2023, 10, 3),
        expiration_date=date(2024, 10, 1),
        edrms="EDRMS-123",
        feedstock="Corn oil",
        feedstock_location="Canada",
        fuel_production_facility_city="Victoria",
        fuel_production_facility_country="Canada",
        fuel_production_facility_province_state="BC",
        facility_nameplate_capacity=100,
        facility_nameplate_capacity_unit="Gj",
        feedstock_fuel_transport_mode=[],
        finished_fuel_transport_mode=[],
    )

    mock_prefix = MagicMock()
    mock_prefix.fuel_code_prefix_id = 1001
    repo_mock.get_fuel_code_prefix.return_value = mock_prefix

    mock_fuel_type = MagicMock()
    mock_fuel_type.fuel_type_id = 1
    repo_mock.get_fuel_type_by_id.return_value = mock_fuel_type

    repo_mock.get_transport_modes.return_value = []
    repo_mock.get_fuel_status_by_status.return_value = MagicMock()
    repo_mock.get_organization_by_name.return_value = None

    # Act
    fuel_code = await service.convert_to_model(input_data, FuelCodeStatusEnum.Draft)

    # Assert
    assert fuel_code.facility_nameplate_capacity_unit == QuantityUnitsEnum.Gigajoules


@pytest.mark.anyio
async def test_get_fuel_code_statuses_success():
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    # Create proper mock status objects
    mock_status_1 = MagicMock()
    mock_status_1.fuel_code_status_id = 1
    mock_status_1.status = FuelCodeStatusEnum.Draft

    mock_status_2 = MagicMock()
    mock_status_2.fuel_code_status_id = 2
    mock_status_2.status = FuelCodeStatusEnum.Approved

    mock_statuses = [mock_status_1, mock_status_2]
    repo_mock.get_fuel_code_statuses.return_value = mock_statuses

    # Act
    result = await service.get_fuel_code_statuses()

    # Assert
    assert len(result) == 2
    assert result[0].fuel_code_status_id == 1
    assert (
        result[0].status == FuelCodeStatusEnumSchema.Draft
    )  # Compare with schema enum (service converts model enum to schema enum)
    repo_mock.get_fuel_code_statuses.assert_called_once()


@pytest.mark.anyio
async def test_get_transport_modes_success():
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    # Create simple objects instead of MagicMock to avoid validation issues
    class MockTransportMode:
        def __init__(self, mode_id, mode_name):
            self.transport_mode_id = mode_id
            self.transport_mode = mode_name

    mock_transport_modes = [MockTransportMode(1, "Truck"), MockTransportMode(2, "Ship")]

    repo_mock.get_transport_modes.return_value = mock_transport_modes

    # Act
    result = await service.get_transport_modes()

    # Assert
    assert len(result) == 2
    assert result[0].transport_mode_id == 1
    assert result[0].transport_mode == "Truck"
    assert result[1].transport_mode_id == 2
    assert result[1].transport_mode == "Ship"
    repo_mock.get_transport_modes.assert_called_once()


@pytest.mark.anyio
async def test_update_fuel_code_clears_notification_when_expiration_date_changes():
    """Test that expiry_notification_sent_at is cleared when expiration_date changes"""
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    # Create mock fuel code with an existing notification timestamp
    mock_fuel_code = create_mock_fuel_code_model()
    mock_fuel_code.feedstock_fuel_transport_modes = MagicMock()
    mock_fuel_code.feedstock_fuel_transport_modes.clear = MagicMock()
    mock_fuel_code.finished_fuel_transport_modes = MagicMock()
    mock_fuel_code.finished_fuel_transport_modes.clear = MagicMock()
    mock_fuel_code.group_uuid = str(uuid4())
    mock_fuel_code.version = 0
    mock_fuel_code.history_records = [MagicMock(fuel_status_id=1)]
    mock_fuel_code.expiration_date = date(2024, 10, 1)  # Original date
    mock_fuel_code.expiry_notification_sent_at = datetime(
        2024, 7, 1
    )  # Already notified

    # Update with a NEW expiration date
    mock_fuel_code_data = FuelCodeCreateUpdateSchema(
        fuel_code_id=1,
        fuel_type_id=1,
        prefix_id=1001,
        fuel_suffix="001",
        carbon_intensity=20.5,
        company="XYZ Corp",
        application_date=date(2023, 10, 1),
        approval_date=date(2023, 10, 2),
        effective_date=date(2023, 10, 3),
        expiration_date=date(2025, 10, 1),  # Changed expiration date
        edrms="EDRMS-123",
        feedstock="Corn oil",
        feedstock_location="Canada",
        fuel_production_facility_city="Victoria",
        fuel_production_facility_country="Canada",
        fuel_production_facility_province_state="BC",
        feedstock_fuel_transport_mode=[],
        finished_fuel_transport_mode=[],
    )

    repo_mock.get_fuel_code.return_value = mock_fuel_code
    repo_mock.get_open_ci_application_id.return_value = None
    repo_mock.update_fuel_code.return_value = mock_fuel_code
    repo_mock.get_fuel_code_history.return_value = None
    repo_mock.create_fuel_code_history.return_value = None

    # Act
    await service.update_fuel_code(mock_fuel_code_data)

    # Assert - expiry_notification_sent_at should be cleared
    assert mock_fuel_code.expiry_notification_sent_at is None


@pytest.mark.anyio
async def test_update_fuel_code_keeps_notification_when_expiration_date_unchanged():
    """Test that expiry_notification_sent_at is NOT cleared when expiration_date stays the same"""
    # Arrange
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    original_notification_time = datetime(2024, 7, 1)

    # Create mock fuel code with an existing notification timestamp
    mock_fuel_code = create_mock_fuel_code_model()
    mock_fuel_code.feedstock_fuel_transport_modes = MagicMock()
    mock_fuel_code.feedstock_fuel_transport_modes.clear = MagicMock()
    mock_fuel_code.finished_fuel_transport_modes = MagicMock()
    mock_fuel_code.finished_fuel_transport_modes.clear = MagicMock()
    mock_fuel_code.group_uuid = str(uuid4())
    mock_fuel_code.version = 0
    mock_fuel_code.history_records = [MagicMock(fuel_status_id=1)]
    mock_fuel_code.expiration_date = date(2024, 10, 1)
    mock_fuel_code.expiry_notification_sent_at = original_notification_time

    # Update with the SAME expiration date
    mock_fuel_code_data = FuelCodeCreateUpdateSchema(
        fuel_code_id=1,
        fuel_type_id=1,
        prefix_id=1001,
        fuel_suffix="001",
        carbon_intensity=25.0,  # Changed something else
        company="XYZ Corp Updated",  # Changed something else
        application_date=date(2023, 10, 1),
        approval_date=date(2023, 10, 2),
        effective_date=date(2023, 10, 3),
        expiration_date=date(2024, 10, 1),  # Same expiration date
        edrms="EDRMS-123",
        feedstock="Corn oil",
        feedstock_location="Canada",
        fuel_production_facility_city="Victoria",
        fuel_production_facility_country="Canada",
        fuel_production_facility_province_state="BC",
        feedstock_fuel_transport_mode=[],
        finished_fuel_transport_mode=[],
    )

    repo_mock.get_fuel_code.return_value = mock_fuel_code
    repo_mock.get_open_ci_application_id.return_value = None
    repo_mock.update_fuel_code.return_value = mock_fuel_code
    repo_mock.get_fuel_code_history.return_value = None
    repo_mock.create_fuel_code_history.return_value = None
    repo_mock.get_organization_by_name.return_value = None

    # Act
    await service.update_fuel_code(mock_fuel_code_data)

    # Assert - expiry_notification_sent_at should NOT be cleared
    assert mock_fuel_code.expiry_notification_sent_at == original_notification_time


@pytest.mark.anyio
async def test_get_fuel_code_bulletins_wires_cutoff_and_pagination():
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)

    repo_mock.get_fuel_code_bulletin_pagination_params = MagicMock(
        return_value=([], [])
    )
    repo_mock.get_fuel_code_bulletin_rows.return_value = ([], 0)

    pagination = PaginationRequestSchema(page=2, size=25, sort_orders=[], filters=[])
    result = await service.get_fuel_code_bulletins("current", pagination)

    assert result.pagination.page == 2
    assert result.pagination.size == 25
    assert result.pagination.total == 0
    assert result.cutoff_date.month == 3
    assert result.cutoff_date.day == 31

    repo_mock.get_fuel_code_bulletin_rows.assert_awaited_once()
    call_kwargs = repo_mock.get_fuel_code_bulletin_rows.await_args.kwargs
    assert call_kwargs["bulletin_type"] == "current"
    assert call_kwargs["offset"] == 25
    assert call_kwargs["limit"] == 25
    assert "compliance_period_end" not in call_kwargs


@pytest.mark.anyio
async def test_update_fuel_code_rejects_a_code_that_isnt_a_draft():
    """An approved fuel code is changed by reopening it (Edit), never in place,
    e.g. from a page left open while someone else approved the draft."""
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)
    mock_fuel_code = create_mock_fuel_code_model()
    mock_fuel_code.fuel_code_status.status = FuelCodeStatusEnum.Approved
    repo_mock.get_fuel_code.return_value = mock_fuel_code

    with pytest.raises(HTTPException) as error:
        await service.update_fuel_code(
            FuelCodeCreateUpdateSchema(
                fuel_code_id=1,
                fuel_type_id=1,
                prefix_id=1001,
                fuel_suffix="101.0",
                carbon_intensity=20.5,
                company="XYZ Corp",
                application_date=date(2023, 10, 1),
                approval_date=date(2023, 10, 2),
                effective_date=date(2023, 10, 3),
                expiration_date=date(2024, 10, 1),
                edrms="EDRMS-123",
                feedstock="Corn oil",
                feedstock_location="Canada",
                fuel_production_facility_city="Victoria",
                fuel_production_facility_province_state="BC",
                fuel_production_facility_country="Canada",
                notes="Updated",
            )
        )

    assert error.value.status_code == 409
    repo_mock.update_fuel_code.assert_not_called()


@pytest.mark.anyio
async def test_delete_fuel_code_rejects_an_approved_code():
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock)
    mock_fuel_code = create_mock_fuel_code_model()
    mock_fuel_code.fuel_code_status.status = FuelCodeStatusEnum.Approved
    repo_mock.get_fuel_code.return_value = mock_fuel_code

    with pytest.raises(HTTPException) as error:
        await service.delete_fuel_code(1)

    assert error.value.status_code == 409
    repo_mock.delete_fuel_code.assert_not_called()


@pytest.mark.anyio
async def test_status_change_rejects_a_draft_the_legacy_pages_never_started():
    """A draft with no legacy history (e.g. imported) can't be progressed."""
    repo_mock = AsyncMock()
    service = FuelCodeServices(repo=repo_mock, notification_service=AsyncMock())
    mock_fuel_code = create_mock_fuel_code_model()
    mock_fuel_code.history_records = []
    repo_mock.get_fuel_code.return_value = mock_fuel_code
    repo_mock.get_open_ci_application_id.return_value = None

    with pytest.raises(HTTPException) as error:
        await service.update_fuel_code_status(
            1, FuelCodeStatusEnum.Approved, MagicMock(user_profile_id=1)
        )

    assert error.value.status_code == 409
    assert error.value.detail == (
        "Only approved fuel codes can be edited and approved on this page."
    )
    repo_mock.update_fuel_code.assert_not_called()
    repo_mock.create_fuel_code_history.assert_not_called()


@pytest.mark.parametrize(
    ("today", "expected_start"),
    [
        (date(2027, 3, 31), date(2026, 3, 31)),
        (date(2027, 4, 1), date(2027, 3, 31)),
    ],
)
def test_bulletin_compliance_period_rolls_over_on_april_first(today, expected_start):
    assert (
        FuelCodeServices._get_bulletin_compliance_period_start(today) == expected_start
    )
