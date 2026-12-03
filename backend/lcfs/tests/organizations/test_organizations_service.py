from fastapi import HTTPException
import pytest
from unittest.mock import AsyncMock, MagicMock
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from lcfs.web.api.organizations.services import OrganizationsService
from lcfs.web.api.organizations.penalty_service import OrganizationPenaltyService
from lcfs.web.api.organizations.link_key_service import OrganizationLinkKeyService
from lcfs.web.api.organizations.schema import (
    OrganizationSummaryResponseSchema,
    OrganizationCreateSchema,
    OrganizationUpdateSchema,
    OrganizationAddressSchema,
    OrganizationResponseSchema,
    OrganizationSchema,
    PenaltyAnalyticsResponseSchema,
    PenaltyLogCreateSchema,
    PenaltyLogUpdateSchema,
    ContraventionTypeEnum,
)
from lcfs.db.models.organization.OrganizationStatus import (
    OrganizationStatus,
    OrgStatusEnum,
)
from lcfs.web.api.base import PaginationRequestSchema, FilterModel
from lcfs.db.models.user.Role import RoleEnum
from unittest.mock import patch
from pydantic import ValidationError


def create_mock_org_status(status_enum: OrgStatusEnum):
    mock_status = MagicMock(spec=OrganizationStatus)
    mock_status.organization_status_id = 1
    mock_status.status = status_enum
    mock_status.description = f"{status_enum.value} status"
    return mock_status


@pytest.fixture
def mock_repo():
    return MagicMock()


@pytest.fixture
def mock_transaction_repo():
    return MagicMock()


@pytest.fixture
def organizations_service(mock_repo, mock_transaction_repo):
    service = OrganizationsService()
    service.repo = mock_repo
    service.transaction_repo = mock_transaction_repo
    service.notification_service = AsyncMock()
    return service


def mock_org_type(type_id=1, is_bceid_user=True, display_order=1):
    return MagicMock(
        organization_type_id=type_id,
        is_bceid_user=is_bceid_user,
        display_order=display_order,
    )


def mock_association_repo_methods(mock_repo, type_ids=(1,)):
    """Mocks for the #4565 org-type/available-role association flow."""
    mock_repo.get_organization_types_by_ids = AsyncMock(
        return_value=[mock_org_type(type_id) for type_id in type_ids]
    )
    mock_repo.set_organization_types = AsyncMock()
    mock_repo.get_role_ids_by_enums = AsyncMock(return_value={})
    mock_repo.get_available_role_ids = AsyncMock(return_value=set())
    mock_repo.set_available_roles = AsyncMock()
    mock_repo.delete_user_roles_for_org = AsyncMock(return_value=[])
    mock_repo.get_organization_response = AsyncMock(
        return_value=MagicMock(organization_id=1)
    )


def _address(street="1 Test Street", city="Test City", postal="V1A 1A1"):
    return {
        "name": "Test Org",
        "street_address": street,
        "city": city,
        "postalCode_zipCode": postal,
        "province_state": "BC",
        "country": "Canada",
    }


@pytest.mark.parametrize(
    "keys,expected",
    [
        (["fuel_producer"], True),
        (["lcjfip"], True),
        (["fuel_producer", "lcjfip"], True),
        (["fuel_producer", "exempted_supplier"], False),
        (["lcjfip", "fuel_supplier"], False),
        ([], False),
    ],
)
def test_special_address_type_selection(keys, expected):
    types = [SimpleNamespace(org_type=key) for key in keys]
    assert OrganizationsService._requires_special_address(types) is expected


def test_response_schemas_accept_legacy_phone_and_postal_code():
    org = {
        "organization_id": 1,
        "name": "Test Org",
        "operating_name": "Test Org",
        "organization_status_id": 1,
        "has_early_issuance": False,
        "phone": "legacy / phone",
        "org_address": _address(postal="legacy/postal"),
        "org_attorney_address": _address(postal="legacy/postal"),
    }
    assert OrganizationSchema.model_validate(org).phone == "legacy / phone"
    response = OrganizationResponseSchema.model_validate(org)
    assert response.org_address.postalCode_zipCode == "legacy/postal"
    assert response.org_attorney_address.postalCode_zipCode == "legacy/postal"


def test_response_serializes_minimal_accepted_addresses():
    minimal = {
        "street_address": "1 Test Street",
        "city": "Test City",
        "postalCode_zipCode": "V1A 1A1",
    }
    data = OrganizationCreateSchema(
        name="Test Org",
        operating_name="Test Org",
        organization_status_id=1,
        has_early_issuance=False,
        organization_type_ids=[3],
        email="test@example.com",
        address=minimal,
        attorney_address=minimal,
    )
    response = OrganizationResponseSchema.model_validate(
        {
            "organization_id": 1,
            "name": data.name,
            "operating_name": data.operating_name,
            "organization_status_id": 1,
            "has_early_issuance": False,
            "org_address": data.address.model_dump(),
            "org_attorney_address": data.attorney_address.model_dump(),
        }
    )
    assert response.org_address.name is None
    assert response.org_address.province_state is None
    assert response.org_attorney_address.country is None
    assert (
        response.model_dump()["org_attorney_address"]["postalCode_zipCode"] == "V1A 1A1"
    )


def test_input_phone_and_postal_validation():
    base = dict(
        name="Test Org",
        operating_name="Test Org",
        organization_status_id=1,
        has_early_issuance=False,
        organization_type_ids=[3],
        email="test@example.com",
    )
    valid = OrganizationCreateSchema(
        **base, phone="+44 20 7946 0958", attorney_address=_address(postal="A" * 30)
    )
    assert valid.attorney_address.postalCode_zipCode == "A" * 30
    with pytest.raises(ValidationError):
        OrganizationCreateSchema(**base, phone="invalid!")
    with pytest.raises(ValidationError):
        OrganizationCreateSchema(**base, attorney_address=_address(postal="A" * 31))
    with pytest.raises(ValidationError):
        OrganizationCreateSchema(**base, address=_address(postal="SW1A 2AA"))


@pytest.mark.anyio
@pytest.mark.parametrize(
    "org_type,is_bceid", [("fuel_producer", False), ("lcjfip", True)]
)
async def test_create_special_org_requires_email_and_head_office(
    organizations_service, mock_repo, org_type, is_bceid
):
    mock_association_repo_methods(mock_repo, (3,))
    mock_repo.get_organization_types_by_ids = AsyncMock(
        return_value=[
            SimpleNamespace(
                organization_type_id=3,
                org_type=org_type,
                is_bceid_user=is_bceid,
                display_order=1,
            )
        ]
    )
    base = dict(
        name="Test Org",
        operating_name="Test Org",
        organization_status_id=1,
        has_early_issuance=False,
        organization_type_ids=[3],
    )
    with pytest.raises(ValueError, match="Email is required"):
        await organizations_service.create_organization(
            OrganizationCreateSchema(**base, attorney_address=_address())
        )
    with pytest.raises(ValueError, match="Head office address"):
        await organizations_service.create_organization(
            OrganizationCreateSchema(
                **base, email="test@example.com", attorney_address={}
            )
        )
    mock_repo.create_organization = AsyncMock(return_value=MagicMock(organization_id=1))
    mock_repo.update_early_issuance_by_year = AsyncMock()
    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        await organizations_service.create_organization(
            OrganizationCreateSchema(
                **base, email="test@example.com", attorney_address=_address()
            )
        )
    created = mock_repo.create_organization.await_args.args[0]
    assert created.org_address is None
    assert created.org_attorney_address.street_address == "1 Test Street"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "address", [{}, _address(street=""), _address(city=None), _address(postal=None)]
)
async def test_create_and_update_bceid_reject_incomplete_service_address(
    organizations_service, mock_repo, address
):
    mock_association_repo_methods(mock_repo)
    base = dict(organization_type_ids=[1], has_early_issuance=False)
    create = OrganizationCreateSchema(
        **base,
        name="Test Org",
        operating_name="Test Org",
        email="test@example.com",
        organization_status_id=1,
        address=address,
    )
    with pytest.raises(ValueError, match="Address is required"):
        await organizations_service.create_organization(create)
    mock_repo.get_organization = AsyncMock(return_value=MagicMock())
    with pytest.raises(ValueError, match="Address is required"):
        await organizations_service.update_organization(
            1, OrganizationUpdateSchema(**base, address=address)
        )


