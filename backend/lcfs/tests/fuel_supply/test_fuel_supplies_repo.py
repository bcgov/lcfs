import math
import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from types import SimpleNamespace
from sqlalchemy.ext.asyncio import AsyncSession

from lcfs.db.models.compliance import FuelSupply
from lcfs.db.models.compliance.ComplianceReport import QuantityUnitsEnum
from lcfs.web.api.fuel_supply.repo import FuelSupplyRepository, _fuel_type_filter
from lcfs.web.api.fuel_supply.schema import FuelSupplyCreateUpdateSchema, ModeEnum
from lcfs.web.api.fuel_supply.schema import (
    FuelSuppliesSchema,
    PaginationResponseSchema,
    FuelSupplyResponseSchema,
)
from lcfs.web.api.base import PaginationRequestSchema
from lcfs.web.exception.exceptions import DatabaseException


@pytest.fixture
def mock_db_session():
    session = AsyncMock(spec=AsyncSession)

    async def mock_execute(*args, **kwargs):
        mock_result = MagicMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.unique = MagicMock(return_value=mock_result)
        mock_result.all = MagicMock(return_value=[MagicMock(spec=FuelSupply)])
        mock_result.first = MagicMock(return_value=MagicMock(spec=FuelSupply))
        return mock_result

    session.execute = mock_execute
    session.add = MagicMock()  # add is synchronous
    session.flush = AsyncMock()
    session.refresh = AsyncMock()

    return session


@pytest.fixture
def fuel_supply_repo(mock_db_session):
    return FuelSupplyRepository(db=mock_db_session)


def test_fuel_type_filter_expands_legacy_and_current_equivalent_names():
    petroleum_filter = str(
        _fuel_type_filter("Petroleum-based diesel").compile(
            compile_kwargs={"literal_binds": True}
        )
    )
    fossil_filter = str(
        _fuel_type_filter("fossil").compile(compile_kwargs={"literal_binds": True})
    )

    assert "Petroleum-based diesel" in petroleum_filter
    assert "Fossil-derived diesel" in petroleum_filter
    assert "Petroleum-based diesel" in fossil_filter
    assert "Fossil-derived diesel" in fossil_filter
    assert "Petroleum-based gasoline" in fossil_filter
    assert "Fossil-derived gasoline" in fossil_filter


@pytest.mark.anyio
async def test_get_fuel_supply_list(fuel_supply_repo, mock_db_session):
    compliance_report_id = 1
    group_uuid = "test-group-uuid"
    version = 2
    expected_fuel_supplies = [MagicMock(spec=FuelSupply)]

    # Mock the db.execute to return group_uuid and version
    mock_first_result = MagicMock()
    mock_first_result.first.return_value = tuple([group_uuid, version])

    # Then create a mock for the get_effective_fuel_supplies result
    mock_effective_result = MagicMock()
    mock_effective_result.scalars = MagicMock(return_value=mock_effective_result)
    mock_effective_result.unique = MagicMock(return_value=mock_effective_result)
    mock_effective_result.all = MagicMock(return_value=expected_fuel_supplies)

    # Mock response sequence
    execute_responses = [mock_first_result, mock_effective_result]
    call_count = 0

    async def mock_execute(query, *args, **kwargs):
        nonlocal call_count
        result = execute_responses[call_count]
        call_count += 1
        return result

    # Override the execute method
    mock_db_session.execute = mock_execute

    # Mock the get_effective_fuel_supplies to pass through to the mocked DB call
    original_get_effective = fuel_supply_repo.get_effective_fuel_supplies
    fuel_supply_repo.get_effective_fuel_supplies = original_get_effective

    # Test when drafts should be excluded (e.g. government user).
    result_gov = await fuel_supply_repo.get_fuel_supply_list(compliance_report_id)

    # Verify results
    assert result_gov == expected_fuel_supplies
    # Ensure we made the right number of execute calls
    assert call_count == 2


@pytest.mark.anyio
async def test_create_fuel_supply(fuel_supply_repo, mock_db_session):
    new_fuel_supply = MagicMock(spec=FuelSupply)

    result = await fuel_supply_repo.create_fuel_supply(new_fuel_supply)

    assert result == new_fuel_supply
    mock_db_session.add.assert_called_once_with(new_fuel_supply)
    assert mock_db_session.flush.await_count == 1
    assert mock_db_session.refresh.await_count == 1


@pytest.mark.anyio
async def test_check_duplicate(fuel_supply_repo, mock_db_session):
    fuel_supply_data = FuelSupplyCreateUpdateSchema(
        compliance_report_id=1,
        fuel_type_id=1,
        fuel_category_id=1,
        end_use_id=24,
        provision_of_the_act_id=1,
        quantity=1000,
        units="L",
        is_canada_produced=True,
        is_q1_supplied=False,
    )

    # Set up the mock chain using MagicMock for synchronous chained methods.
    mock_result_chain = MagicMock()
    mock_result_chain.scalars = MagicMock(return_value=mock_result_chain)
    mock_result_chain.first = MagicMock(return_value=MagicMock(spec=FuelSupply))

    async def mock_execute(*args, **kwargs):
        return mock_result_chain

    mock_db_session.execute = mock_execute

    result = await fuel_supply_repo.check_duplicate(fuel_supply_data)

    assert result is not None