@pytest.mark.anyio
async def test_mixed_bceid_create_preserves_attorney_address_requirement(
    organizations_service, mock_repo
):
    mock_association_repo_methods(mock_repo, (1, 3))
    mock_repo.get_organization_types_by_ids = AsyncMock(
        return_value=[
            SimpleNamespace(
                organization_type_id=1,
                org_type="fuel_supplier",
                is_bceid_user=True,
                display_order=1,
            ),
            SimpleNamespace(
                organization_type_id=3,
                org_type="fuel_producer",
                is_bceid_user=False,
                display_order=2,
            ),
        ]
    )
    with pytest.raises(ValueError, match="Attorney address is required"):
        await organizations_service.create_organization(
            OrganizationCreateSchema(
                name="Test Org",
                operating_name="Test Org",
                email="test@example.com",
                organization_status_id=1,
                organization_type_ids=[1, 3],
                has_early_issuance=False,
                address=_address(),
            )
        )


@pytest.mark.anyio
@pytest.mark.parametrize("existing_address", [None, _address(postal=None)])
async def test_role_withdrawal_preserves_omitted_legacy_service_address(
    organizations_service, mock_repo, existing_address
):
    organization = _listed_organization()
    organization.org_address = (
        SimpleNamespace(**existing_address) if existing_address else None
    )
    organization.org_attorney_address = None
    org_type = SimpleNamespace(
        organization_type_id=1,
        org_type="fuel_supplier",
        is_bceid_user=True,
        display_order=1,
    )
    organization.org_types = [org_type]
    _prepare_update_repo(mock_repo, organization)
    mock_repo.get_organization_types_by_ids = AsyncMock(return_value=[org_type])
    mock_repo.get_role_ids_by_enums = AsyncMock(
        return_value={
            RoleEnum.TRANSFER: 10,
            RoleEnum.COMPLIANCE_REPORTING: 20,
        }
    )
    mock_repo.get_available_role_ids = AsyncMock(return_value={10, 20})
    original_address = organization.org_address

    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        await organizations_service.update_organization(
            1,
            OrganizationUpdateSchema(
                has_early_issuance=False,
                organization_type_ids=[1],
                available_roles=["Compliance Reporting"],
            ),
        )

    assert organization.org_address is original_address
    mock_repo.set_available_roles.assert_awaited_once_with(1, [20])
    mock_repo.delete_user_roles_for_org.assert_awaited_once_with(1, [10])


@pytest.mark.anyio
@pytest.mark.parametrize(
    "previous_key,previous_bceid,new_key,new_bceid,error",
    [
        ("exempted_supplier", False, "fuel_supplier", True, "Address is required"),
        ("lcjfip", True, "fuel_supplier", True, "Address is required"),
        ("fuel_supplier", True, "fuel_producer", False, "Head office address"),
    ],
)
async def test_type_change_enforces_newly_required_addresses(
    organizations_service,
    mock_repo,
    previous_key,
    previous_bceid,
    new_key,
    new_bceid,
    error,
):
    organization = _listed_organization()
    organization.org_types = [
        SimpleNamespace(
            org_type=previous_key,
            is_bceid_user=previous_bceid,
        )
    ]
    organization.org_address = None
    organization.org_attorney_address = None
    _prepare_update_repo(mock_repo, organization)
    mock_repo.get_organization_types_by_ids = AsyncMock(
        return_value=[
            SimpleNamespace(
                organization_type_id=2,
                org_type=new_key,
                is_bceid_user=new_bceid,
                display_order=1,
            )
        ]
    )
    with pytest.raises(ValueError, match=error):
        await organizations_service.update_organization(
            1,
            OrganizationUpdateSchema(
                has_early_issuance=False,
                organization_type_ids=[2],
            ),
        )
    mock_repo.update_organization.assert_not_awaited()


@pytest.mark.anyio
@pytest.mark.parametrize("address", [{}, None])
async def test_update_special_org_clears_service_address_without_losing_head_office(
    organizations_service, mock_repo, address
):
    organization = _listed_organization()
    organization.org_address = MagicMock()
    organization.org_attorney_address = SimpleNamespace(**_address())
    _prepare_update_repo(mock_repo, organization)
    mock_repo.get_organization_types_by_ids = AsyncMock(
        return_value=[
            SimpleNamespace(
                organization_type_id=1,
                org_type="lcjfip",
                is_bceid_user=True,
                display_order=1,
            )
        ]
    )
    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        await organizations_service.update_organization(
            1,
            OrganizationUpdateSchema(
                has_early_issuance=False, organization_type_ids=[1], address=address
            ),
        )
    assert organization.org_address is None
    assert organization.org_attorney_address.street_address == "1 Test Street"


@pytest.mark.anyio
@pytest.mark.parametrize("head_office", [None, {}, _address(city="")])
async def test_update_special_org_rejects_explicitly_missing_head_office(
    organizations_service, mock_repo, head_office
):
    organization = _listed_organization()
    organization.org_attorney_address = SimpleNamespace(**_address())
    _prepare_update_repo(mock_repo, organization)
    mock_repo.get_organization_types_by_ids = AsyncMock(
        return_value=[
            SimpleNamespace(
                organization_type_id=1,
                org_type="fuel_producer",
                is_bceid_user=False,
                display_order=1,
            )
        ]
    )
    with pytest.raises(ValueError, match="Head office address"):
        await organizations_service.update_organization(
            1,
            OrganizationUpdateSchema(
                has_early_issuance=False,
                organization_type_ids=[1],
                attorney_address=head_office,
            ),
        )


@pytest.mark.anyio
async def test_update_special_org_preserves_omitted_addresses(
    organizations_service, mock_repo
):
    organization = _listed_organization()
    organization.phone = "legacy / phone"
    service_address = organization.org_address = SimpleNamespace(**_address())
    head_office = organization.org_attorney_address = SimpleNamespace(**_address())
    _prepare_update_repo(mock_repo, organization)
    mock_repo.get_organization_types_by_ids = AsyncMock(
        return_value=[
            SimpleNamespace(
                organization_type_id=1,
                org_type="fuel_producer",
                is_bceid_user=False,
                display_order=1,
            )
        ]
    )
    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        await organizations_service.update_organization(
            1,
            OrganizationUpdateSchema(
                has_early_issuance=False, organization_type_ids=[1]
            ),
        )
    assert organization.org_address is service_address
    assert organization.org_attorney_address is head_office
    assert organization.phone == "legacy / phone"


@pytest.mark.anyio
@pytest.mark.parametrize("changed", [None, "phone", "address", "attorney_address"])
async def test_update_preserves_unchanged_legacy_formats_and_rejects_changes(
    organizations_service, mock_repo, changed
):
    organization = _listed_organization()
    organization.phone = "legacy / phone"
    organization.org_address = SimpleNamespace(**_address(postal="old/postal"))
    organization.org_attorney_address = SimpleNamespace(
        **_address(postal="legacy/postal")
    )
    _prepare_update_repo(mock_repo, organization)
    mock_repo.get_organization_address = AsyncMock(
        return_value=organization.org_address
    )
    mock_repo.get_organization_attorney_address = AsyncMock(
        return_value=organization.org_attorney_address
    )
    mock_repo.get_organization_types_by_ids = AsyncMock(
        return_value=[
            SimpleNamespace(
                organization_type_id=1,
                org_type="fuel_producer",
                is_bceid_user=False,
                display_order=1,
            )
        ]
    )
    payload = dict(
        has_early_issuance=False,
        organization_type_ids=[1],
        phone=organization.phone,
        address=_address(postal="old/postal"),
        attorney_address=_address(postal="legacy/postal"),
    )
    if changed == "phone":
        payload["phone"] = "changed/invalid"
    elif changed:
        payload[changed]["postalCode_zipCode"] = "changed/invalid"
    update = OrganizationUpdateSchema(**payload)
    if changed:
        with pytest.raises(ValueError):
            await organizations_service.update_organization(1, update)
        mock_repo.update_organization.assert_not_awaited()
    else:
        with patch(
            "lcfs.web.api.organizations.services.FastAPICache.clear",
            new_callable=AsyncMock,
        ):
            await organizations_service.update_organization(1, update)
        assert organization.phone == "legacy / phone"
        assert organization.org_address.postalCode_zipCode == "old/postal"
        assert organization.org_attorney_address.postalCode_zipCode == "legacy/postal"
        OrganizationResponseSchema.model_validate(
            {
                "organization_id": 1,
                "name": "Test Org",
                "operating_name": "Test Org",
                "organization_status_id": 1,
                "has_early_issuance": False,
                "phone": organization.phone,
                "org_address": organization.org_address,
                "org_attorney_address": organization.org_attorney_address,
            }
        )


@pytest.fixture
def penalty_service(mock_repo):
    service = OrganizationPenaltyService()
    service.repo = mock_repo
    return service


@pytest.fixture
def link_key_service(mock_repo):
    service = OrganizationLinkKeyService()
    service.repo = mock_repo
    return service