@pytest.mark.anyio
async def test_get_fuel_supplies_paginated_exclude_draft_reports(fuel_supply_repo):
    # Define a sample pagination request.
    pagination = PaginationRequestSchema(page=1, size=10)
    compliance_report_id = 1
    total_count = 20

    # Build a valid fuel supply record that passes validation.
    valid_fuel_supply = {
        "complianceReportId": 1,
        "version": 0,
        "fuelTypeId": 1,
        "quantity": 100,
        "groupUuid": "some-uuid",
        "userType": "SUPPLIER",
        "actionType": "CREATE",
        "fuelType": "Diesel",
        "fuelCategory": "Diesel",
        "endUseType": "Transport",
        "provisionOfTheAct": "Act Provision",
        "compliancePeriod": "2024",
        "units": "L",
        "fuelCode": "FUEL123",
        "fuelTypeOther": "Optional",
        "fuelCategoryId": 1,
        "endUseId": 1,
        "provisionOfTheActId": 1,
        "is_canada_produced": True,
        "is_q1_supplied": False,
    }
    expected_fuel_supplies = [valid_fuel_supply]

    async def mock_get_fuel_supplies_paginated(
        pagination, compliance_report_id, exclude_draft_reports
    ):
        total_pages = math.ceil(total_count / pagination.size) if total_count > 0 else 0
        pagination_response = PaginationResponseSchema(
            page=pagination.page,
            size=pagination.size,
            total=total_count,
            total_pages=total_pages,
        )
        processed = [
            FuelSupplyResponseSchema.model_validate(fs) for fs in expected_fuel_supplies
        ]
        return FuelSuppliesSchema(
            pagination=pagination_response, fuel_supplies=processed
        )

    fuel_supply_repo.get_fuel_supplies_paginated = AsyncMock(
        side_effect=mock_get_fuel_supplies_paginated
    )

    result = await fuel_supply_repo.get_fuel_supplies_paginated(
        pagination, compliance_report_id, exclude_draft_reports=True
    )

    # Validate pagination values.
    assert result.pagination.page == pagination.page
    assert result.pagination.size == pagination.size
    assert result.pagination.total == total_count
    expected_total_pages = (
        math.ceil(total_count / pagination.size) if total_count > 0 else 0
    )
    assert result.pagination.total_pages == expected_total_pages

    # Validate that the fuel supplies list is correctly transformed.
    expected_processed = [
        FuelSupplyResponseSchema.model_validate(fs) for fs in expected_fuel_supplies
    ]
    assert result.fuel_supplies == expected_processed


@pytest.mark.anyio
async def test_get_fuel_supply_table_options_ghgenius_provision(
    fuel_supply_repo, mock_db_session
):
    # Set up mock results for different scenarios
    mock_result_chain = MagicMock()
    mock_result_chain.all = MagicMock()

    async def mock_execute(query, *args, **kwargs):
        return mock_result_chain

    mock_db_session.execute = mock_execute

    # Test pre-2024 non-fossil fuel (should show everything except provision 1)
    mock_result_chain.all.return_value = [
        {
            "fuel_type_id": 1,
            "fuel_type": "Biodiesel",
            "fossil_derived": False,
            "provision_of_the_act_id": 8,
            "provision_of_the_act": "GHGenius",
        },
        {
            "fuel_type_id": 1,
            "fuel_type": "Biodiesel",
            "fossil_derived": False,
            "provision_of_the_act_id": 2,
            "provision_of_the_act": "Other Provision",
        },
    ]
    result_pre_2024 = await fuel_supply_repo.get_fuel_supply_table_options("2023")
    assert len(result_pre_2024["fuel_types"]) == 2
    provisions_pre_2024 = [
        ft["provision_of_the_act_id"] for ft in result_pre_2024["fuel_types"]
    ]
    assert 1 not in provisions_pre_2024  # Original provision should not be present
    assert 8 in provisions_pre_2024  # GHGenius should be present
    assert 2 in provisions_pre_2024  # Other provisions should be present

    # Test post-2024 non-fossil fuel (should show everything except provisions 1 and 8)
    mock_result_chain.all.return_value = [
        {
            "fuel_type_id": 1,
            "fuel_type": "Biodiesel",
            "fossil_derived": False,
            "provision_of_the_act_id": 2,
            "provision_of_the_act": "Other Provision",
        },
        {
            "fuel_type_id": 1,
            "fuel_type": "Biodiesel",
            "fossil_derived": False,
            "provision_of_the_act_id": 3,
            "provision_of_the_act": "Another Provision",
        },
    ]
    result_post_2024 = await fuel_supply_repo.get_fuel_supply_table_options("2024")
    provisions_post_2024 = [
        ft["provision_of_the_act_id"] for ft in result_post_2024["fuel_types"]
    ]
    assert 1 not in provisions_post_2024  # Original provision should not be present
    assert 8 not in provisions_post_2024  # GHGenius should not be present
    assert 2 in provisions_post_2024  # Other provisions should be present
    assert 3 in provisions_post_2024  # Other provisions should be present

    # Test fossil fuel (should only show original provision regardless of year)
    mock_result_chain.all.return_value = [
        {
            "fuel_type_id": 2,
            "fuel_type": "Diesel",
            "fossil_derived": True,
            "provision_of_the_act_id": 1,
            "provision_of_the_act": "Original Provision",
        }
    ]
    result_fossil = await fuel_supply_repo.get_fuel_supply_table_options("2023")
    assert len(result_fossil["fuel_types"]) == 1
    assert result_fossil["fuel_types"][0]["provision_of_the_act_id"] == 1
    assert (
        result_fossil["fuel_types"][0]["provision_of_the_act"] == "Original Provision"
    )

    # Test invalid compliance period
    with pytest.raises(DatabaseException):
        await fuel_supply_repo.get_fuel_supply_table_options("invalid")