@pytest.mark.anyio
async def test_get_organization_names_with_statuses(organizations_service, mock_repo):
    """Test get_organization_names with specific statuses parameter"""

    # Mock data that would be returned from the repository
    mock_org_data = [
        {
            "organization_id": 1,
            "name": "Test Org 1",
            "operating_name": "Test Operating 1",
            "total_balance": 1000,
            "reserved_balance": 100,
            "status": create_mock_org_status(OrgStatusEnum.Registered),
        },
        {
            "organization_id": 2,
            "name": "Test Org 2",
            "operating_name": "Test Operating 2",
            "total_balance": 2000,
            "reserved_balance": 200,
            "status": create_mock_org_status(OrgStatusEnum.Unregistered),
        },
    ]

    # Mock the repository method
    mock_repo.get_organization_names = AsyncMock(return_value=mock_org_data)

    # Test with specific statuses
    statuses = ["Registered", "Unregistered"]
    result = await organizations_service.get_organization_names(
        order_by=("name", "asc"), statuses=statuses
    )

    # Verify the repository was called with the right conditions
    mock_repo.get_organization_names.assert_called_once()
    call_args = mock_repo.get_organization_names.call_args
    conditions = call_args[0][0]  # First positional argument
    order_by = call_args[0][1]  # Second positional argument

    # Verify that status filtering conditions were created
    assert len(conditions) == 1
    assert order_by == ("name", "asc")

    # Verify the result structure
    assert len(result) == 2
    assert all(isinstance(org, OrganizationSummaryResponseSchema) for org in result)
    assert result[0].organization_id == 1
    assert result[0].name == "Test Org 1"
    assert result[1].organization_id == 2
    assert result[1].name == "Test Org 2"


@pytest.mark.anyio
async def test_get_organization_names_registered_status(
    organizations_service, mock_repo
):
    """Test get_organization_names with registered status"""

    mock_org_data = [
        {
            "organization_id": 1,
            "name": "Registered Org",
            "operating_name": "Registered Operating",
            "total_balance": 1000,
            "reserved_balance": 100,
            "status": create_mock_org_status(OrgStatusEnum.Registered),
        }
    ]

    mock_repo.get_organization_names = AsyncMock(return_value=mock_org_data)

    # Test with registered status
    result = await organizations_service.get_organization_names(
        order_by=("name", "asc"), statuses=["Registered"]
    )

    # Verify the repository was called
    mock_repo.get_organization_names.assert_called_once()
    call_args = mock_repo.get_organization_names.call_args
    conditions = call_args[0][0]

    # Should have one condition for registered status
    assert len(conditions) == 1

    # Verify result
    assert len(result) == 1
    assert result[0].name == "Registered Org"


@pytest.mark.anyio
async def test_get_organization_names_no_statuses_filter(
    organizations_service, mock_repo
):
    """Test get_organization_names with no statuses (all organizations)"""

    mock_org_data = [
        {
            "organization_id": 1,
            "name": "Any Status Org",
            "operating_name": "Any Operating",
            "total_balance": 1000,
            "reserved_balance": 100,
            "status": create_mock_org_status(OrgStatusEnum.Registered),
        }
    ]

    mock_repo.get_organization_names = AsyncMock(return_value=mock_org_data)

    # Test with no filtering
    result = await organizations_service.get_organization_names(
        order_by=("name", "asc"), statuses=None
    )

    # Verify the repository was called
    mock_repo.get_organization_names.assert_called_once()
    call_args = mock_repo.get_organization_names.call_args
    conditions = call_args[0][0]

    # Should have no conditions (empty list)
    assert len(conditions) == 0

    # Verify result
    assert len(result) == 1
    assert result[0].name == "Any Status Org"


@pytest.mark.anyio
async def test_get_organization_names_invalid_statuses(
    organizations_service, mock_repo
):
    """Test get_organization_names filters out invalid statuses"""

    mock_org_data = []
    mock_repo.get_organization_names = AsyncMock(return_value=mock_org_data)

    # Test with invalid statuses mixed with valid ones
    statuses = ["Registered", "InvalidStatus", "Unregistered", "AnotherInvalid"]
    result = await organizations_service.get_organization_names(
        order_by=("name", "asc"), statuses=statuses
    )
    mock_repo.get_organization_names.assert_called_once()
    assert isinstance(result, list)


@pytest.mark.anyio
async def test_get_organization_names_passes_org_filters(
    organizations_service, mock_repo
):
    """Ensure org-level filters are forwarded to the repository."""

    mock_org_data = [
        {
            "organization_id": 3,
            "name": "Filtered Org",
            "operating_name": "Filtered Operating",
            "total_balance": 1500,
            "reserved_balance": 300,
            "status": create_mock_org_status(OrgStatusEnum.Registered),
        }
    ]

    mock_repo.get_organization_names = AsyncMock(return_value=mock_org_data)

    org_filters = {"name": ["Filtered Org"], "registration_number": ["12345"]}
    await organizations_service.get_organization_names(
        order_by=("name", "asc"),
        statuses=None,
        org_filters=org_filters,
    )

    _, _, _, forwarded_filters = mock_repo.get_organization_names.call_args[0]
    assert forwarded_filters == org_filters


@pytest.mark.anyio
async def test_get_penalty_analytics_aggregates_values(
    penalty_service, mock_repo
):
    """Ensure penalty analytics aggregates automatic and discretionary penalties correctly."""

    summaries = [
        {
            "compliance_period_id": 1,
            "compliance_year": "2023",
            "line_11_penalty_gasoline": 100.0,
            "line_11_penalty_diesel": 50.0,
            "line_11_penalty_jet_fuel": None,
            "line_21_penalty_payable": 200.0,
            "penalty_override_enabled": False,
            "renewable_penalty_override": None,
            "low_carbon_penalty_override": None,
        },
        {
            "compliance_period_id": 2,
            "compliance_year": "2024",
            "line_11_penalty_gasoline": 10.0,
            "line_11_penalty_diesel": 20.0,
            "line_11_penalty_jet_fuel": 30.0,
            "line_21_penalty_payable": 40.0,
            "penalty_override_enabled": True,
            "renewable_penalty_override": 500.0,
            "low_carbon_penalty_override": 700.0,
        },
    ]

    penalty_logs = [
        {
            "penalty_log_id": 11,
            "compliance_period_id": 1,
            "compliance_year": "2023",
            "contravention_type": "Single contravention",
            "offence_history": True,
            "deliberate": False,
            "efforts_to_correct": False,
            "economic_benefit_derived": True,
            "efforts_to_prevent_recurrence": False,
            "notes": "Test note",
            "penalty_amount": Decimal("1000.50"),
        },
        {
            "penalty_log_id": 12,
            "compliance_period_id": 2,
            "compliance_year": "2024",
            "contravention_type": "Continuous contravention",
            "offence_history": False,
            "deliberate": True,
            "efforts_to_correct": True,
            "economic_benefit_derived": False,
            "efforts_to_prevent_recurrence": True,
            "notes": None,
            "penalty_amount": Decimal("200.00"),
        },
    ]

    mock_repo.get_penalty_analytics_data = AsyncMock(
        return_value=(summaries, penalty_logs)
    )

    result = await penalty_service.get_penalty_analytics(organization_id=123)

    assert isinstance(result, PenaltyAnalyticsResponseSchema)
    assert len(result.yearly_penalties) == 2
    assert result.yearly_penalties[0].compliance_year == 2023
    assert result.yearly_penalties[0].auto_renewable == pytest.approx(150.0)
    assert result.yearly_penalties[1].auto_low_carbon == pytest.approx(700.0)

    assert result.totals.auto_renewable == pytest.approx(650.0)
    assert result.totals.auto_low_carbon == pytest.approx(900.0)
    assert result.totals.total_automatic == pytest.approx(1550.0)
    assert result.totals.discretionary == pytest.approx(1200.5)
    assert result.totals.total == pytest.approx(2750.5)

    assert len(result.penalty_logs) == 2
    assert result.penalty_logs[0].penalty_amount == pytest.approx(1000.5)
    assert result.penalty_logs[1].contravention_type == "Continuous contravention"


@pytest.mark.anyio
async def test_get_penalty_analytics_uses_persisted_line_11_total(
    penalty_service, mock_repo
):
    summaries = [
        {
            "compliance_period_id": 1,
            "compliance_year": "2025",
            "line_11_penalty_gasoline": 0.0,
            "line_11_penalty_diesel": 0.0,
            "line_11_penalty_jet_fuel": 0.0,
            "line_11_penalty_payable": 18000.0,
            "line_21_penalty_payable": 0.0,
            "penalty_override_enabled": False,
            "renewable_penalty_override": None,
            "low_carbon_penalty_override": None,
        }
    ]

    mock_repo.get_penalty_analytics_data = AsyncMock(return_value=(summaries, []))

    result = await penalty_service.get_penalty_analytics(organization_id=123)

    assert result.yearly_penalties[0].auto_renewable == pytest.approx(18000.0)
    assert result.yearly_penalties[0].total_automatic == pytest.approx(18000.0)
    assert result.totals.auto_renewable == pytest.approx(18000.0)
    assert result.totals.total == pytest.approx(18000.0)