@pytest.mark.anyio
async def test_get_fuel_supply_table_options_excludes_other_fuel_types_pre_2024(
    fuel_supply_repo, mock_db_session
):
    """Legacy reports (<2024) must exclude the 2024-era "Other" fuel types,
    while 2024+ reports keep them."""
    captured = {}

    async def mock_execute(query, *args, **kwargs):
        captured["query"] = query
        result = MagicMock()
        result.all = MagicMock(return_value=[])
        return result

    mock_db_session.execute = mock_execute

    def compiled_sql():
        return str(captured["query"].compile(compile_kwargs={"literal_binds": True}))

    # Pre-2024: exclusion clause for both "Other" fuel types must be present
    await fuel_supply_repo.get_fuel_supply_table_options("2023")
    legacy_sql = compiled_sql()
    assert "Other diesel fuel" in legacy_sql
    assert "NOT IN" in legacy_sql.upper()

    # 2024+: no such exclusion — both options remain available
    await fuel_supply_repo.get_fuel_supply_table_options("2024")
    assert "Other diesel fuel" not in compiled_sql()


@pytest.mark.anyio
async def test_get_fuel_supply_table_options_legacy_petroleum_provision_by_category(
    fuel_supply_repo, mock_db_session
):
    """#4435: For legacy reports (<2024) the prescribed-CI provision offered for
    petroleum-based fuels must be determined by fuel category — Gasoline maps to
    Section 6 (5) (a) (provision 4) and Diesel maps to Section 6 (5) (b)
    (provision 5) — so only one valid option is presented per fuel rather than
    both being offered for every legacy fuel."""
    captured = {}

    async def mock_execute(query, *args, **kwargs):
        captured["query"] = query
        result = MagicMock()
        result.all = MagicMock(return_value=[])
        return result

    mock_db_session.execute = mock_execute

    await fuel_supply_repo.get_fuel_supply_table_options("2020")
    legacy_sql = str(captured["query"].compile(compile_kwargs={"literal_binds": True}))

    # The category-aware pairing is present: Gasoline -> 4, Diesel -> 5.
    assert "category = 'Gasoline'" in legacy_sql
    assert "category = 'Diesel'" in legacy_sql
    assert "provision_of_the_act_id = 4" in legacy_sql
    assert "provision_of_the_act_id = 5" in legacy_sql

    # The old category-blind blanket (both provisions for every legacy fuel) is gone.
    assert "IN (4, 5)" not in legacy_sql.upper()


@pytest.mark.anyio
async def test_get_fuel_supply_list_with_valid_group_uuid(
    fuel_supply_repo, mock_db_session
):
    """Test get_fuel_supply_list when the compliance report has a valid group UUID."""
    compliance_report_id = 123
    group_uuid = "test-group-uuid"
    version = 2
    expected_fuel_supplies = [MagicMock(spec=FuelSupply), MagicMock(spec=FuelSupply)]

    # Create a mock for the query result with a tuple-like response
    mock_row = tuple([group_uuid, version])
    first_result = MagicMock()
    first_result.first.return_value = mock_row

    # Create a mock for the get_effective_fuel_supplies result
    fuel_supply_repo.get_effective_fuel_supplies = AsyncMock(
        return_value=expected_fuel_supplies
    )

    # Override the execute method to return our custom first result
    mock_db_session.execute = AsyncMock(return_value=first_result)

    # Call the method
    result = await fuel_supply_repo.get_fuel_supply_list(
        compliance_report_id, mode=ModeEnum.VIEW
    )

    # Verify results
    assert result == expected_fuel_supplies

    # Verify get_effective_fuel_supplies was called with correct parameters
    fuel_supply_repo.get_effective_fuel_supplies.assert_called_once_with(
        compliance_report_group_uuid=group_uuid,
        compliance_report_id=compliance_report_id,
        version=version,
        mode=ModeEnum.VIEW,
    )


@pytest.mark.anyio
async def test_get_fuel_supply_list_without_group_uuid(
    fuel_supply_repo, mock_db_session
):
    """Test get_fuel_supply_list when the compliance report has no group UUID."""
    compliance_report_id = 123

    # Create a mock for the first result with None for both group_uuid and version
    first_result = MagicMock()
    first_result.first.return_value = None

    # Create a mock for the get_effective_fuel_supplies result
    fuel_supply_repo.get_effective_fuel_supplies = AsyncMock()

    # Override the execute method to return our custom first result
    mock_db_session.execute = AsyncMock(return_value=first_result)

    # Call the method
    result = await fuel_supply_repo.get_fuel_supply_list(compliance_report_id)

    # Verify results - now expecting a tuple with an empty list and count of 0
    assert result == ([], 0)

    # Verify get_effective_fuel_supplies was not called
    fuel_supply_repo.get_effective_fuel_supplies.assert_not_called()


@pytest.mark.anyio
async def test_get_fuel_supply_list_with_edit_mode(fuel_supply_repo, mock_db_session):
    """Test get_fuel_supply_list with EDIT mode."""
    compliance_report_id = 123
    group_uuid = "test-group-uuid"
    version = 2
    expected_fuel_supplies = [MagicMock(spec=FuelSupply)]

    # Create a mock for the query result
    first_result = MagicMock()
    mock_row = tuple([group_uuid, version])
    first_result.first.return_value = mock_row

    # Create a mock for the get_effective_fuel_supplies result
    fuel_supply_repo.get_effective_fuel_supplies = AsyncMock(
        return_value=expected_fuel_supplies
    )

    # Override the execute method to return our custom first result
    mock_db_session.execute = AsyncMock(return_value=first_result)

    # Call the method with EDIT mode
    result = await fuel_supply_repo.get_fuel_supply_list(
        compliance_report_id, mode=ModeEnum.EDIT
    )

    # Verify results
    assert result == expected_fuel_supplies

    # Verify get_effective_fuel_supplies was called with correct parameters
    fuel_supply_repo.get_effective_fuel_supplies.assert_called_once_with(
        compliance_report_group_uuid=group_uuid,
        compliance_report_id=compliance_report_id,
        version=version,
        mode=ModeEnum.EDIT,
    )


@pytest.mark.anyio
async def test_check_duplicate_with_existing_duplicate(
    fuel_supply_repo, mock_db_session
):
    """Test check_duplicate when there is an existing duplicate."""
    # Create test data
    fuel_supply_data = FuelSupplyCreateUpdateSchema(
        compliance_report_id=123,
        fuel_type_id=1,
        fuel_category_id=2,
        provision_of_the_act_id=3,
        fuel_code_id=4,
        end_use_id=5,
        quantity=100,
        units="litres",
        group_uuid="test-group-uuid",
    )

    # Create a mock for the scalar result with a duplicate ID
    scalar_result = MagicMock()
    scalar_first = MagicMock()
    scalar_first.first.return_value = 456  # Existing duplicate ID
    scalar_result.scalars.return_value = scalar_first

    # Override the execute method to return our custom scalar result
    mock_db_session.execute = AsyncMock(return_value=scalar_result)

    # Call the method
    result = await fuel_supply_repo.check_duplicate(fuel_supply_data)

    # Verify results
    assert result == 456

    # Verify the method was called once
    mock_db_session.execute.assert_called_once()


@pytest.mark.anyio
async def test_check_duplicate_with_no_duplicate(fuel_supply_repo, mock_db_session):
    """Test check_duplicate when there is no existing duplicate."""
    # Create test data
    fuel_supply_data = FuelSupplyCreateUpdateSchema(
        compliance_report_id=123,
        fuel_type_id=1,
        fuel_category_id=2,
        provision_of_the_act_id=3,
        fuel_code_id=4,
        end_use_id=5,
        quantity=100,
        units="litres",
        group_uuid="test-group-uuid",
    )

    # Create a mock for the scalar result with no duplicate
    scalar_result = MagicMock()
    scalar_first = MagicMock()
    scalar_first.first.return_value = None  # No duplicate
    scalar_result.scalars.return_value = scalar_first

    # Override the execute method to return our custom scalar result
    mock_db_session.execute = AsyncMock(return_value=scalar_result)

    # Call the method
    result = await fuel_supply_repo.check_duplicate(fuel_supply_data)

    # Verify results
    assert result is None

    # Verify the method was called once
    mock_db_session.execute.assert_called_once()


@pytest.mark.anyio
async def test_check_duplicate_with_existing_id(fuel_supply_repo, mock_db_session):
    """Test check_duplicate with an existing fuel_supply_id."""
    # Create test data with an existing ID
    fuel_supply_data = FuelSupplyCreateUpdateSchema(
        fuel_supply_id=789,  # Existing ID
        compliance_report_id=123,
        fuel_type_id=1,
        fuel_category_id=2,
        provision_of_the_act_id=3,
        fuel_code_id=4,
        end_use_id=5,
        quantity=100,
        units="litres",
        group_uuid="test-group-uuid",
    )

    # Create a mock for the scalar result
    scalar_result = MagicMock()
    scalar_first = MagicMock()
    scalar_first.first.return_value = None  # No duplicate
    scalar_result.scalars.return_value = scalar_first

    # Override the execute method to return our custom scalar result
    mock_db_session.execute = AsyncMock(return_value=scalar_result)

    # Call the method
    result = await fuel_supply_repo.check_duplicate(fuel_supply_data)

    # Verify results
    assert result is None

    # Verify the query included the fuel_supply_id filter
    mock_db_session.execute.assert_called_once()


@pytest.mark.anyio
async def test_get_effective_fuel_supplies_view_mode(fuel_supply_repo, mock_db_session):
    """Test get_effective_fuel_supplies with VIEW mode."""
    # Test parameters
    compliance_report_group_uuid = "test-group-uuid"
    compliance_report_id = 123
    version = 2  # Add version parameter
    mode = ModeEnum.VIEW

    # Expected results
    expected_supplies = [MagicMock(spec=FuelSupply), MagicMock(spec=FuelSupply)]

    # Create mock for the final query result
    final_result = MagicMock()
    unique_result = MagicMock()
    scalar_result = MagicMock()
    scalar_result.all.return_value = expected_supplies
    unique_result.scalars.return_value = scalar_result
    final_result.unique.return_value = unique_result

    # Set up mock to return different results based on the query
    mock_db_session.execute = AsyncMock(return_value=final_result)

    # Call the method with version parameter
    result = await fuel_supply_repo.get_effective_fuel_supplies(
        compliance_report_group_uuid=compliance_report_group_uuid,
        compliance_report_id=compliance_report_id,
        version=version,
        mode=mode,
    )

    # Verify results
    assert result == expected_supplies

    # Verify mock was called
    assert mock_db_session.execute.call_count > 0