@pytest.mark.anyio
async def test_get_penalty_analytics_includes_assessment_details(
    penalty_service, mock_repo
):
    assessed_date = datetime(2026, 4, 15, 17, 30, tzinfo=timezone.utc)
    summaries = [
        {
            "compliance_period_id": 1,
            "compliance_year": "2025",
            "report_status": "Assessed",
            "assessed_date": assessed_date,
            "line_11_penalty_payable": 18000.0,
            "line_21_penalty_payable": 0.0,
            "penalty_override_enabled": False,
        }
    ]
    mock_repo.get_penalty_analytics_data = AsyncMock(return_value=(summaries, []))

    result = await penalty_service.get_penalty_analytics(organization_id=123)

    assert result.yearly_penalties[0].report_status == "Assessed"
    assert result.yearly_penalties[0].assessed_date == assessed_date


@pytest.mark.anyio
async def test_get_penalty_analytics_uses_zero_for_empty_enabled_overrides(
    penalty_service, mock_repo
):
    summaries = [
        {
            "compliance_period_id": 1,
            "compliance_year": "2025",
            "line_11_penalty_payable": 18000.0,
            "line_21_penalty_payable": 12500.0,
            "penalty_override_enabled": True,
            "renewable_penalty_override": None,
            "low_carbon_penalty_override": None,
        }
    ]
    mock_repo.get_penalty_analytics_data = AsyncMock(return_value=(summaries, []))

    result = await penalty_service.get_penalty_analytics(organization_id=123)

    assert result.yearly_penalties[0].auto_renewable == 0
    assert result.yearly_penalties[0].auto_low_carbon == 0
    assert result.yearly_penalties[0].total_automatic == 0


@pytest.mark.anyio
async def test_get_penalty_analytics_uses_line_21_penalty_payable(
    penalty_service, mock_repo
):
    summaries = [
        {
            "compliance_period_id": 1,
            "compliance_year": "2025",
            "line_11_penalty_gasoline": 0.0,
            "line_11_penalty_diesel": 0.0,
            "line_11_penalty_jet_fuel": 0.0,
            "line_11_penalty_payable": 0.0,
            "line_21_penalty_payable": 12500.0,
            "penalty_override_enabled": False,
            "renewable_penalty_override": None,
            "low_carbon_penalty_override": None,
        }
    ]

    mock_repo.get_penalty_analytics_data = AsyncMock(return_value=(summaries, []))

    result = await penalty_service.get_penalty_analytics(organization_id=123)

    assert result.yearly_penalties[0].auto_low_carbon == pytest.approx(12500.0)
    assert result.yearly_penalties[0].total_automatic == pytest.approx(12500.0)
    assert result.totals.auto_low_carbon == pytest.approx(12500.0)
    assert result.totals.total == pytest.approx(12500.0)


@pytest.mark.anyio
async def test_get_penalty_logs_paginated(penalty_service, mock_repo):
    pagination = PaginationRequestSchema(page=2, size=5, filters=[], sort_orders=[])

    mock_repo.get_penalty_logs_paginated = AsyncMock(
        return_value=
        (
            [
                {
                    "penalty_log_id": 12,
                    "compliance_period_id": 7,
                    "compliance_year": "2024",
                    "contravention_type": "Single contravention",
                    "offence_history": True,
                    "deliberate": False,
                    "efforts_to_correct": True,
                    "economic_benefit_derived": False,
                    "efforts_to_prevent_recurrence": True,
                    "notes": "Sample",
                    "penalty_amount": Decimal("250.00"),
                }
            ],
            1,
        )
    )

    result = await penalty_service.get_penalty_logs_paginated(
        organization_id=99, pagination=pagination
    )

    assert result.pagination.page == 2
    assert result.pagination.size == 5
    assert result.pagination.total == 1
    assert result.penalty_logs[0].penalty_log_id == 12
    assert result.penalty_logs[0].penalty_amount == pytest.approx(250.0)


@pytest.mark.anyio
async def test_create_penalty_log(penalty_service, mock_repo):
    payload = PenaltyLogCreateSchema(
        compliance_period_id=10,
        contravention_type=ContraventionTypeEnum.SINGLE,
        offence_history=True,
        deliberate=False,
        efforts_to_correct=True,
        economic_benefit_derived=False,
        efforts_to_prevent_recurrence=False,
        notes="Test",
        penalty_amount=Decimal("123.45"),
    )

    penalty_model = SimpleNamespace(
        penalty_log_id=1,
        compliance_period_id=10,
        compliance_period=SimpleNamespace(description="2024"),
        contravention_type=ContraventionTypeEnum.SINGLE.value,
        offence_history=True,
        deliberate=False,
        efforts_to_correct=True,
        economic_benefit_derived=False,
        efforts_to_prevent_recurrence=False,
        notes="Test",
        penalty_amount=Decimal("123.45"),
    )

    mock_repo.create_penalty_log = AsyncMock(return_value=penalty_model)

    result = await penalty_service.create_penalty_log(1, payload)

    assert result.penalty_log_id == 1
    assert result.compliance_year == "2024"
    mock_repo.create_penalty_log.assert_awaited_once()


@pytest.mark.anyio
async def test_update_penalty_log(penalty_service, mock_repo):
    payload = PenaltyLogUpdateSchema(
        compliance_period_id=11,
        contravention_type=ContraventionTypeEnum.CONTINUOUS,
        offence_history=False,
        deliberate=True,
        efforts_to_correct=False,
        economic_benefit_derived=True,
        efforts_to_prevent_recurrence=True,
        notes="Updated",
        penalty_amount=Decimal("500.00"),
    )

    existing = SimpleNamespace(
        penalty_log_id=2,
        compliance_period_id=10,
        compliance_period=SimpleNamespace(description="2023"),
        contravention_type=ContraventionTypeEnum.SINGLE.value,
        offence_history=True,
        deliberate=False,
        efforts_to_correct=True,
        economic_benefit_derived=False,
        efforts_to_prevent_recurrence=False,
        notes="Old",
        penalty_amount=Decimal("120.00"),
    )

    updated = SimpleNamespace(
        penalty_log_id=2,
        compliance_period_id=11,
        compliance_period=SimpleNamespace(description="2024"),
        contravention_type=ContraventionTypeEnum.CONTINUOUS.value,
        offence_history=False,
        deliberate=True,
        efforts_to_correct=False,
        economic_benefit_derived=True,
        efforts_to_prevent_recurrence=True,
        notes="Updated",
        penalty_amount=Decimal("500.00"),
    )

    mock_repo.get_penalty_log_by_id = AsyncMock(return_value=existing)
    mock_repo.update_penalty_log = AsyncMock(return_value=updated)

    result = await penalty_service.update_penalty_log(1, 2, payload)

    assert result.penalty_log_id == 2
    assert result.contravention_type == ContraventionTypeEnum.CONTINUOUS.value
    assert result.penalty_amount == pytest.approx(500.0)
    mock_repo.get_penalty_log_by_id.assert_awaited_once()
    mock_repo.update_penalty_log.assert_awaited_once()


@pytest.mark.anyio
async def test_delete_penalty_log(penalty_service, mock_repo):
    existing = SimpleNamespace(penalty_log_id=3)
    mock_repo.get_penalty_log_by_id = AsyncMock(return_value=existing)
    mock_repo.delete_penalty_log = AsyncMock(return_value=True)

    result = await penalty_service.delete_penalty_log(1, 3)

    assert result is None
    mock_repo.delete_penalty_log.assert_awaited_once_with(1, 3)


@pytest.mark.anyio
async def test_create_organization_ignores_early_issuance(
    organizations_service, mock_repo
):
    """Early issuance is no longer set through the generic create endpoint."""
    create_data = OrganizationCreateSchema(
        name="Test Org",
        operating_name="Test Op Org",
        email="test@test.com",
        phone="1234567890",
        edrms_record="12345",
        organization_status_id=1,
        organization_type_ids=[1],
        address=OrganizationAddressSchema(
            name="Test Org",
            street_address="123 Main St",
            city="Anytown",
            postalCode_zipCode="12345",
            provinceState="BC",
            country="Canada",
        ),
        attorney_address=OrganizationAddressSchema(
            name="Test Org",
            street_address="456 Law St",
            city="Legaltown",
            postalCode_zipCode="67890",
            provinceState="BC",
            country="Canada",
        ),
        has_early_issuance=True,
    )

    mock_repo.create_organization = AsyncMock(return_value=MagicMock(organization_id=1))
    mock_repo.update_early_issuance_by_year = AsyncMock()
    mock_association_repo_methods(mock_repo)

    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        await organizations_service.create_organization(create_data, user=MagicMock())

    mock_repo.update_early_issuance_by_year.assert_not_called()