@pytest.mark.anyio
async def test_get_effective_fuel_supplies_edit_mode(fuel_supply_repo, mock_db_session):
    """Test get_effective_fuel_supplies with EDIT mode."""
    # Test parameters
    compliance_report_group_uuid = "test-group-uuid"
    compliance_report_id = 123
    version = 2
    mode = ModeEnum.EDIT

    # Expected results
    expected_supplies = [MagicMock(spec=FuelSupply)]

    # Create mock for the final query result
    final_result = MagicMock()
    unique_result = MagicMock()
    scalar_result = MagicMock()
    scalar_result.all.return_value = expected_supplies
    unique_result.scalars.return_value = scalar_result
    final_result.unique.return_value = unique_result

    # Set up mock to return different results based on the query
    mock_db_session.execute = AsyncMock(return_value=final_result)

    # Call the method
    result = await fuel_supply_repo.get_effective_fuel_supplies(
        compliance_report_group_uuid=compliance_report_group_uuid,
        compliance_report_id=compliance_report_id,
        version=version,
        mode=mode,
    )

    # Verify results
    assert result == expected_supplies

    # Verify mock was called
    assert mock_db_session.execute.call_count > 0


@pytest.mark.anyio
async def test_get_effective_fuel_supplies_changelog_mode(
    fuel_supply_repo, mock_db_session
):
    """Test get_effective_fuel_supplies with CHANGELOG mode."""
    # Test parameters
    compliance_report_group_uuid = "test-group-uuid"
    compliance_report_id = 123
    version = 2
    mode = ModeEnum.CHANGELOG

    # Expected results
    expected_supplies = [
        MagicMock(spec=FuelSupply),
        MagicMock(spec=FuelSupply),
        MagicMock(spec=FuelSupply),
    ]

    # Create mock for the final query result
    final_result = MagicMock()
    unique_result = MagicMock()
    scalar_result = MagicMock()
    scalar_result.all.return_value = expected_supplies
    unique_result.scalars.return_value = scalar_result
    final_result.unique.return_value = unique_result

    # Set up mock to return different results based on the query
    mock_db_session.execute = AsyncMock(return_value=final_result)

    # Call the method
    result = await fuel_supply_repo.get_effective_fuel_supplies(
        compliance_report_group_uuid=compliance_report_group_uuid,
        compliance_report_id=compliance_report_id,
        version=version,
        mode=mode,
    )

    # Verify results
    assert result == expected_supplies

    # Verify mock was called
    assert mock_db_session.execute.call_count > 0


@pytest.mark.anyio
async def test_get_effective_fuel_supplies_empty_result(
    fuel_supply_repo, mock_db_session
):
    """Test get_effective_fuel_supplies with empty results."""
    # Test parameters
    compliance_report_group_uuid = "test-group-uuid"
    compliance_report_id = 123
    version = 1

    # Create mock for the final query result with empty list
    final_result = MagicMock()
    unique_result = MagicMock()
    scalar_result = MagicMock()
    scalar_result.all.return_value = []
    unique_result.scalars.return_value = scalar_result
    final_result.unique.return_value = unique_result

    # Set up mock to return empty results
    mock_db_session.execute = AsyncMock(return_value=final_result)

    # Call the method
    result = await fuel_supply_repo.get_effective_fuel_supplies(
        compliance_report_group_uuid=compliance_report_group_uuid,
        compliance_report_id=compliance_report_id,
        version=version,
    )

    # Verify results
    assert result == []

    # Verify mock was called
    assert mock_db_session.execute.call_count > 0