@pytest.mark.anyio
async def test_update_organization_ignores_early_issuance(
    organizations_service, mock_repo
):
    """A generic update cannot change early issuance, whoever sends it."""
    update_data = OrganizationUpdateSchema(
        has_early_issuance=True,
        organization_type_ids=[1],
        address={
            "name": "Test Org",
            "streetAddress": "123 Main St",
            "city": "Anytown",
            "postalcodeZipcode": "12345",
            "provinceState": "BC",
            "country": "Canada",
        },
        attorney_address={
            "name": "Test Org",
            "streetAddress": "456 Law St",
            "city": "Legaltown",
            "postalcodeZipcode": "67890",
            "provinceState": "BC",
            "country": "Canada",
        },
    )

    mock_repo.get_organization = AsyncMock(
        return_value=MagicMock(
            organization_address_id=1, organization_attorney_address_id=1
        )
    )
    mock_repo.get_organization_address = AsyncMock(return_value=MagicMock())
    mock_repo.get_organization_attorney_address = AsyncMock(return_value=MagicMock())
    mock_repo.get_current_year_early_issuance = AsyncMock(return_value=False)
    mock_repo.update_early_issuance_by_year = AsyncMock()
    mock_repo.update_organization = AsyncMock()
    mock_association_repo_methods(mock_repo)

    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        await organizations_service.update_organization(
            1, update_data, user=MagicMock()
        )

    mock_repo.update_early_issuance_by_year.assert_not_called()


@pytest.mark.anyio
@pytest.mark.parametrize("role", [RoleEnum.COMPLIANCE_MANAGER, RoleEnum.DIRECTOR])
async def test_update_early_issuance_allowed_roles(
    organizations_service, mock_repo, role
):
    mock_repo.get_organization = AsyncMock(return_value=MagicMock())
    mock_repo.get_current_year_early_issuance = AsyncMock(return_value=False)
    mock_repo.update_early_issuance_by_year = AsyncMock()
    mock_repo.get_organization_response = AsyncMock(return_value="response")
    user = MagicMock(role_names=[RoleEnum.GOVERNMENT, role])

    with patch(
        "lcfs.utils.constants.LCFS_Constants.get_current_compliance_year",
        return_value="2026",
    ), patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        result = await organizations_service.update_early_issuance(1, True, user)

    assert result == "response"
    mock_repo.update_early_issuance_by_year.assert_awaited_once_with(
        1, "2026", True, user
    )


@pytest.mark.anyio
@pytest.mark.parametrize(
    "roles",
    [
        [RoleEnum.GOVERNMENT, RoleEnum.ANALYST],
        [RoleEnum.GOVERNMENT, RoleEnum.ADMINISTRATOR],
        [RoleEnum.SUPPLIER],
        [],
    ],
)
async def test_update_early_issuance_denied_for_other_roles(
    organizations_service, mock_repo, roles
):
    mock_repo.update_early_issuance_by_year = AsyncMock()
    user = MagicMock(role_names=roles)

    with pytest.raises(HTTPException) as exc:
        await organizations_service.update_early_issuance(1, True, user)

    assert exc.value.status_code == 403
    mock_repo.update_early_issuance_by_year.assert_not_called()


@pytest.mark.anyio
async def test_update_early_issuance_unchanged_value_is_a_noop(
    organizations_service, mock_repo
):
    mock_repo.get_organization = AsyncMock(return_value=MagicMock())
    mock_repo.get_current_year_early_issuance = AsyncMock(return_value=True)
    mock_repo.update_early_issuance_by_year = AsyncMock()
    mock_repo.get_organization_response = AsyncMock(return_value="response")
    user = MagicMock(role_names=[RoleEnum.DIRECTOR])

    await organizations_service.update_early_issuance(1, True, user)

    mock_repo.update_early_issuance_by_year.assert_not_called()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "role", [RoleEnum.ANALYST, RoleEnum.COMPLIANCE_MANAGER, RoleEnum.DIRECTOR]
)
async def test_update_representative_agreement_allowed_roles(
    organizations_service, mock_repo, role
):
    organization = MagicMock()
    mock_repo.get_organization = AsyncMock(return_value=organization)
    mock_repo.update_organization = AsyncMock()
    mock_repo.get_organization_response = AsyncMock(return_value="response")
    user = MagicMock(role_names=[RoleEnum.GOVERNMENT, role], keycloak_username="u")

    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        result = await organizations_service.update_representative_agreement(
            1, True, "  ABC Environmental Services Ltd.  ", user
        )

    assert result == "response"
    assert organization.has_representative_agreement is True
    assert (
        organization.representative_organization_name
        == "ABC Environmental Services Ltd."
    )
    mock_repo.update_organization.assert_awaited_once_with(organization)


@pytest.mark.anyio
async def test_update_representative_agreement_clears_name_when_no_agreement(
    organizations_service, mock_repo
):
    organization = MagicMock(representative_organization_name="Old Name")
    mock_repo.get_organization = AsyncMock(return_value=organization)
    mock_repo.update_organization = AsyncMock()
    mock_repo.get_organization_response = AsyncMock(return_value="response")
    user = MagicMock(role_names=[RoleEnum.ANALYST])

    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        await organizations_service.update_representative_agreement(
            1, False, "Old Name", user
        )

    assert organization.has_representative_agreement is False
    assert organization.representative_organization_name is None


@pytest.mark.anyio
@pytest.mark.parametrize("name", [None, "", "   ", "x" * 501])
async def test_update_representative_agreement_validates_name(
    organizations_service, mock_repo, name
):
    mock_repo.get_organization = AsyncMock(return_value=MagicMock())
    mock_repo.update_organization = AsyncMock()
    user = MagicMock(role_names=[RoleEnum.ANALYST])

    with pytest.raises(ValueError):
        await organizations_service.update_representative_agreement(
            1, True, name, user
        )

    mock_repo.update_organization.assert_not_called()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "roles",
    [
        [RoleEnum.GOVERNMENT, RoleEnum.ADMINISTRATOR],
        [RoleEnum.SUPPLIER],
        [],
    ],
)
async def test_update_representative_agreement_denied_for_other_roles(
    organizations_service, mock_repo, roles
):
    mock_repo.update_organization = AsyncMock()
    user = MagicMock(role_names=roles)

    with pytest.raises(HTTPException) as exc:
        await organizations_service.update_representative_agreement(
            1, True, "ABC", user
        )

    assert exc.value.status_code == 403
    mock_repo.update_organization.assert_not_called()


@pytest.mark.anyio
async def test_update_organization_omitting_available_roles_leaves_them_untouched(
    organizations_service, mock_repo
):
    """A PUT that omits availableRoles must not withdraw the org's roles
    (which would also strip them from every user of the organization)."""
    update_data = OrganizationUpdateSchema(
        has_early_issuance=False, organization_type_ids=[1]
    )
    assert update_data.available_roles is None

    mock_repo.get_organization = AsyncMock(
        return_value=MagicMock(
            organization_address_id=1, organization_attorney_address_id=1,
            org_address=SimpleNamespace(**_address()),
        )
    )
    mock_repo.get_current_year_early_issuance = AsyncMock(return_value=False)
    mock_repo.update_early_issuance_by_year = AsyncMock()
    mock_repo.update_organization = AsyncMock()
    mock_association_repo_methods(mock_repo)

    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        await organizations_service.update_organization(1, update_data, user=MagicMock())

    mock_repo.set_organization_types.assert_awaited_once_with(1, [1])
    mock_repo.set_available_roles.assert_not_awaited()
    mock_repo.delete_user_roles_for_org.assert_not_awaited()


@pytest.mark.anyio
async def test_update_organization_with_empty_available_roles_withdraws_all(
    organizations_service, mock_repo
):
    """An explicit empty list is a real instruction: withdraw every role."""
    update_data = OrganizationUpdateSchema(
        has_early_issuance=False, organization_type_ids=[1], available_roles=[]
    )
    assert update_data.available_roles == []

    mock_repo.get_organization = AsyncMock(
        return_value=MagicMock(
            organization_address_id=1, organization_attorney_address_id=1,
            org_address=SimpleNamespace(**_address()),
        )
    )
    mock_repo.get_current_year_early_issuance = AsyncMock(return_value=False)
    mock_repo.update_early_issuance_by_year = AsyncMock()
    mock_repo.update_organization = AsyncMock()
    mock_association_repo_methods(mock_repo)

    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        await organizations_service.update_organization(1, update_data, user=MagicMock())

    mock_repo.set_available_roles.assert_awaited_once_with(1, [])


@pytest.mark.anyio
async def test_create_response_is_rebuilt_after_association_writes(
    organizations_service, mock_repo
):
    """The returned payload must reflect the persisted types and roles, which
    are written after the row-level response was first built."""
    create_data = OrganizationCreateSchema(
        name="Test Org",
        operating_name="Test Op Org",
        email="test@test.com",
        phone="1234567890",
        organization_status_id=1,
        organization_type_ids=[1],
        available_roles=["Transfer"],
        has_early_issuance=False,
        address=OrganizationAddressSchema(
            name="Test Org",
            street_address="123 Main St",
            city="Anytown",
            postalCode_zipCode="12345",
            provinceState="BC",
            country="Canada",
        ),
        attorney_address=OrganizationAddressSchema(
            name="Test Org",
            street_address="456 Law St",
            city="Legaltown",
            postalCode_zipCode="67890",
            provinceState="BC",
            country="Canada",
        ),
    )
    mock_repo.create_organization = AsyncMock(return_value=MagicMock(organization_id=7))
    mock_repo.update_early_issuance_by_year = AsyncMock()
    mock_association_repo_methods(mock_repo)
    mock_repo.get_role_ids_by_enums = AsyncMock(
        return_value={RoleEnum.TRANSFER: 8, RoleEnum.IA_PROPONENT: 13}
    )
    rebuilt = MagicMock(organization_id=7, available_roles=["Transfer"])
    mock_repo.get_organization_response = AsyncMock(return_value=rebuilt)

    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        result = await organizations_service.create_organization(
            create_data, user=MagicMock()
        )

    assert result is rebuilt
    mock_repo.get_organization_response.assert_awaited_once_with(7)


def _listed_organization():
    """An organization with an active credit market listing."""
    org = MagicMock(
        organization_id=1,
        organization_address_id=1,
        organization_attorney_address_id=1,
    )
    org.credit_market_contact_name = "Jane Seller"
    org.credit_market_contact_email = "jane@seller.com"
    org.credit_market_contact_phone = "6045550000"
    org.credit_market_is_seller = True
    org.credit_market_is_buyer = False
    org.credits_to_sell = 250
    org.display_in_credit_market = True
    return org


def _prepare_update_repo(mock_repo, organization):
    mock_repo.get_organization = AsyncMock(return_value=organization)
    mock_repo.get_organization_address = AsyncMock(return_value=MagicMock())
    mock_repo.get_organization_attorney_address = AsyncMock(return_value=MagicMock())
    mock_repo.get_current_year_early_issuance = AsyncMock(return_value=False)
    mock_repo.update_early_issuance_by_year = AsyncMock()
    mock_repo.update_organization = AsyncMock(return_value=organization)
    mock_repo.create_credit_market_audit_log = AsyncMock()
    mock_association_repo_methods(mock_repo)
    mock_repo.get_organization_types_by_ids = AsyncMock(
        return_value=[mock_org_type(1, is_bceid_user=False)]
    )


@pytest.mark.anyio
async def test_update_organization_preserves_credit_market_listing(
    organizations_service, mock_repo
):
    """The generic org edit must not wipe listing fields it was not given."""
    organization = _listed_organization()
    _prepare_update_repo(mock_repo, organization)

    update_data = OrganizationUpdateSchema(
        name="Renamed Org",
        email="org@example.com",
        has_early_issuance=False,
        organization_type_ids=[1],
    )

    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        await organizations_service.update_organization(
            1, update_data, user=MagicMock()
        )

    assert organization.name == "Renamed Org"
    assert organization.credit_market_contact_name == "Jane Seller"
    assert organization.credit_market_contact_email == "jane@seller.com"
    assert organization.credit_market_contact_phone == "6045550000"
    assert organization.credit_market_is_seller is True
    assert organization.credits_to_sell == 250
    assert organization.display_in_credit_market is True
    mock_repo.create_credit_market_audit_log.assert_not_called()


@pytest.mark.anyio
async def test_update_organization_audits_explicit_credit_market_change(
    organizations_service, mock_repo
):
    """Listing fields explicitly sent through the org edit are applied and audited."""
    organization = _listed_organization()
    _prepare_update_repo(mock_repo, organization)

    update_data = OrganizationUpdateSchema(
        has_early_issuance=False,
        organization_type_ids=[1],
        display_in_credit_market=False,
        credits_to_sell=0,
    )
    user = MagicMock()
    user.keycloak_username = "idir.user"

    with patch(
        "lcfs.web.api.organizations.services.FastAPICache.clear", new_callable=AsyncMock
    ):
        await organizations_service.update_organization(1, update_data, user=user)

    assert organization.display_in_credit_market is False
    assert organization.credits_to_sell == 0
    assert organization.credit_market_contact_name == "Jane Seller"
    mock_repo.create_credit_market_audit_log.assert_awaited_once_with(
        organization=organization,
        changed_by="idir.user",
        action="Removed",
        changes={
            "credits_to_sell": {"from": 250, "to": 0},
            "display_in_credit_market": {"from": True, "to": False},
        },
    )


@pytest.mark.anyio
async def test_apply_available_role_changes_removes_withdrawn_roles(
    organizations_service, mock_repo
):
    """Withdrawing a role deletes it from the org's users and cleans up
    notification subscriptions for each affected assignment."""
    from lcfs.db.models.user.Role import RoleEnum

    mock_repo.get_role_ids_by_enums = AsyncMock(
        return_value={
            RoleEnum.TRANSFER: 8,
            RoleEnum.COMPLIANCE_REPORTING: 9,
            RoleEnum.CI_APPLICANT: 12,
            RoleEnum.IA_PROPONENT: 13,
            RoleEnum.IA_SIGNER: 17,
        }
    )
    mock_repo.get_available_role_ids = AsyncMock(return_value={8, 9})
    mock_repo.set_available_roles = AsyncMock()
    mock_repo.delete_user_roles_for_org = AsyncMock(return_value=[(4, 8), (7, 8)])

    await organizations_service._apply_available_role_changes(
        1, ["Compliance Reporting"]
    )

    mock_repo.set_available_roles.assert_awaited_once_with(1, [9])
    mock_repo.delete_user_roles_for_org.assert_awaited_once_with(1, [8])
    notification = organizations_service.notification_service
    assert notification.delete_subscriptions_for_user_role.await_count == 2
    notification.delete_subscriptions_for_user_role.assert_any_await(
        4, RoleEnum.TRANSFER
    )
    notification.delete_subscriptions_for_user_role.assert_any_await(
        7, RoleEnum.TRANSFER
    )


@pytest.mark.anyio
async def test_apply_available_role_changes_ia_proponent_cascades_ia_signer(
    organizations_service, mock_repo
):
    """Withdrawing IA Proponent also strips IA Signer from the org's users."""
    from lcfs.db.models.user.Role import RoleEnum

    mock_repo.get_role_ids_by_enums = AsyncMock(
        return_value={
            RoleEnum.TRANSFER: 8,
            RoleEnum.COMPLIANCE_REPORTING: 9,
            RoleEnum.CI_APPLICANT: 12,
            RoleEnum.IA_PROPONENT: 13,
            RoleEnum.IA_SIGNER: 17,
        }
    )
    mock_repo.get_available_role_ids = AsyncMock(return_value={13})
    mock_repo.set_available_roles = AsyncMock()
    mock_repo.delete_user_roles_for_org = AsyncMock(return_value=[])

    await organizations_service._apply_available_role_changes(1, [])

    mock_repo.set_available_roles.assert_awaited_once_with(1, [])
    deleted_role_ids = mock_repo.delete_user_roles_for_org.call_args[0][1]
    assert sorted(deleted_role_ids) == [13, 17]