@pytest.mark.anyio
async def test_get_organization_fuel_supply_analytics_renewable_liquid_volume(
    dbsession,
):
    """#5046: the Supply History summary reports the selected year's total
    renewable fuel (liquid) volume with a comparison to the prior year.

    Only fuel types flagged renewable and measured in litres count; fossil
    fuels and non-liquid fuels (e.g. electricity) are excluded.
    """
    from sqlalchemy import select

    from lcfs.db.base import ActionTypeEnum
    from lcfs.db.models.compliance import (
        CompliancePeriod,
        ComplianceReport,
        ComplianceReportStatus,
    )
    from lcfs.db.models.compliance.ComplianceReport import ReportingFrequency
    from lcfs.db.models.fuel import FuelCategory, FuelType, ProvisionOfTheAct
    from lcfs.db.models.organization import Organization

    # Reference rows come from the migrations' seed data.
    periods = {
        period.description: period
        for period in (
            await dbsession.execute(
                select(CompliancePeriod).where(
                    CompliancePeriod.description.in_(["2024", "2025"])
                )
            )
        ).scalars()
    }
    status = (
        await dbsession.execute(
            select(ComplianceReportStatus).where(
                ComplianceReportStatus.status == "Submitted"
            )
        )
    ).scalar_one()
    fuel_types = {
        fuel_type.fuel_type: fuel_type
        for fuel_type in (
            await dbsession.execute(
                select(FuelType).where(
                    FuelType.fuel_type.in_(
                        ["Biodiesel", "Ethanol", "Fossil-derived diesel", "Electricity"]
                    )
                )
            )
        ).scalars()
    }
    fuel_category = (
        await dbsession.execute(select(FuelCategory).limit(1))
    ).scalar_one()
    provision = (
        await dbsession.execute(select(ProvisionOfTheAct).limit(1))
    ).scalar_one()

    org = Organization(
        organization_id=504600,
        organization_code="o504600",
        name="org504600",
        total_balance=0,
        reserved_balance=0,
        count_transfers_in_progress=0,
    )
    dbsession.add(org)
    await dbsession.flush()

    reports = {}
    for report_id, year in ((504601, "2024"), (504602, "2025")):
        reports[year] = ComplianceReport(
            compliance_report_id=report_id,
            compliance_period_id=periods[year].compliance_period_id,
            organization_id=org.organization_id,
            current_status_id=status.compliance_report_status_id,
            compliance_report_group_uuid=f"5046-{year}",
            version=0,
            reporting_frequency=ReportingFrequency.ANNUAL,
        )
    dbsession.add_all(reports.values())
    await dbsession.flush()

    def _row(fuel_supply_id, year, fuel_type_name, quantity):
        fuel_type = fuel_types[fuel_type_name]
        return FuelSupply(
            fuel_supply_id=fuel_supply_id,
            compliance_report_id=reports[year].compliance_report_id,
            group_uuid=f"5046-{fuel_supply_id}",
            version=0,
            action_type=ActionTypeEnum.CREATE,
            quantity=quantity,
            units=fuel_type.units.name,
            fuel_type_id=fuel_type.fuel_type_id,
            fuel_category_id=fuel_category.fuel_category_id,
            provision_of_the_act_id=provision.provision_of_the_act_id,
        )

    dbsession.add_all(
        [
            _row(5046001, "2024", "Biodiesel", 400),
            _row(5046002, "2024", "Fossil-derived diesel", 1000),
            _row(5046003, "2025", "Biodiesel", 500),
            _row(5046004, "2025", "Ethanol", 100),
            _row(5046005, "2025", "Fossil-derived diesel", 2000),
            _row(5046006, "2025", "Electricity", 9999),
        ]
    )
    await dbsession.flush()

    repo = FuelSupplyRepository(db=dbsession)
    analytics = await repo.get_organization_fuel_supply_analytics(
        org.organization_id, None
    )

    summary = analytics["selected_year_summary"]
    assert summary["reportingYear"] == "2025"
    assert summary["priorYear"] == "2024"
    assert summary["totalRenewableVolume"] == 600
    assert summary["priorYearRenewableVolume"] == 400
    assert summary["renewableVolumeChange"] == 200
    assert summary["renewableVolumePctChangeYoy"] == 50.0
    assert "complianceUnitsPerUnitSupply" not in summary
    assert "compliance_units_per_unit_trend" not in analytics

    # Narrowing the year filter to the prior year reports that year alone.
    from lcfs.web.api.base import FilterModel

    analytics_2024 = await repo.get_organization_fuel_supply_analytics(
        org.organization_id,
        [
            FilterModel(
                field="compliancePeriod",
                filter="2024",
                type="set",
                filter_type="set",
            )
        ],
    )
    summary_2024 = analytics_2024["selected_year_summary"]
    assert summary_2024["reportingYear"] == "2024"
    assert summary_2024["priorYear"] is None
    assert summary_2024["totalRenewableVolume"] == 400
    assert summary_2024["priorYearRenewableVolume"] is None
    assert summary_2024["renewableVolumeChange"] is None
    assert summary_2024["renewableVolumePctChangeYoy"] is None


@pytest.mark.anyio
async def test_get_organization_fuel_supply_analytics_filters_no_duplicate_join(
    dbsession,
):
    """Regression (#4601): filtering the org fuel-supply analytics query must
    not emit a duplicate, unaliased join.

    The base query already outerjoins fuel_type / fuel_category /
    provision_of_the_act / fuel_code; re-joining them in the filter loop made
    Postgres raise ``DuplicateAliasError: table name ... specified more than
    once`` (a 500 on the Supply History tab). Runs against the real test DB so
    the SQL is actually prepared and executed.
    """
    from lcfs.web.api.base import FilterModel

    repo = FuelSupplyRepository(db=dbsession)

    for field in ("fuelType", "fuelCategory", "provisionOfTheAct", "fuelCode"):
        filters = [
            FilterModel(field=field, filter="x", type="contains", filter_type="text")
        ]

        # Analytics (charts) path.
        result = await repo.get_organization_fuel_supply_analytics(1, filters)
        assert isinstance(result, dict)
        assert "total_volume" in result

        # Paginated (table) path — same filter columns.
        pagination = PaginationRequestSchema(
            page=1, size=10, filters=filters, sort_orders=[]
        )
        rows, total = await repo.get_organization_fuel_supply_paginated(1, pagination)
        assert isinstance(rows, list)
        assert isinstance(total, int)