@pytest.mark.anyio
async def test_apply_available_role_changes_lcjfip_applicant_cascades_administrator(
    organizations_service, mock_repo
):
    """Withdrawing LCJFIP Applicant also strips LCJFIP Administrator."""
    from lcfs.db.models.user.Role import RoleEnum

    mock_repo.get_role_ids_by_enums = AsyncMock(
        return_value={
            RoleEnum.TRANSFER: 8,
            RoleEnum.COMPLIANCE_REPORTING: 9,
            RoleEnum.CI_APPLICANT: 12,
            RoleEnum.IA_PROPONENT: 13,
            RoleEnum.IA_SIGNER: 17,
            RoleEnum.LCJFIP_APPLICANT: 18,
            RoleEnum.LCJFIP_ADMINISTRATOR: 19,
        }
    )
    mock_repo.get_available_role_ids = AsyncMock(return_value={8, 18})
    mock_repo.set_available_roles = AsyncMock()
    mock_repo.delete_user_roles_for_org = AsyncMock(return_value=[])

    await organizations_service._apply_available_role_changes(1, ["Transfer"])

    mock_repo.set_available_roles.assert_awaited_once_with(1, [8])
    deleted_role_ids = mock_repo.delete_user_roles_for_org.call_args[0][1]
    assert sorted(deleted_role_ids) == [18, 19]


@pytest.mark.anyio
async def test_apply_available_role_changes_no_removal_when_unchanged(
    organizations_service, mock_repo
):
    from lcfs.db.models.user.Role import RoleEnum

    mock_repo.get_role_ids_by_enums = AsyncMock(
        return_value={
            RoleEnum.TRANSFER: 8,
            RoleEnum.COMPLIANCE_REPORTING: 9,
            RoleEnum.CI_APPLICANT: 12,
            RoleEnum.IA_PROPONENT: 13,
            RoleEnum.IA_SIGNER: 17,
        }
    )
    mock_repo.get_available_role_ids = AsyncMock(return_value={8})
    mock_repo.set_available_roles = AsyncMock()
    mock_repo.delete_user_roles_for_org = AsyncMock()

    await organizations_service._apply_available_role_changes(1, ["Transfer"])

    mock_repo.set_available_roles.assert_awaited_once_with(1, [8])
    mock_repo.delete_user_roles_for_org.assert_not_awaited()


@pytest.mark.anyio
async def test_apply_organization_filters_with_early_issuance(organizations_service):
    """Test applying organization filters with early issuance."""
    pagination = PaginationRequestSchema(
        filters=[
            FilterModel(
                field="has_early_issuance",
                filter=1,
                type="equals",
                filter_type="number",
            )
        ]
    )
    conditions = []

    # Mock the get_early_issuance_field method
    organizations_service.repo.get_early_issuance_field = MagicMock(
        return_value=MagicMock()
    )

    # Mock the apply_filter_conditions to avoid comparison errors
    with patch(
        "lcfs.web.api.organizations.services.apply_filter_conditions"
    ) as mock_apply_filter:
        mock_apply_filter.return_value = MagicMock()
        organizations_service.apply_organization_filters(pagination, conditions)

        # Verify that apply_filter_conditions was called
        mock_apply_filter.assert_called_once()

        # Verify that conditions were modified
        assert len(conditions) == 1


@pytest.mark.anyio
async def test_apply_organization_filters_with_registration_status_boolean(
    organizations_service,
):
    """Test applying organization filters with registration_status as boolean."""
    pagination = PaginationRequestSchema(
        filters=[
            FilterModel(
                field="registration_status",
                filter=True,
                type="equals",
                filter_type="text",
            )
        ]
    )
    conditions = []

    # Mock the get_field_for_filter function
    with patch(
        "lcfs.web.api.organizations.services.get_field_for_filter"
    ) as mock_get_field:
        mock_field = MagicMock()
        mock_get_field.return_value = mock_field

        organizations_service.apply_organization_filters(pagination, conditions)

        # Verify that get_field_for_filter was called with OrganizationStatus
        mock_get_field.assert_called_once()
        # Verify that conditions were modified
        assert len(conditions) == 1


@pytest.mark.anyio
async def test_apply_organization_filters_with_registration_status_string(
    organizations_service,
):
    """Test applying organization filters with registration_status as string."""
    pagination = PaginationRequestSchema(
        filters=[
            FilterModel(
                field="registration_status",
                filter="true",
                type="equals",
                filter_type="text",
            )
        ]
    )
    conditions = []

    # Mock the get_field_for_filter function
    with patch(
        "lcfs.web.api.organizations.services.get_field_for_filter"
    ) as mock_get_field:
        mock_field = MagicMock()
        mock_get_field.return_value = mock_field

        organizations_service.apply_organization_filters(pagination, conditions)

        # Verify that get_field_for_filter was called with OrganizationStatus
        mock_get_field.assert_called_once()
        # Verify that conditions were modified for string "true"
        assert len(conditions) == 1


@pytest.mark.anyio
async def test_apply_organization_filters_with_registration_status_false_string(
    organizations_service,
):
    """Test applying organization filters with registration_status as string 'false'."""
    pagination = PaginationRequestSchema(
        filters=[
            FilterModel(
                field="registration_status",
                filter="false",
                type="equals",
                filter_type="text",
            )
        ]
    )
    conditions = []

    # Mock the get_field_for_filter function
    with patch(
        "lcfs.web.api.organizations.services.get_field_for_filter"
    ) as mock_get_field:
        mock_field = MagicMock()
        mock_get_field.return_value = mock_field

        organizations_service.apply_organization_filters(pagination, conditions)

        # Verify that get_field_for_filter was called with OrganizationStatus
        mock_get_field.assert_called_once()
        # Verify that conditions were modified for string "false"
        assert len(conditions) == 1


@pytest.mark.anyio
async def test_get_available_forms_success(link_key_service):
    """Test successful retrieval of available forms"""
    from lcfs.web.api.organizations.schema import AvailableFormsSchema
    from types import SimpleNamespace

    # Mock forms data
    mock_forms = [
        SimpleNamespace(
            form_id=1, name="Form A", slug="form-a", description="Form A description"
        ),
        SimpleNamespace(
            form_id=2, name="Form B", slug="form-b", description="Form B description"
        ),
    ]

    link_key_service.repo.get_available_forms_for_link_keys = AsyncMock(
        return_value=mock_forms
    )

    # Test the method
    result = await link_key_service.get_available_forms()

    assert isinstance(result, AvailableFormsSchema)
    assert len(result.forms) == 2
    assert 1 in result.forms
    assert 2 in result.forms
    assert result.forms[1]["name"] == "Form A"
    assert result.forms[1]["slug"] == "form-a"
    assert result.forms[2]["name"] == "Form B"
    assert result.forms[2]["slug"] == "form-b"

    link_key_service.repo.get_available_forms_for_link_keys.assert_called_once()


# Link Key Service Tests
@pytest.mark.anyio
async def test_get_organization_link_keys_success(link_key_service):
    """Test successful retrieval of organization link keys"""
    from lcfs.web.api.organizations.schema import OrganizationLinkKeysListSchema

    organization_id = 1

    mock_organization = MagicMock()
    mock_organization.organization_id = 1
    mock_organization.name = "Test Organization"

    mock_link_key = MagicMock()
    mock_link_key.link_key_id = 1
    mock_link_key.organization_id = 1
    mock_link_key.form_id = 1
    mock_link_key.form_name = "Test Form"
    mock_link_key.form_slug = "test-form"
    mock_link_key.link_key = "test-key-123"
    mock_link_key.create_date = "2024-01-01"
    mock_link_key.update_date = "2024-01-01"

    link_key_service.repo.get_organization = AsyncMock(
        return_value=mock_organization
    )
    link_key_service.repo.get_organization_link_keys = AsyncMock(
        return_value=[mock_link_key]
    )

    result = await link_key_service.get_organization_link_keys(organization_id)

    assert isinstance(result, OrganizationLinkKeysListSchema)
    assert result.organization_id == organization_id
    assert result.organization_name == "Test Organization"
    assert len(result.link_keys) == 1
    assert result.link_keys[0].link_key_id == 1
    assert result.link_keys[0].form_name == "Test Form"
    assert result.link_keys[0].link_key == "test-key-123"

    link_key_service.repo.get_organization.assert_called_once_with(organization_id)
    link_key_service.repo.get_organization_link_keys.assert_called_once_with(
        organization_id
    )


@pytest.mark.anyio
async def test_get_organization_link_keys_organization_not_found(link_key_service):
    """Test get_organization_link_keys when organization doesn't exist"""
    from lcfs.web.exception.exceptions import DataNotFoundException

    organization_id = 999

    link_key_service.repo.get_organization = AsyncMock(return_value=None)

    with pytest.raises(DataNotFoundException, match="Organization not found"):
        await link_key_service.get_organization_link_keys(organization_id)

    link_key_service.repo.get_organization.assert_called_once_with(organization_id)
    link_key_service.repo.get_organization_link_keys.assert_not_called()


@pytest.mark.anyio
async def test_generate_link_key_success(link_key_service):
    """Test successful link key generation"""
    from lcfs.web.api.organizations.schema import LinkKeyOperationResponseSchema

    organization_id = 1
    form_id = 1
    user = MagicMock()

    mock_organization = MagicMock()
    mock_organization.organization_id = 1
    mock_organization.name = "Test Organization"

    mock_form = MagicMock()
    mock_form.form_id = 1
    mock_form.name = "Test Form"
    mock_form.slug = "test-form"
    mock_form.description = "A test form"
    mock_form.allows_anonymous = True

    link_key_service.repo.get_organization = AsyncMock(
        return_value=mock_organization
    )
    link_key_service.repo.get_form_by_id = AsyncMock(return_value=mock_form)
    link_key_service.repo.get_link_key_by_form_id = AsyncMock(return_value=None)

    created_link_key = MagicMock()
    created_link_key.link_key = "generated-key-456"
    link_key_service.repo.create_link_key = AsyncMock(return_value=created_link_key)

    with patch(
        "lcfs.web.api.organizations.link_key_service.generate_secure_link_key"
    ) as mock_gen_key:
        mock_gen_key.return_value = "generated-key-456"

        result = await link_key_service.generate_link_key(
            organization_id, form_id, user
        )

    assert isinstance(result, LinkKeyOperationResponseSchema)
    assert result.link_key == "generated-key-456"
    assert result.form_id == form_id
    assert result.form_name == "Test Form"
    assert result.form_slug == "test-form"

    link_key_service.repo.get_organization.assert_called_once_with(organization_id)
    link_key_service.repo.get_form_by_id.assert_called_once_with(form_id)
    link_key_service.repo.get_link_key_by_form_id.assert_called_once_with(
        organization_id, form_id
    )
    link_key_service.repo.create_link_key.assert_called_once()


@pytest.mark.anyio
async def test_generate_link_key_already_exists(link_key_service):
    """Test generate_link_key when link key already exists"""
    organization_id = 1
    form_id = 1

    mock_organization = MagicMock()
    mock_organization.name = "Test Organization"

    mock_form = MagicMock()
    mock_form.allows_anonymous = True
    mock_form.name = "Test Form"

    mock_link_key = MagicMock()

    link_key_service.repo.get_organization = AsyncMock(
        return_value=mock_organization
    )
    link_key_service.repo.get_form_by_id = AsyncMock(return_value=mock_form)
    link_key_service.repo.get_link_key_by_form_id = AsyncMock(
        return_value=mock_link_key
    )

    with pytest.raises(ValueError, match="Link key already exists"):
        await link_key_service.generate_link_key(organization_id, form_id)

    link_key_service.repo.create_link_key.assert_not_called()


@pytest.mark.anyio
async def test_generate_link_key_form_not_found(link_key_service):
    """Test generate_link_key when form does not exist"""
    from lcfs.web.exception.exceptions import DataNotFoundException

    organization_id = 1
    form_id = 999

    mock_organization = MagicMock()
    mock_organization.name = "Test Organization"

    link_key_service.repo.get_organization = AsyncMock(
        return_value=mock_organization
    )
    link_key_service.repo.get_form_by_id = AsyncMock(return_value=None)

    with pytest.raises(DataNotFoundException, match="Form with ID 999 not found"):
        await link_key_service.generate_link_key(organization_id, form_id)

    link_key_service.repo.create_link_key.assert_not_called()


@pytest.mark.anyio
async def test_generate_link_key_form_not_anonymous(link_key_service):
    """Test generate_link_key when form does not allow anonymous"""
    organization_id = 1
    form_id = 2

    mock_organization = MagicMock()
    mock_organization.name = "Test Organization"

    mock_form = MagicMock()
    mock_form.allows_anonymous = False
    mock_form.name = "Private Form"

    link_key_service.repo.get_organization = AsyncMock(
        return_value=mock_organization
    )
    link_key_service.repo.get_form_by_id = AsyncMock(return_value=mock_form)

    with pytest.raises(ValueError, match="Form does not support anonymous access"):
        await link_key_service.generate_link_key(organization_id, form_id)

    link_key_service.repo.create_link_key.assert_not_called()


@pytest.mark.anyio
async def test_regenerate_link_key_success(link_key_service):
    """Test successful link key regeneration"""
    from lcfs.web.api.organizations.schema import LinkKeyOperationResponseSchema

    organization_id = 1
    form_id = 1
    user = MagicMock()

    mock_organization = MagicMock()
    mock_organization.name = "Test Organization"

    mock_form = MagicMock()
    mock_form.name = "Test Form"
    mock_form.slug = "test-form"

    mock_link_key = MagicMock()
    mock_link_key.link_key = "old-key"

    link_key_service.repo.get_organization = AsyncMock(
        return_value=mock_organization
    )
    link_key_service.repo.get_form_by_id = AsyncMock(return_value=mock_form)
    link_key_service.repo.get_link_key_by_form_id = AsyncMock(
        return_value=mock_link_key
    )

    updated_link_key = MagicMock()
    updated_link_key.link_key = "regenerated-key-789"
    link_key_service.repo.update_link_key = AsyncMock(return_value=updated_link_key)

    with patch(
        "lcfs.web.api.organizations.link_key_service.generate_secure_link_key"
    ) as mock_gen_key:
        mock_gen_key.return_value = "regenerated-key-789"

        result = await link_key_service.regenerate_link_key(
            organization_id, form_id, user
        )

    assert isinstance(result, LinkKeyOperationResponseSchema)
    assert result.link_key == "regenerated-key-789"
    assert result.form_id == form_id
    assert result.form_name == "Test Form"
    assert result.form_slug == "test-form"

    link_key_service.repo.get_organization.assert_called_once_with(organization_id)
    link_key_service.repo.get_form_by_id.assert_called_once_with(form_id)
    link_key_service.repo.get_link_key_by_form_id.assert_called_once_with(
        organization_id, form_id
    )
    link_key_service.repo.update_link_key.assert_called_once()


@pytest.mark.anyio
async def test_regenerate_link_key_no_existing_key(link_key_service):
    """Test regenerate_link_key when no existing link key found"""
    from lcfs.web.exception.exceptions import DataNotFoundException

    organization_id = 1
    form_id = 1

    mock_organization = MagicMock()
    mock_organization.name = "Test Organization"

    mock_form = MagicMock()
    mock_form.name = "Test Form"

    link_key_service.repo.get_organization = AsyncMock(
        return_value=mock_organization
    )
    link_key_service.repo.get_form_by_id = AsyncMock(return_value=mock_form)
    link_key_service.repo.get_link_key_by_form_id = AsyncMock(return_value=None)

    with pytest.raises(DataNotFoundException, match="No link key found"):
        await link_key_service.regenerate_link_key(organization_id, form_id)

    link_key_service.repo.update_link_key.assert_not_called()


@pytest.mark.anyio
async def test_regenerate_link_key_form_not_found(link_key_service):
    """Test regenerate_link_key when form does not exist"""
    from lcfs.web.exception.exceptions import DataNotFoundException

    organization_id = 1
    form_id = 123

    mock_organization = MagicMock()
    mock_organization.name = "Test Organization"

    link_key_service.repo.get_organization = AsyncMock(
        return_value=mock_organization
    )
    link_key_service.repo.get_form_by_id = AsyncMock(return_value=None)

    with pytest.raises(DataNotFoundException, match="Form with ID 123 not found"):
        await link_key_service.regenerate_link_key(organization_id, form_id)


@pytest.mark.anyio
async def test_validate_link_key_success(link_key_service):
    """Test successful link key validation"""
    from lcfs.web.api.organizations.schema import LinkKeyValidationSchema

    link_key_value = "valid-key-123"

    mock_organization = MagicMock()
    mock_organization.name = "Test Organization"
    mock_organization.org_status.status = OrgStatusEnum.Registered

    mock_link_key_record = MagicMock()
    mock_link_key_record.organization_id = 1
    mock_link_key_record.form_id = 1
    mock_link_key_record.form_name = "Test Form"
    mock_link_key_record.form_slug = "test-form"
    mock_link_key_record.organization = mock_organization
    mock_link_key_record.expiry_date = datetime.now(timezone.utc).replace(
        tzinfo=None
    ) + timedelta(days=1)

    link_key_service.repo.get_link_key_by_key = AsyncMock(
        return_value=mock_link_key_record
    )

    result = await link_key_service.validate_link_key(link_key_value)

    assert isinstance(result, LinkKeyValidationSchema)
    assert result.organization_id == 1
    assert result.form_id == 1
    assert result.form_name == "Test Form"
    assert result.form_slug == "test-form"
    assert result.organization_name == "Test Organization"
    assert result.is_valid is True

    link_key_service.repo.get_link_key_by_key.assert_called_once_with(link_key_value)