@pytest.mark.anyio
async def test_get_organization_fuel_supply_uses_effective_versions(dbsession):
    """Regression (#5045, #5641): exclude Draft and use effective versions.

    Original report (v0) has three rows; the supplemental (v1) updates one,
    leaves one untouched and deletes one. Both the paginated table and the
    analytics totals must reflect only the latest version of each group —
    the naive "all CREATE/UPDATE rows" query summed original + supplemental.
    Fuel supply rows from a Draft report must also be absent from both paths.
    """
    from sqlalchemy import select

    from lcfs.db.base import ActionTypeEnum
    from lcfs.db.models.compliance import (
        CompliancePeriod,
        ComplianceReport,
        ComplianceReportStatus,
    )
    from lcfs.db.models.compliance.ComplianceReport import ReportingFrequency
    from lcfs.db.models.fuel import FuelCategory, FuelType, ProvisionOfTheAct
    from lcfs.db.models.organization import Organization

    # Reference rows come from the migrations' seed data.
    period = (await dbsession.execute(select(CompliancePeriod).limit(1))).scalar_one()
    status = (
        await dbsession.execute(
            select(ComplianceReportStatus).where(
                ComplianceReportStatus.status == "Submitted"
            )
        )
    ).scalar_one()
    draft_status = (
        await dbsession.execute(
            select(ComplianceReportStatus).where(
                ComplianceReportStatus.status == "Draft"
            )
        )
    ).scalar_one()
    fuel_type = (await dbsession.execute(select(FuelType).limit(1))).scalar_one()
    fuel_category = (
        await dbsession.execute(select(FuelCategory).limit(1))
    ).scalar_one()
    provision = (
        await dbsession.execute(select(ProvisionOfTheAct).limit(1))
    ).scalar_one()

    org = Organization(
        organization_id=95045,
        organization_code="o95045",
        name="org95045",
        total_balance=0,
        reserved_balance=0,
        count_transfers_in_progress=0,
    )
    dbsession.add(org)
    await dbsession.flush()

    chain_uuid = "5045-chain"
    original = ComplianceReport(
        compliance_report_id=95045,
        compliance_period_id=period.compliance_period_id,
        organization_id=org.organization_id,
        current_status_id=status.compliance_report_status_id,
        compliance_report_group_uuid=chain_uuid,
        version=0,
        reporting_frequency=ReportingFrequency.ANNUAL,
    )
    supplemental = ComplianceReport(
        compliance_report_id=95046,
        compliance_period_id=period.compliance_period_id,
        organization_id=org.organization_id,
        current_status_id=status.compliance_report_status_id,
        compliance_report_group_uuid=chain_uuid,
        version=1,
        reporting_frequency=ReportingFrequency.ANNUAL,
    )
    draft_report = ComplianceReport(
        compliance_report_id=95047,
        compliance_period_id=period.compliance_period_id,
        organization_id=org.organization_id,
        current_status_id=draft_status.compliance_report_status_id,
        compliance_report_group_uuid="5045-draft-chain",
        version=0,
        reporting_frequency=ReportingFrequency.ANNUAL,
    )
    dbsession.add_all([original, supplemental, draft_report])
    await dbsession.flush()

    def _row(fuel_supply_id, report, group_uuid, version, action_type, quantity):
        return FuelSupply(
            fuel_supply_id=fuel_supply_id,
            compliance_report_id=report.compliance_report_id,
            group_uuid=group_uuid,
            version=version,
            action_type=action_type,
            quantity=quantity,
            units="Litres",
            fuel_type_id=fuel_type.fuel_type_id,
            fuel_category_id=fuel_category.fuel_category_id,
            provision_of_the_act_id=provision.provision_of_the_act_id,
        )

    dbsession.add_all(
        [
            # Group A: updated in the supplemental — only 150 should count.
            _row(950450, original, "5045-a", 0, ActionTypeEnum.CREATE, 100),
            _row(950451, supplemental, "5045-a", 1, ActionTypeEnum.UPDATE, 150),
            # Group B: untouched by the supplemental — still counts once.
            _row(950452, original, "5045-b", 0, ActionTypeEnum.CREATE, 50),
            # Group C: deleted in the supplemental — must not count at all.
            _row(950453, original, "5045-c", 0, ActionTypeEnum.CREATE, 30),
            _row(950454, supplemental, "5045-c", 1, ActionTypeEnum.DELETE, 30),
            # Draft data must not appear in the table or analytics.
            _row(950455, draft_report, "5045-draft", 0, ActionTypeEnum.CREATE, 900),
            # A Draft row with a newer version must not replace submitted data
            # for the same fuel-supply group.
            _row(950456, draft_report, "5045-a", 2, ActionTypeEnum.UPDATE, 900),
        ]
    )
    await dbsession.flush()

    repo = FuelSupplyRepository(db=dbsession)

    pagination = PaginationRequestSchema(page=1, size=10, filters=[], sort_orders=[])
    rows, total = await repo.get_organization_fuel_supply_paginated(
        org.organization_id, pagination
    )
    assert total == 2
    assert {(r.group_uuid, r.quantity) for r in rows} == {
        ("5045-a", 150),
        ("5045-b", 50),
    }

    analytics = await repo.get_organization_fuel_supply_analytics(
        org.organization_id, None
    )
    assert analytics["total_volume"] == 200
    assert analytics["total_by_year"] == {period.description: 200}


def test_renewable_liquid_fuel_grouping_rules():
    """Renewable vs non-renewable chart includes only liquid target fuels."""
    from lcfs.web.api.fuel_supply.repo import (
        _get_renewable_liquid_fuel_category_label,
        _get_renewable_liquid_fuel_group,
    )

    def fuel_supply(fuel_type, category, renewable=True, unit_name="Litres"):
        unit_value = "L" if unit_name == "Litres" else "kWh"
        units = SimpleNamespace(name=unit_name, value=unit_value)
        return SimpleNamespace(
            fuel_type=SimpleNamespace(
                fuel_type=fuel_type,
                renewable=renewable,
                units=units,
            ),
            fuel_category=SimpleNamespace(category=category),
            units=units,
        )

    renewable_gasoline_fuels = [
        "Renewable gasoline",
        "Ethanol",
        "Renewable naphtha",
    ]
    for fuel_type in renewable_gasoline_fuels:
        supply = fuel_supply(fuel_type, "Gasoline")
        assert _get_renewable_liquid_fuel_group(supply) == "Renewable"
        assert _get_renewable_liquid_fuel_category_label(supply) == "Renewable gasoline"

    renewable_diesel_fuels = ["Biodiesel", "HDRD", "Other diesel fuel"]
    for fuel_type in renewable_diesel_fuels:
        supply = fuel_supply(fuel_type, "Diesel")
        assert _get_renewable_liquid_fuel_group(supply) == "Renewable"
        assert _get_renewable_liquid_fuel_category_label(supply) == "Renewable diesel"

    renewable_jet = fuel_supply("Alternative jet fuel", "Jet fuel")
    assert _get_renewable_liquid_fuel_group(renewable_jet) == "Renewable"
    assert (
        _get_renewable_liquid_fuel_category_label(renewable_jet)
        == "Renewable jet fuel"
    )

    non_renewable_diesel = fuel_supply(
        "Fossil-derived diesel", "Diesel", renewable=False
    )
    assert _get_renewable_liquid_fuel_group(non_renewable_diesel) == "Non-renewable"
    assert (
        _get_renewable_liquid_fuel_category_label(non_renewable_diesel)
        == "Non-renewable diesel"
    )

    electricity = fuel_supply("Electricity", "Diesel", unit_name="Kilowatt_hour")
    assert _get_renewable_liquid_fuel_group(electricity) is None
    assert _get_renewable_liquid_fuel_category_label(electricity) is None

    mismatched_supply_units = fuel_supply("Renewable gasoline", "Gasoline")
    mismatched_supply_units.units = SimpleNamespace(
        name="Kilowatt_hour", value="kWh"
    )
    assert _get_renewable_liquid_fuel_group(mismatched_supply_units) is None
    assert _get_renewable_liquid_fuel_category_label(mismatched_supply_units) is None

    propane = fuel_supply("Propane", "Other", renewable=False)
    assert _get_renewable_liquid_fuel_group(propane) is None
    assert _get_renewable_liquid_fuel_category_label(propane) is None


@pytest.mark.anyio
async def test_get_organization_fuel_supply_analytics_normalizes_petroleum_fuel_types(
    mock_db_session,
):
    repo = FuelSupplyRepository(db=mock_db_session)

    def fuel_supply(year, fuel_type, quantity, category):
        return SimpleNamespace(
            quantity=quantity,
            q1_quantity=None,
            q2_quantity=None,
            q3_quantity=None,
            q4_quantity=None,
            compliance_units=0,
            energy=0,
            units=QuantityUnitsEnum.Litres,
            fuel_type=SimpleNamespace(
                fuel_type=fuel_type,
                renewable=False,
                fossil_derived=fuel_type.startswith("Fossil-derived"),
                units="L",
            ),
            fuel_category=SimpleNamespace(category=category),
            provision_of_the_act=SimpleNamespace(name="Prescribed"),
            fuel_code=None,
            compliance_report=SimpleNamespace(
                update_date=None,
                compliance_period=SimpleNamespace(description=str(year)),
            ),
        )

    supplies = [
        fuel_supply(2023, "Petroleum-based diesel", 100, "Diesel"),
        fuel_supply(2024, "Fossil-derived diesel", 150, "Diesel"),
        fuel_supply(2023, "Petroleum-based gasoline", 200, "Gasoline"),
        fuel_supply(2024, "Fossil-derived gasoline", 100, "Gasoline"),
    ]
    result = MagicMock()
    result.scalars.return_value.all.return_value = supplies
    mock_db_session.execute = AsyncMock(return_value=result)

    analytics = await repo.get_organization_fuel_supply_analytics(1)
    yoy_by_fuel_type = {row["fuelType"]: row for row in analytics["fuel_type_yoy"]}

    assert analytics["total_by_fuel_type"] == {
        "Fossil-derived diesel": 250,
        "Fossil-derived gasoline": 300,
    }
    assert analytics["total_fuel_types"] == 2
    assert yoy_by_fuel_type["Fossil-derived diesel"]["priorYearVolume"] == 100
    assert yoy_by_fuel_type["Fossil-derived diesel"]["totalVolume"] == 150
    assert yoy_by_fuel_type["Fossil-derived diesel"]["pctChangeYoy"] == 50
    assert yoy_by_fuel_type["Fossil-derived diesel"]["isNew"] is False
    assert yoy_by_fuel_type["Fossil-derived gasoline"]["priorYearVolume"] == 200
    assert yoy_by_fuel_type["Fossil-derived gasoline"]["totalVolume"] == 100
    assert yoy_by_fuel_type["Fossil-derived gasoline"]["pctChangeYoy"] == -50
    assert yoy_by_fuel_type["Fossil-derived gasoline"]["isDiscontinued"] is False

    trend_keys = {
        (row["reportingYear"], row["fuelType"])
        for row in analytics["fuel_type_volume_trend"]
    }
    assert trend_keys == {
        ("2023", "Fossil-derived diesel"),
        ("2023", "Fossil-derived gasoline"),
        ("2024", "Fossil-derived diesel"),
        ("2024", "Fossil-derived gasoline"),
    }
    assert all(
        row["fossilDerived"] is True
        for row in analytics["fuel_type_volume_trend"]
        if row["fuelType"] in {"Fossil-derived diesel", "Fossil-derived gasoline"}
    )
