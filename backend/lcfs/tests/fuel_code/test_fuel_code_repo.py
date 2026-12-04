from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from lcfs.db.models.fuel.FuelCodeListView import FuelCodeListView
import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import NoResultFound

from lcfs.db.models.fuel.AdditionalCarbonIntensity import AdditionalCarbonIntensity
from lcfs.db.models.fuel.EndUseType import EndUseType
from lcfs.db.models.fuel.EnergyDensity import EnergyDensity
from lcfs.db.models.fuel.EnergyEffectivenessRatio import EnergyEffectivenessRatio
from lcfs.db.models.fuel.ExpectedUseType import ExpectedUseType
from lcfs.db.models.fuel.FuelCategory import FuelCategory
from lcfs.db.models.fuel.FuelCode import FuelCode
from lcfs.db.models.fuel.FuelCodePrefix import FuelCodePrefix
from lcfs.db.models.fuel.FuelCodeStatus import FuelCodeStatus, FuelCodeStatusEnum
from lcfs.db.models.fuel.FuelType import FuelType
from lcfs.db.models.fuel.ProvisionOfTheAct import ProvisionOfTheAct
from lcfs.db.models.fuel.TargetCarbonIntensity import TargetCarbonIntensity
from lcfs.db.models.fuel.TransportMode import TransportMode
from lcfs.db.models.fuel.UnitOfMeasure import UnitOfMeasure
from lcfs.web.api.base import PaginationRequestSchema
from lcfs.web.api.fuel_code.repo import FuelCodeRepository
from lcfs.web.exception.exceptions import DatabaseException


class MockWindowRow:
    def __init__(self, **values):
        self._mapping = values
        for key, value in values.items():
            setattr(self, key, value)


@pytest.fixture
def mock_db():
    """Fixture for mocking the database session."""
    mock_session = AsyncMock()
    mock_session.execute = AsyncMock()
    mock_session.get_one = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.flush = AsyncMock()
    mock_session.refresh = AsyncMock()
    mock_session.scalar = AsyncMock()
    return mock_session


@pytest.fixture
def fuel_code_repo(mock_db):
    """Fixture for creating a repository with a mocked database."""
    repo = FuelCodeRepository()
    repo.db = mock_db
    return repo


@pytest.fixture
def valid_fuel_code():
    """Fixture for creating a repository with a mocked database."""
    fc = FuelCode(
        fuel_code_id=5,
        fuel_suffix="105.0",
        prefix_id=1,  # Assuming prefix_id=1 exists
        fuel_type_id=1,  # Assuming fuel_type_id=1 exists
        company="Test Company",
        contact_name="Test Contact",
        contact_email="test@example.com",
        carbon_intensity=50.00,
        edrms="EDRMS-001",
        application_date=date.today(),
        feedstock="Corn",
        feedstock_location="USA",
        feedstock_misc="",
        co_processed="No",
        fuel_production_facility_city="CityA",
        fuel_production_facility_province_state="ProvinceA",
        fuel_production_facility_country="CountryA",
        last_updated=date.today(),
    )
    return fc


@pytest.mark.anyio
async def test_get_fuel_types(fuel_code_repo, mock_db):
    mock_fuel_type = FuelType(fuel_type_id=1, fuel_type="Diesel")
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [mock_fuel_type]

    mock_db.execute.return_value = mock_result
    result = await fuel_code_repo.get_fuel_types()
    assert len(result) == 1
    assert result[0] == mock_fuel_type
    mock_db.execute.assert_called_once()


@pytest.mark.anyio
async def test_get_formatted_fuel_types(fuel_code_repo, mock_db):
    # Setup mock data
    mock_fuel_type = FuelType(
        fuel_type_id=1,
        fuel_type="Diesel",
        default_carbon_intensity=80.0,
        units="gCO2e/MJ",
        unrecognized=False,
    )
    mock_result = MagicMock()
    mock_result.unique.return_value.scalars.return_value.all.return_value = [
        mock_fuel_type
    ]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_formatted_fuel_types()
    assert len(result) == 1
    assert result[0]["fuel_type"] == "Diesel"
    mock_db.execute.assert_called_once()

    # Test with compliance period
    mock_db.execute.reset_mock()
    mock_db.execute.return_value = mock_result
    fuel_code_repo.get_compliance_period_id = AsyncMock(return_value=1)

    result = await fuel_code_repo.get_formatted_fuel_types(compliance_period="2024")
    assert len(result) == 1
    assert result[0]["fuel_type"] == "Diesel"
    assert mock_db.execute.call_count > 0


@pytest.mark.anyio
async def test_get_fuel_type_by_name_found(fuel_code_repo, mock_db):
    mock_fuel_type = FuelType(fuel_type_id=2, fuel_type="Gasoline")
    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = mock_fuel_type
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_fuel_type_by_name("Gasoline")
    assert result == mock_fuel_type


@pytest.mark.anyio
async def test_get_fuel_type_by_name_not_found(fuel_code_repo, mock_db):
    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = None
    mock_db.execute.return_value = mock_result

    with pytest.raises(DatabaseException):
        await fuel_code_repo.get_fuel_type_by_name("Nonexistent")


@pytest.mark.anyio
async def test_get_fuel_type_by_id_found(fuel_code_repo, mock_db):
    mock_fuel_type = FuelType(fuel_type_id=3, fuel_type="Biofuel")
    mock_db.get_one.return_value = mock_fuel_type

    result = await fuel_code_repo.get_fuel_type_by_id(3)
    assert result == mock_fuel_type
    mock_db.get_one.assert_called_once()


@pytest.mark.anyio
async def test_get_fuel_type_by_id_not_found(fuel_code_repo, mock_db):
    mock_db.get_one.return_value = None
    with pytest.raises(DatabaseException):
        await fuel_code_repo.get_fuel_type_by_id(999)


@pytest.mark.anyio
async def test_get_fuel_categories(fuel_code_repo, mock_db):
    mock_fc = FuelCategory(
        fuel_category_id=1, category="Renewable", default_carbon_intensity=0
    )
    # Set up the mock chain correctly
    mock_result = MagicMock()
    mock_result.unique.return_value = mock_result
    mock_result.scalars.return_value = mock_result
    mock_result.all.return_value = [mock_fc]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_fuel_categories()
    assert len(result) == 1
    assert result[0] == mock_fc


@pytest.mark.anyio
async def test_get_fuel_category_by(fuel_code_repo, mock_db):
    mock_fc = FuelCategory(
        fuel_category_id=2, category="Fossil", default_carbon_intensity=0
    )
    # Set up the mock chain correctly
    mock_result = MagicMock()
    mock_result.unique = MagicMock(return_value=mock_result)
    mock_result.scalar_one_or_none = MagicMock(return_value=mock_fc)
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_fuel_category_by(category="Fossil")
    assert result == mock_fc


@pytest.mark.anyio
async def test_get_transport_modes(fuel_code_repo, mock_db):
    mock_tm = TransportMode(transport_mode_id=1, transport_mode="Truck")
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [mock_tm]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_transport_modes()
    assert len(result) == 1
    assert result[0] == mock_tm


@pytest.mark.anyio
async def test_get_transport_mode(fuel_code_repo, mock_db):
    mock_tm = TransportMode(transport_mode_id=10, transport_mode="Ship")
    mock_db.scalar.return_value = mock_tm

    result = await fuel_code_repo.get_transport_mode(10)
    assert result == mock_tm
    mock_db.scalar.assert_called_once()


@pytest.mark.anyio
async def test_get_transport_mode_by_name_found(fuel_code_repo, mock_db):
    mock_tm = TransportMode(transport_mode_id=1, transport_mode="Truck")
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = mock_tm
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_transport_mode_by_name("Truck")
    assert result == mock_tm


@pytest.mark.anyio
async def test_get_transport_mode_by_name_not_found(fuel_code_repo, mock_db):
    mock_result = MagicMock()
    mock_result.scalar_one.side_effect = NoResultFound
    mock_db.execute.return_value = mock_result

    with pytest.raises(DatabaseException):
        await fuel_code_repo.get_transport_mode_by_name("NonexistentMode")


@pytest.mark.anyio
async def test_get_fuel_code_prefixes(fuel_code_repo, mock_db):
    mock_prefix = FuelCodePrefix(fuel_code_prefix_id=1, prefix="BC")
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [mock_prefix]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_fuel_code_prefixes()
    assert len(result) == 1
    assert result[0] == mock_prefix


@pytest.mark.anyio
async def test_get_fuel_code_prefix(fuel_code_repo, mock_db):
    mock_prefix = FuelCodePrefix(fuel_code_prefix_id=2, prefix="AB")
    mock_db.get_one.return_value = mock_prefix

    result = await fuel_code_repo.get_fuel_code_prefix(2)
    assert result == mock_prefix


@pytest.mark.anyio
async def test_get_fuel_status_by_status(fuel_code_repo, mock_db):
    mock_status = FuelCodeStatus(
        fuel_code_status_id=1, status=FuelCodeStatusEnum.Approved
    )
    mock_result = MagicMock()
    mock_result.scalar.return_value = mock_status
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_fuel_status_by_status(FuelCodeStatusEnum.Approved)
    assert result == mock_status


@pytest.mark.anyio
async def test_get_expiring_fuel_codes(fuel_code_repo, mock_db):
    mock_fuel_code = FuelCode(
        fuel_code_id=1,
        fuel_suffix="101.0",
        expiration_date=date.today() + timedelta(days=30)
    )
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [mock_fuel_code]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_expiring_fuel_codes()
    assert len(result) == 1
    assert result[0] == mock_fuel_code


@pytest.mark.anyio
async def test_get_energy_densities(fuel_code_repo, mock_db):
    ed = EnergyDensity(energy_density_id=1, density=35.0)
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [ed]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_energy_densities()
    assert len(result) == 1
    assert result[0] == ed


@pytest.mark.anyio
async def test_get_energy_density(fuel_code_repo, mock_db):
    ed = EnergyDensity(energy_density_id=2, density=40.0)
    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = ed
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_energy_density(
        fuel_type_id=10, compliance_period_id=1
    )
    assert result == ed


@pytest.mark.anyio
async def test_get_energy_effectiveness_ratios(fuel_code_repo, mock_db):
    eer = EnergyEffectivenessRatio(eer_id=1, ratio=2.0)
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [eer]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_energy_effectiveness_ratios()
    assert len(result) == 1
    assert result[0] == eer


@pytest.mark.anyio
async def test_get_units_of_measure(fuel_code_repo, mock_db):
    uom = UnitOfMeasure(uom_id=1, name="gCO2e/MJ")
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [uom]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_units_of_measure()
    assert len(result) == 1
    assert result[0] == uom


@pytest.mark.anyio
async def test_get_expected_use_types(fuel_code_repo, mock_db):
    eut = ExpectedUseType(expected_use_type_id=1, name="Vehicle")
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [eut]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_expected_use_types()
    assert len(result) == 1
    assert result[0] == eut


@pytest.mark.anyio
async def test_get_fuel_code_bulletin_rows_current_includes_future_effective_codes(
    fuel_code_repo, mock_db
):
    # first execute() -> query rows, second scalar() -> count
    mock_result = MagicMock()
    mock_result.all.return_value = []
    mock_db.execute.return_value = mock_result
    mock_db.scalar.return_value = 0

    rows, total = await fuel_code_repo.get_fuel_code_bulletin_rows(
        compliance_period_start=date(2025, 3, 31),
        bulletin_type="current",
        offset=0,
        limit=25,
        conditions=[],
        sort_orders=[],
    )

    assert rows == []
    assert total == 0
    assert mock_db.execute.await_count == 1
    executed_stmt = mock_db.execute.await_args.args[0]
    stmt_sql = str(executed_stmt)

    assert "effective_date <" not in stmt_sql
    assert "effective_date >=" not in stmt_sql
    assert "expiration_date >=" in stmt_sql


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("period_start", "expected_cutoff"),
    [
        (date(2026, 3, 31), "2026-01-01"),
        (date(2027, 3, 31), "2027-01-01"),
    ],
)
async def test_bulletin_current_expiry_cutoff_tracks_reporting_year(
    fuel_code_repo, mock_db, period_start, expected_cutoff
):
    mock_result = MagicMock()
    mock_result.all.return_value = []
    mock_db.execute.return_value = mock_result
    mock_db.scalar.return_value = 0

    await fuel_code_repo.get_fuel_code_bulletin_rows(
        compliance_period_start=period_start,
        bulletin_type="current",
        conditions=[],
        sort_orders=[],
    )

    sql = str(
        mock_db.execute.await_args.args[0].compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    assert f"vw_fuel_code_base.expiration_date >= '{expected_cutoff}'" in sql


@pytest.mark.anyio
async def test_get_fuel_code_bulletin_rows_archived_is_inverse_of_current(
    fuel_code_repo, mock_db
):
    mock_result = MagicMock()
    mock_result.all.return_value = []
    mock_db.execute.return_value = mock_result
    mock_db.scalar.return_value = 0

    rows, total = await fuel_code_repo.get_fuel_code_bulletin_rows(
        compliance_period_start=date(2025, 3, 31),
        bulletin_type="archived",
        offset=0,
        limit=25,
        conditions=[],
        sort_orders=[],
    )

    assert rows == []
    assert total == 0
    executed_stmt = mock_db.execute.await_args.args[0]
    stmt_sql = str(executed_stmt)

    # archived branch applies inverse (~current_conditions)
    assert "NOT (" in stmt_sql
    assert "effective_date <" not in stmt_sql
    assert "expiration_date >=" in stmt_sql


@pytest.mark.anyio
@pytest.mark.parametrize("bulletin_type", ["current", "archived"])
async def test_bulletin_default_order_uses_numeric_fuel_suffix(
    fuel_code_repo, mock_db, bulletin_type
):
    mock_result = MagicMock()
    mock_result.all.return_value = []
    mock_db.execute.return_value = mock_result
    mock_db.scalar.return_value = 0

    await fuel_code_repo.get_fuel_code_bulletin_rows(
        compliance_period_start=date(2025, 3, 31),
        bulletin_type=bulletin_type,
        conditions=[],
        sort_orders=[],
    )

    sql = str(
        mock_db.execute.await_args.args[0].compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    assert (
        "ORDER BY vw_fuel_code_base.prefix ASC, "
        "CAST(split_part(vw_fuel_code_base.fuel_suffix, '.', 1) AS BIGINT), "
        "CAST(split_part(vw_fuel_code_base.fuel_suffix, '.', 2) AS INTEGER), "
        "vw_fuel_code_base.effective_date DESC"
    ) in sql


@pytest.mark.anyio
@pytest.mark.parametrize("direction", ["asc", "desc"])
async def test_bulletin_fuel_code_sort_uses_numeric_fuel_suffix(
    fuel_code_repo, mock_db, direction
):
    mock_result = MagicMock()
    mock_result.all.return_value = []
    mock_db.execute.return_value = mock_result
    mock_db.scalar.return_value = 0

    await fuel_code_repo.get_fuel_code_bulletin_rows(
        compliance_period_start=date(2025, 3, 31),
        bulletin_type="archived",
        conditions=[],
        sort_orders=[SimpleNamespace(field="fuel_code", direction=direction)],
    )

    sql = str(
        mock_db.execute.await_args.args[0].compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    sort_direction = "ASC" if direction == "asc" else "DESC"
    assert (
        f"ORDER BY vw_fuel_code_base.prefix {sort_direction}, "
        "CAST(split_part(vw_fuel_code_base.fuel_suffix, '.', 1) AS BIGINT) "
        f"{sort_direction}, "
        "CAST(split_part(vw_fuel_code_base.fuel_suffix, '.', 2) AS INTEGER) "
        f"{sort_direction}"
    ) in sql


def test_get_fuel_code_bulletin_pagination_params_accepts_fuel_code_filter(
    fuel_code_repo,
):
    pagination = PaginationRequestSchema.model_validate(
        {
            "page": 1,
            "size": 25,
            "filters": [
                {
                    "field": "fuelCode",
                    "filterType": "text",
                    "type": "contains",
                    "filter": "BCLCF",
                }
            ],
            "sortOrders": [],
        }
    )

    conditions, sort_orders = fuel_code_repo.get_fuel_code_bulletin_pagination_params(
        pagination
    )

    assert sort_orders == []
    assert len(conditions) == 1
    compiled_condition = str(
        conditions[0].compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    assert "concat" in compiled_condition
    assert "fuel_suffix" in compiled_condition
    assert "LIKE" in compiled_condition
    assert "%bclcf%" in compiled_condition


def test_get_fuel_code_bulletin_pagination_params_filters_effective_date_as_date(
    fuel_code_repo,
):
    pagination = PaginationRequestSchema.model_validate(
        {
            "page": 1,
            "size": 25,
            "filters": [
                {
                    "field": "effectiveDate",
                    "filterType": "date",
                    "type": "equals",
                    "dateFrom": "2025-12-31",
                }
            ],
            "sortOrders": [],
        }
    )

    conditions, sort_orders = fuel_code_repo.get_fuel_code_bulletin_pagination_params(
        pagination
    )

    assert sort_orders == []
    assert len(conditions) == 1
    compiled_condition = str(
        conditions[0].compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    assert "CAST" in compiled_condition
    assert "effective_date AS DATE" in compiled_condition
    assert "date('2025-12-31')" in compiled_condition


@pytest.mark.anyio
async def test_get_expected_use_type_by_name(fuel_code_repo, mock_db):
    eut = ExpectedUseType(expected_use_type_id=2, name="Heating")
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = eut
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_expected_use_type_by_name("Heating")
    assert result == eut


@pytest.mark.anyio
async def test_get_fuel_codes_paginated(fuel_code_repo, mock_db):
    # Window function returns Row objects with a _wf_total attribute.
    fc = MockWindowRow(_wf_total=1, fuel_code_id=1, fuel_suffix="101.0")
    page_result = MagicMock()
    page_result.all.return_value = [fc]
    feedstock_result = MagicMock()
    feedstock_result.all.return_value = [(1, "Truck", 125)]
    finished_result = MagicMock()
    finished_result.all.return_value = [(1, "Rail", 320)]
    mock_db.execute.side_effect = [page_result, feedstock_result, finished_result]

    pagination = MagicMock(page=1, size=10, filters=[], sort_orders=[])
    result, count = await fuel_code_repo.get_fuel_codes_paginated(pagination)
    assert len(result) == 1
    assert result[0]["fuel_code_id"] == 1
    assert result[0]["feedstock_fuel_transport_modes"] == [
        {"transport_mode": "Truck", "distance": 125}
    ]
    assert result[0]["finished_fuel_transport_modes"] == [
        {"transport_mode": "Rail", "distance": 320}
    ]
    assert count == 1
    assert mock_db.execute.call_count == 3


def _make_paginate_mock():
    """Return a mock execute result for the window-function pagination pattern (empty page)."""
    mock_result = MagicMock()
    mock_result.all.return_value = []
    return mock_result


@pytest.mark.anyio
async def test_get_fuel_codes_paginated_exclude_archived_filters_by_date(
    fuel_code_repo, mock_db
):
    mock_db.execute.return_value = _make_paginate_mock()
    pagination = MagicMock(page=1, size=10, filters=[], sort_orders=[])

    result, count = await fuel_code_repo.get_fuel_codes_paginated(
        pagination,
        exclude_archived=True,
        compliance_period_start=date(2026, 3, 31),
    )

    assert result == []
    assert count == 0
    stmt_sql = str(mock_db.execute.call_args_list[0].args[0])
    assert "effective_date" in stmt_sql
    assert "expiration_date" in stmt_sql


@pytest.mark.anyio
async def test_get_fuel_codes_paginated_no_date_filter_by_default(
    fuel_code_repo, mock_db
):
    mock_db.execute.return_value = _make_paginate_mock()
    pagination = MagicMock(page=1, size=10, filters=[], sort_orders=[])

    await fuel_code_repo.get_fuel_codes_paginated(pagination)

    stmt_sql = str(mock_db.execute.call_args_list[0].args[0])
    # effective_date appears as a column name in the SELECT clause but should
    # not appear as a WHERE-clause filter parameter when no date filter is active
    assert ":effective_date_1" not in stmt_sql


@pytest.mark.anyio
async def test_get_fuel_codes_paginated_compliance_period_end_is_march_31(
    fuel_code_repo, mock_db
):
    mock_db.execute.return_value = _make_paginate_mock()
    pagination = MagicMock(page=1, size=10, filters=[], sort_orders=[])

    await fuel_code_repo.get_fuel_codes_paginated(
        pagination,
        exclude_archived=True,
        compliance_period_start=date(2025, 3, 31),
    )

    # SQLAlchemy uses parameter binding, so compile with literal_binds to
    # verify the computed compliance_period_end date (2025+1 = 2026-03-31)
    stmt = mock_db.execute.call_args_list[0].args[0]
    compiled = stmt.compile(compile_kwargs={"literal_binds": True})
    stmt_sql = str(compiled)
    assert "2026-03-31" in stmt_sql


@pytest.mark.anyio
async def test_get_fuel_codes_paginated_filters_by_organization_id(
    fuel_code_repo, mock_db
):
    fc = MockWindowRow(_wf_total=1, fuel_code_id=1, fuel_suffix="101.0")
    page_result = MagicMock()
    page_result.all.return_value = [fc]
    feedstock_result = MagicMock()
    feedstock_result.all.return_value = []
    finished_result = MagicMock()
    finished_result.all.return_value = []
    mock_db.execute.side_effect = [page_result, feedstock_result, finished_result]

    pagination = MagicMock(page=1, size=10, filters=[], sort_orders=[])
    result, count = await fuel_code_repo.get_fuel_codes_paginated(
        pagination, organization_id=42
    )
    assert len(result) == 1
    assert count == 1
    assert mock_db.execute.call_count == 3

    # The organization_id and Approved filters appear inside the windowed
    # subquery SQL
    stmt = mock_db.execute.call_args_list[0].args[0]
    stmt_sql = str(stmt.compile(compile_kwargs={"literal_binds": True}))
    assert "fuel_code.organization_id = " in stmt_sql
    assert "'Approved'" in stmt_sql
    assert "lower(vw_fuel_code_base.company)" not in stmt_sql


@pytest.mark.anyio
async def test_get_fuel_codes_paginated_skips_organization_filter_when_omitted(
    fuel_code_repo, mock_db
):
    mock_db.execute.return_value = _make_paginate_mock()
    pagination = MagicMock(page=1, size=10, filters=[], sort_orders=[])
    await fuel_code_repo.get_fuel_codes_paginated(pagination)

    stmt = mock_db.execute.call_args_list[0].args[0]
    stmt_sql = str(stmt.compile(compile_kwargs={"literal_binds": True}))
    assert "fuel_code.organization_id = " not in stmt_sql
    assert "'Approved'" not in stmt_sql


@pytest.mark.anyio
@pytest.mark.parametrize("direction", ["asc", "desc"])
async def test_get_fuel_codes_paginated_sorts_suffix_as_two_integers(
    fuel_code_repo, mock_db, direction
):
    mock_db.execute.return_value = _make_paginate_mock()
    pagination = PaginationRequestSchema.model_validate(
        {
            "page": 1,
            "size": 10,
            "sortOrders": [{"field": "fuelSuffix", "direction": direction}],
        }
    )

    await fuel_code_repo.get_fuel_codes_paginated(pagination)

    stmt_sql = str(
        mock_db.execute.await_args.args[0].compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    sort_direction = "ASC" if direction == "asc" else "DESC"
    assert (
        "ORDER BY CAST(split_part(vw_fuel_code_base.fuel_suffix, '.', 1) "
        f"AS BIGINT) {sort_direction}, "
        "CAST(split_part(vw_fuel_code_base.fuel_suffix, '.', 2) AS INTEGER) "
        f"{sort_direction}"
    ) in stmt_sql


@pytest.mark.anyio
async def test_get_fuel_code_group_detail_orders_iterations_by_numeric_suffix(
    fuel_code_repo, mock_db
):
    source_fc = FuelCode(fuel_code_id=1, prefix_id=1, fuel_suffix="100.1")
    latest_fc = FuelCode(fuel_code_id=10, prefix_id=1, fuel_suffix="100.10")
    iteration_rows = [
        SimpleNamespace(
            fuel_code_id=10,
            prefix="C-BCLCF-",
            fuel_suffix="100.10",
            status=FuelCodeStatusEnum.Draft.value,
        ),
        SimpleNamespace(
            fuel_code_id=9,
            prefix="C-BCLCF-",
            fuel_suffix="100.9",
            status=FuelCodeStatusEnum.Draft.value,
        ),
    ]
    iterations_result = MagicMock()
    iterations_result.unique.return_value.scalars.return_value.all.return_value = (
        iteration_rows
    )
    volume_result = MagicMock()
    volume_result.all.return_value = []
    mock_db.scalar.side_effect = [source_fc, latest_fc]
    mock_db.execute.side_effect = [iterations_result, volume_result]

    latest, iterations, volume = await fuel_code_repo.get_fuel_code_group_detail(1)

    assert latest == latest_fc
    assert iterations == iteration_rows
    assert volume == []

    iteration_stmt = mock_db.execute.await_args_list[0].args[0]
    stmt_sql = str(
        iteration_stmt.compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    assert "ORDER BY" in stmt_sql
    assert "CAST(split_part" in stmt_sql
    assert "AS INTEGER) DESC" in stmt_sql
    assert "vw_fuel_code_base.fuel_suffix DESC" not in stmt_sql

    volume_stmt = mock_db.execute.await_args_list[1].args[0]
    volume_sql = str(
        volume_stmt.compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    assert "compliance_report_status.status != 'Draft'" in volume_sql


@pytest.mark.anyio
async def test_get_fuel_code_group_detail_excludes_draft_supply_volume(
    dbsession, monkeypatch
):
    """Fuel-code volume history includes submitted supply and excludes Draft."""
    from sqlalchemy import select

    from lcfs.db.base import ActionTypeEnum
    from lcfs.db.models.compliance import (
        CompliancePeriod,
        ComplianceReport,
        ComplianceReportStatus,
        FuelSupply,
    )
    from lcfs.db.models.compliance.ComplianceReport import (
        QuantityUnitsEnum,
        ReportingFrequency,
    )
    from lcfs.db.models.fuel import (
        FuelCategory,
        FuelCode,
        FuelCodePrefix,
        FuelCodeStatus,
        FuelType,
        ProvisionOfTheAct,
    )
    from lcfs.db.models.fuel.FuelCodeStatus import FuelCodeStatusEnum
    from lcfs.db.models.organization import Organization

    period = (await dbsession.execute(select(CompliancePeriod).limit(1))).scalar_one()
    organization = (await dbsession.execute(select(Organization).limit(1))).scalar_one()
    submitted_status = (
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
    approved_fuel_code_status = (
        await dbsession.execute(
            select(FuelCodeStatus).where(
                FuelCodeStatus.status == FuelCodeStatusEnum.Approved
            )
        )
    ).scalar_one()
    prefix = (
        await dbsession.execute(
            select(FuelCodePrefix).where(FuelCodePrefix.prefix == "BCLCF")
        )
    ).scalar_one()
    fuel_type = (await dbsession.execute(select(FuelType).limit(1))).scalar_one()
    category = (
        await dbsession.execute(select(FuelCategory).limit(1))
    ).scalar_one()
    provision = (
        await dbsession.execute(select(ProvisionOfTheAct).limit(1))
    ).scalar_one()

    fuel_code = FuelCode(
        prefix_id=prefix.fuel_code_prefix_id,
        fuel_status_id=approved_fuel_code_status.fuel_code_status_id,
        fuel_suffix="999998.0",
        company="Draft visibility test",
        carbon_intensity=10,
        edrms="Draft visibility test",
        application_date=date.today(),
        fuel_type_id=fuel_type.fuel_type_id,
        feedstock="Test feedstock",
        feedstock_location="BC",
        co_processed="No",
    )
    submitted_report = ComplianceReport(
        compliance_period_id=period.compliance_period_id,
        organization_id=organization.organization_id,
        current_status_id=submitted_status.compliance_report_status_id,
        version=0,
        reporting_frequency=ReportingFrequency.ANNUAL,
    )
    draft_report = ComplianceReport(
        compliance_period_id=period.compliance_period_id,
        organization_id=organization.organization_id,
        current_status_id=draft_status.compliance_report_status_id,
        version=0,
        reporting_frequency=ReportingFrequency.ANNUAL,
    )
    dbsession.add_all([fuel_code, submitted_report, draft_report])
    await dbsession.flush()

    dbsession.add_all(
        [
            FuelSupply(
                compliance_report_id=submitted_report.compliance_report_id,
                quantity=100,
                units=QuantityUnitsEnum.Litres,
                fuel_category_id=category.fuel_category_id,
                fuel_code_id=fuel_code.fuel_code_id,
                fuel_type_id=fuel_type.fuel_type_id,
                provision_of_the_act_id=provision.provision_of_the_act_id,
                group_uuid="fuel-code-draft-visibility-submitted",
                version=0,
                action_type=ActionTypeEnum.CREATE,
            ),
            FuelSupply(
                compliance_report_id=draft_report.compliance_report_id,
                quantity=900,
                units=QuantityUnitsEnum.Litres,
                fuel_category_id=category.fuel_category_id,
                fuel_code_id=fuel_code.fuel_code_id,
                fuel_type_id=fuel_type.fuel_type_id,
                provision_of_the_act_id=provision.provision_of_the_act_id,
                group_uuid="fuel-code-draft-visibility-draft",
                version=0,
                action_type=ActionTypeEnum.CREATE,
            ),
        ]
    )
    await dbsession.flush()

    # The test database omits vw_fuel_code_base. Stub only the view-backed
    # iteration lookup; keep the detail query and volume aggregation real.
    real_execute = dbsession.execute
    iteration_result = MagicMock()
    iteration_result.unique.return_value.scalars.return_value.all.return_value = [
        SimpleNamespace(
            fuel_code_id=fuel_code.fuel_code_id,
            status=FuelCodeStatusEnum.Approved.value,
        )
    ]

    async def execute_with_fuel_code_view_stub(statement, *args, **kwargs):
        if any(
            description.get("entity") is FuelCodeListView
            for description in statement.column_descriptions
        ):
            return iteration_result
        return await real_execute(statement, *args, **kwargs)

    monkeypatch.setattr(dbsession, "execute", execute_with_fuel_code_view_stub)

    latest, iterations, volume_rows = (
        await FuelCodeRepository(db=dbsession).get_fuel_code_group_detail(
            fuel_code.fuel_code_id
        )
    )

    assert latest.fuel_code_id == fuel_code.fuel_code_id
    assert [row.fuel_code_id for row in iterations] == [fuel_code.fuel_code_id]
    assert len(volume_rows) == 1
    assert volume_rows[0].year == period.description
    assert volume_rows[0].total_volume == 100


@pytest.mark.anyio
async def test_get_fuel_code_statuses(fuel_code_repo, mock_db):
    fcs = FuelCodeStatus(fuel_code_status_id=1, status=FuelCodeStatusEnum.Approved)
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = [fcs]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_fuel_code_statuses()
    assert len(result) == 1
    assert result[0] == fcs


@pytest.mark.anyio
async def test_create_fuel_code(fuel_code_repo, mock_db, valid_fuel_code):
    mock_db.flush = AsyncMock()
    mock_db.scalar.return_value = valid_fuel_code

    result = await fuel_code_repo.create_fuel_code(valid_fuel_code)
    assert result == valid_fuel_code
    mock_db.add.assert_called_once_with(valid_fuel_code)


@pytest.mark.anyio
async def test_get_fuel_code(fuel_code_repo, mock_db, valid_fuel_code):
    mock_db.scalar.return_value = valid_fuel_code
    result = await fuel_code_repo.get_fuel_code(1)
    assert result == valid_fuel_code


@pytest.mark.anyio
async def test_get_fuel_code_status_enum(fuel_code_repo, mock_db):
    fcs = FuelCodeStatus(fuel_code_status_id=2, status=FuelCodeStatusEnum.Deleted)
    mock_db.scalar.return_value = fcs
    result = await fuel_code_repo.get_fuel_code_status(FuelCodeStatusEnum.Deleted)
    assert result == fcs


@pytest.mark.anyio
async def test_get_fuel_code_status_recommended(fuel_code_repo, mock_db):
    """Test getting Recommended fuel code status."""
    fcs = FuelCodeStatus(fuel_code_status_id=3, status=FuelCodeStatusEnum.Recommended)
    mock_db.scalar.return_value = fcs
    result = await fuel_code_repo.get_fuel_code_status(FuelCodeStatusEnum.Recommended)
    assert result == fcs
    assert result.status == FuelCodeStatusEnum.Recommended


@pytest.mark.anyio
async def test_update_fuel_code(fuel_code_repo, mock_db, valid_fuel_code):
    mock_db.flush = AsyncMock()
    mock_db.refresh = AsyncMock()
    updated = await fuel_code_repo.update_fuel_code(valid_fuel_code)
    assert updated.fuel_code_id == 5


@pytest.mark.anyio
async def test_delete_fuel_code(fuel_code_repo, mock_db):
    mock_delete_status = FuelCodeStatus(
        fuel_code_status_id=3, status=FuelCodeStatusEnum.Deleted
    )
    mock_execute_result = MagicMock()
    mock_execute_result.scalar.return_value = mock_delete_status
    mock_db.execute.return_value = mock_execute_result

    mock_db.flush = AsyncMock()

    await fuel_code_repo.delete_fuel_code(10)
    mock_db.execute.assert_awaited()  # Check that execute was awaited


@pytest.mark.anyio
async def test_get_distinct_company_names(fuel_code_repo, mock_db):
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = ["CompanyA", "CompanyB"]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_distinct_company_names("Com")
    assert len(result) == 2


@pytest.mark.anyio
async def test_get_contact_names_by_company(fuel_code_repo, mock_db):
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = ["John Doe", "Jane Doe"]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_contact_names_by_company("CompanyA", "J")
    assert len(result) == 2


@pytest.mark.anyio
async def test_get_contact_email_by_company_and_name(fuel_code_repo, mock_db):
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = ["john@example.com"]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_contact_email_by_company_and_name(
        "CompanyA", "John Doe", "john@"
    )
    assert len(result) == 1


@pytest.mark.anyio
async def test_get_distinct_fuel_codes_by_code(fuel_code_repo, mock_db):
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = ["101.0", "101.1"]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_distinct_fuel_codes_by_code("101", "BC")
    assert len(result) == 2

    statement = mock_db.execute.await_args.args[0]
    stmt_sql = str(
        statement.compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )
    assert (
        "ORDER BY CAST(split_part(fuel_code.fuel_suffix, '.', 1) AS BIGINT), "
        "CAST(split_part(fuel_code.fuel_suffix, '.', 2) AS INTEGER)"
    ) in stmt_sql

    compiled = statement.compile(dialect=postgresql.dialect())
    compiled_sql = " ".join(str(compiled).split())
    selected_expressions = compiled_sql.split(" FROM ", 1)[0]
    ordered_expressions = compiled_sql.split(" ORDER BY ", 1)[1].split(
        " LIMIT", 1
    )[0]
    selected_parameters = {
        name
        for name in compiled.params
        if f"%({name})s" in selected_expressions
    }
    ordered_parameters = {
        name
        for name in compiled.params
        if f"%({name})s" in ordered_expressions
    }
    assert ordered_parameters <= selected_parameters


@pytest.mark.anyio
async def test_get_fuel_code_by_code_prefix(fuel_code_repo, mock_db):
    fc = FuelCode(fuel_code_id=10, fuel_suffix="200.0")
    mock_result = MagicMock()
    mock_result.unique.return_value.scalars.return_value.all.return_value = [fc]
    mock_db.execute.return_value = mock_result

    # Mock the next available suffix
    fuel_code_repo.get_next_available_sub_version_fuel_code_by_prefix = AsyncMock(
        return_value="200.1"
    )

    result = await fuel_code_repo.get_fuel_code_by_code_prefix("200.0", "BC")
    assert len(result) == 1
    assert result[0].fuel_suffix == "200.1"


@pytest.mark.anyio
async def test_validate_fuel_code(fuel_code_repo, mock_db):
    # Mock no existing code
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.validate_fuel_code("300.0", 1)
    assert result == "300.0"

    # Mock existing code
    mock_result.scalar_one_or_none.return_value = FuelCode(
        fuel_code_id=5, fuel_suffix="300.0"
    )
    mock_db.execute.return_value = mock_result
    fuel_code_repo.get_next_available_sub_version_fuel_code_by_prefix = AsyncMock(
        return_value="300.1"
    )
    result = await fuel_code_repo.validate_fuel_code("300.0", 1)
    assert result == "300.1"


@pytest.mark.anyio
async def test_validate_fuel_code_rolls_over_iteration_with_shared_sequence(
    fuel_code_repo, mock_db
):
    existing_code = FuelCode(
        fuel_code_id=5,
        fuel_suffix="999.9",
        fuel_code_prefix=FuelCodePrefix(fuel_code_prefix_id=1, prefix="BCLCF"),
    )
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = existing_code
    mock_db.execute.return_value = mock_result
    fuel_code_repo.get_next_available_sub_version_fuel_code_by_prefix = AsyncMock(
        return_value="999.10"
    )
    fuel_code_repo.get_next_available_fuel_code_by_prefix = AsyncMock(
        return_value="1000.0"
    )

    result = await fuel_code_repo.validate_fuel_code("999.9", 1)

    assert result == "1000.0"
    fuel_code_repo.get_next_available_fuel_code_by_prefix.assert_awaited_once_with(
        "BCLCF"
    )


@pytest.mark.anyio
async def test_get_next_available_fuel_code_by_prefix(fuel_code_repo, mock_db):
    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one_or_none.return_value = "102.0"
    mock_db.execute.return_value = mock_execute_result

    result = await fuel_code_repo.get_next_available_fuel_code_by_prefix("BC")
    assert result == "102.0"


@pytest.mark.anyio
async def test_get_next_available_fuel_code_by_prefix(fuel_code_repo, mock_db):
    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one_or_none.return_value = "001.0"
    mock_db.execute.return_value = mock_execute_result

    result = await fuel_code_repo.get_next_available_fuel_code_by_prefix("PROXY")
    assert result == "001.0"


@pytest.mark.anyio
async def test_get_next_available_sub_version_fuel_code_by_prefix(
    fuel_code_repo, mock_db
):
    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one_or_none.return_value = "200.1"
    mock_db.execute.return_value = mock_execute_result

    result = await fuel_code_repo.get_next_available_sub_version_fuel_code_by_prefix(
        "200", 1
    )
    assert result == "200.1"


@pytest.mark.anyio
async def test_get_latest_fuel_codes(fuel_code_repo, mock_db, valid_fuel_code):
    prefix = FuelCodePrefix(fuel_code_prefix_id=1, prefix="BC")
    valid_fuel_code.fuel_code_prefix = prefix

    mock_result = MagicMock()
    mock_result.unique.return_value.scalars.return_value.all.return_value = [
        valid_fuel_code
    ]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_latest_fuel_codes()
    assert len(result) == 1
    # The code increments the version, e.g. "BC101.0" -> "BC101.1"
    # Assuming suffix "105.0":
    assert result[0]["fuel_code"].endswith(".1")


@pytest.mark.anyio
async def test_get_fuel_code_field_options(fuel_code_repo, mock_db):
    mock_execute_result = MagicMock()
    mock_execute_result.all.return_value = [
        ("CompanyA", "Corn", "USA", None, None, "John Doe", "john@example.com")
    ]
    mock_db.execute.return_value = mock_execute_result

    result = await fuel_code_repo.get_fuel_code_field_options()
    assert len(result) == 1


@pytest.mark.anyio
async def test_get_fp_locations(fuel_code_repo, mock_db):
    mock_execute_result = MagicMock()
    mock_execute_result.all.return_value = [("CityA", "ProvinceA", "CountryA")]
    mock_db.execute.return_value = mock_execute_result

    result = await fuel_code_repo.get_fp_locations()
    assert len(result) == 1


@pytest.mark.anyio
async def test_get_fuel_code_by_name(fuel_code_repo, mock_db):
    fc = FuelCode(fuel_code_id=50, fuel_suffix="150.0")
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = fc
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_fuel_code_by_name("BC150.0")
    assert result == fc


@pytest.mark.anyio
async def test_get_provision_of_the_act_by_name(fuel_code_repo, mock_db):
    poa = ProvisionOfTheAct(provision_of_the_act_id=1, name="Act Name")
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = poa
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_provision_of_the_act_by_name("Act Name")
    assert result == poa


@pytest.mark.anyio
async def test_get_energy_effectiveness_ratio(fuel_code_repo, mock_db):
    eer = EnergyEffectivenessRatio(eer_id=1, ratio=1.5)
    mock_result = MagicMock()
    mock_result.scalars.return_value.first.return_value = eer
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_energy_effectiveness_ratio(
        fuel_type_id=1, fuel_category_id=2, compliance_period_id=3, end_use_type_id=4
    )
    assert result == eer


@pytest.mark.anyio
async def test_get_target_carbon_intensity(fuel_code_repo, mock_db):
    tci = TargetCarbonIntensity(
        target_carbon_intensity_id=1, target_carbon_intensity=50.0
    )
    # Set up the mock chain correctly
    mock_result = MagicMock()
    mock_result.unique = MagicMock(return_value=mock_result)
    mock_result.scalar_one_or_none = MagicMock(return_value=tci)
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_target_carbon_intensity(1, "2024")
    assert result == tci


@pytest.mark.anyio
async def test_get_standardized_fuel_data(fuel_code_repo, mock_db):
    # Mock dependencies
    mock_fuel_type = FuelType(
        fuel_type_id=1,
        fuel_type="Diesel",
        default_carbon_intensity=80.0,
        unrecognized=False,  # Important for the logic branch
    )
    mock_db.get_one.return_value = mock_fuel_type

    # Mock get_compliance_period_id separately
    fuel_code_repo.get_compliance_period_id = AsyncMock(return_value=1)

    # Mock get_default_carbon_intensity
    fuel_code_repo.get_default_carbon_intensity = AsyncMock(return_value=80.0)

    # Mock get_fuel_category_by
    mock_fuel_category = FuelCategory(fuel_category_id=2, category="Diesel")
    fuel_code_repo.get_fuel_category_by = AsyncMock(return_value=mock_fuel_category)

    # Create mock objects
    mock_energy_density = EnergyDensity(
        energy_density_id=1, density=35.0, fuel_type_id=1, compliance_period_id=1
    )

    mock_eer = EnergyEffectivenessRatio(
        eer_id=1,
        fuel_type_id=1,
        fuel_category_id=2,
        compliance_period_id=1,
        end_use_type_id=3,
        ratio=2.0,
    )

    mock_tci = TargetCarbonIntensity(
        target_carbon_intensity_id=1, target_carbon_intensity=50.0
    )

    mock_aci = AdditionalCarbonIntensity(additional_uci_id=1, intensity=5.0)

    # Set up mock responses for each query
    mock_responses = [
        # For get_energy_density
        MagicMock(
            scalars=MagicMock(
                return_value=MagicMock(
                    first=MagicMock(return_value=mock_energy_density)
                )
            )
        ),
        # For get_energy_effectiveness_ratio
        MagicMock(
            scalars=MagicMock(
                return_value=MagicMock(first=MagicMock(return_value=mock_eer))
            )
        ),
        # For get_target_carbon_intensity
        MagicMock(
            unique=MagicMock(
                return_value=MagicMock(scalar_one=MagicMock(return_value=mock_tci))
            )
        ),
        # For get_additional_carbon_intensity
        MagicMock(
            scalars=MagicMock(
                return_value=MagicMock(one_or_none=MagicMock(return_value=mock_aci))
            )
        ),
    ]

    # Set up mock.execute with side effects
    mock_db.execute = AsyncMock(side_effect=mock_responses)

    # Call the method under test
    result = await fuel_code_repo.get_standardized_fuel_data(
        fuel_type_id=1, fuel_category_id=2, end_use_id=3, compliance_period="2024"
    )

    # Verify results
    assert result.effective_carbon_intensity == 80.0
    assert result.target_ci == 50.0
    assert result.eer == 2.0
    assert result.energy_density == 35.0
    assert result.uci == 5.0

    # Verify method calls
    assert mock_db.execute.await_count == 4
    fuel_code_repo.get_compliance_period_id.assert_awaited_once_with("2024")
    fuel_code_repo.get_default_carbon_intensity.assert_awaited_once_with(
        fuel_type_id=1, compliance_period="2024"
    )


@pytest.mark.anyio
async def test_get_standardized_fuel_data(fuel_code_repo, mock_db):
    """Test retrieving standardized fuel data with all related calculations"""
    # Mock dependencies
    mock_fuel_type = FuelType(
        fuel_type_id=1,
        fuel_type="Diesel",
        default_carbon_intensity=80.0,
        unrecognized=False,
    )
    mock_db.get_one.return_value = mock_fuel_type

    # Directly mock the repository methods
    fuel_code_repo.get_compliance_period_id = AsyncMock(return_value=1)
    fuel_code_repo.get_default_carbon_intensity = AsyncMock(return_value=80.0)
    fuel_code_repo.get_fuel_category_by = AsyncMock(
        return_value=FuelCategory(fuel_category_id=2, category="Diesel")
    )

    # Create objects we'll return from the mocks
    mock_energy_density = EnergyDensity(
        energy_density_id=1, density=35.0, fuel_type_id=1, compliance_period_id=1
    )
    mock_eer = EnergyEffectivenessRatio(
        eer_id=1,
        fuel_type_id=1,
        fuel_category_id=2,
        compliance_period_id=1,
        end_use_type_id=3,
        ratio=2.0,
    )
    mock_tci = TargetCarbonIntensity(
        target_carbon_intensity_id=1, target_carbon_intensity=50.0
    )
    mock_aci = AdditionalCarbonIntensity(additional_uci_id=1, intensity=5.0)

    # Mock these methods directly to avoid complex chaining issues
    fuel_code_repo.get_energy_density = AsyncMock(return_value=mock_energy_density)
    fuel_code_repo.get_energy_effectiveness_ratio = AsyncMock(return_value=mock_eer)
    fuel_code_repo.get_target_carbon_intensity = AsyncMock(return_value=mock_tci)
    fuel_code_repo.get_additional_carbon_intensity = AsyncMock(return_value=mock_aci)

    # Call the method under test
    result = await fuel_code_repo.get_standardized_fuel_data(
        fuel_type_id=1, fuel_category_id=2, end_use_id=3, compliance_period="2024"
    )

    # Verify results
    assert result.effective_carbon_intensity == 80.0
    assert result.target_ci == 50.0
    assert result.eer == 2.0
    assert result.energy_density == 35.0
    assert result.uci == 5.0

    # Verify that our mocked methods were called correctly
    fuel_code_repo.get_compliance_period_id.assert_awaited_once_with("2024")
    fuel_code_repo.get_default_carbon_intensity.assert_awaited_once_with(
        fuel_type_id=1, compliance_period="2024"
    )
    fuel_code_repo.get_energy_density.assert_awaited_once()
    fuel_code_repo.get_energy_effectiveness_ratio.assert_awaited_once()
    fuel_code_repo.get_target_carbon_intensity.assert_awaited_once()
    fuel_code_repo.get_additional_carbon_intensity.assert_awaited_once()


def _mock_lookups_without_eer(fuel_code_repo, mock_db):
    """Every lookup get_standardized_fuel_data makes succeeds except the EER."""
    mock_db.get_one.return_value = FuelType(
        fuel_type_id=1,
        fuel_type="Electricity",
        default_carbon_intensity=80.0,
        unrecognized=False,
    )
    fuel_code_repo.get_compliance_period_id = AsyncMock(return_value=1)
    fuel_code_repo.get_default_carbon_intensity = AsyncMock(return_value=80.0)
    fuel_code_repo.get_energy_density = AsyncMock(
        return_value=EnergyDensity(
            energy_density_id=1, density=3.6, fuel_type_id=1, compliance_period_id=1
        )
    )
    fuel_code_repo.get_energy_effectiveness_ratio = AsyncMock(return_value=None)
    fuel_code_repo.get_target_carbon_intensity = AsyncMock(
        return_value=TargetCarbonIntensity(
            target_carbon_intensity_id=1, target_carbon_intensity=50.0
        )
    )
    fuel_code_repo.get_additional_carbon_intensity = AsyncMock(return_value=None)
    reference_rows = {
        FuelCategory: FuelCategory(fuel_category_id=1, category="Gasoline"),
        EndUseType: EndUseType(end_use_type_id=3, type="Light duty motor vehicles"),
    }
    mock_db.get.side_effect = lambda model, _id: reference_rows[model]


@pytest.mark.anyio
@pytest.mark.parametrize("compliance_period", ["2024", "2027", "2031"])
async def test_get_standardized_fuel_data_missing_eer_fails(
    fuel_code_repo, mock_db, compliance_period
):
    """From 2024 a missing EER is a gap in the reference data. It must fail
    rather than silently calculate at 1.0, which understated 2027-2030
    credits in #5113. The message names the combination so it is readable
    where it is shown to the user."""
    _mock_lookups_without_eer(fuel_code_repo, mock_db)

    with pytest.raises(ValueError) as exc_info:
        await fuel_code_repo.get_standardized_fuel_data(
            fuel_type_id=1,
            fuel_category_id=1,
            end_use_id=3,
            compliance_period=compliance_period,
        )

    assert str(exc_info.value) == (
        "No energy effectiveness ratio is configured for fuel type Electricity, "
        "fuel category Gasoline, end use Light duty motor vehicles "
        f"in {compliance_period}"
    )


@pytest.mark.anyio
async def test_get_standardized_fuel_data_missing_eer_without_end_use(
    fuel_code_repo, mock_db
):
    """With no end use selected, the message leaves the end use out."""
    _mock_lookups_without_eer(fuel_code_repo, mock_db)

    with pytest.raises(ValueError) as exc_info:
        await fuel_code_repo.get_standardized_fuel_data(
            fuel_type_id=1,
            fuel_category_id=1,
            end_use_id=None,
            compliance_period="2031",
        )

    assert str(exc_info.value) == (
        "No energy effectiveness ratio is configured for fuel type Electricity, "
        "fuel category Gasoline in 2031"
    )


@pytest.mark.anyio
async def test_get_standardized_fuel_data_missing_eer_legacy_defaults_to_1(
    fuel_code_repo, mock_db
):
    """Pre-2024 EER data only lists some fuels; anything not listed is 1.0."""
    _mock_lookups_without_eer(fuel_code_repo, mock_db)

    result = await fuel_code_repo.get_standardized_fuel_data(
        fuel_type_id=1, fuel_category_id=1, end_use_id=3, compliance_period="2023"
    )

    assert result.eer == 1.0


@pytest.mark.anyio
async def test_get_additional_carbon_intensity(fuel_code_repo, mock_db):
    aci = AdditionalCarbonIntensity(additional_uci_id=1, intensity=10.0)
    mock_result = MagicMock()
    mock_result.scalars.return_value.one_or_none.return_value = aci
    mock_db.execute.return_value = mock_result

    # Added the compliance_period as required
    result = await fuel_code_repo.get_additional_carbon_intensity(1, 2, "2025")
    assert result == aci


@pytest.mark.anyio
async def test_get_standardized_fuel_data_unknown_no_codes_found_falls_back_to_default(
    fuel_code_repo, mock_db
):
    """
    If provision_of_the_act='unknown', but there are NO active fuel codes
    in the last 12 months, we should revert to the default CI.
    """
    fuel_code_repo.get_compliance_period_id = AsyncMock(return_value=1)
    mock_fuel_type = FuelType(
        fuel_type_id=1,
        fuel_type="Diesel",
        unrecognized=False,
        default_carbon_intensity=90.0,
    )
    mock_db.get_one.return_value = mock_fuel_type

    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one_or_none.return_value = None
    mock_db.execute.return_value = mock_execute_result

    fuel_code_repo.get_default_carbon_intensity = AsyncMock(return_value=123.45)

    result = await fuel_code_repo.get_standardized_fuel_data(
        fuel_type_id=1,
        fuel_category_id=2,
        end_use_id=3,
        compliance_period="2024",
        provision_of_the_act="unknown",
        export_date=date.today(),
    )

    assert result.effective_carbon_intensity == 123.45

    fuel_code_repo.get_default_carbon_intensity.assert_awaited_once_with(1, "2024")


@pytest.mark.anyio
async def test_get_fp_facility_location_by_name_city(fuel_code_repo, mock_db):
    mock_result = MagicMock()
    mock_result.unique.return_value.all.return_value = [("CityA, ProvinceA, CountryA",)]
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_fp_facility_location_by_name(city="CityA")
    assert result == ["CityA, ProvinceA, CountryA"]
    mock_db.execute.assert_awaited_once()


@pytest.mark.anyio
async def test_get_category_carbon_intensity(fuel_code_repo, mock_db):
    mock_record = MagicMock()
    mock_record.category_carbon_intensity = 55.5
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_record
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_category_carbon_intensity(2, "2024")
    assert result == 55.5


@pytest.mark.anyio
async def test_get_fuel_code_history(fuel_code_repo, mock_db):
    history = FuelCode(
        fuel_code_id=1, fuel_suffix="101.0"
    )  # or a proper FuelCodeHistory mock
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = history
    mock_db.execute.return_value = mock_result

    result = await fuel_code_repo.get_fuel_code_history(1, version=0)
    assert result == history


@pytest.mark.anyio
async def test_mark_fuel_codes_notified(fuel_code_repo, mock_db):
    """Test marking fuel codes as notified"""
    fuel_code_ids = [1, 2, 3]

    await fuel_code_repo.mark_fuel_codes_notified(fuel_code_ids)

    mock_db.execute.assert_called_once()


@pytest.mark.anyio
async def test_mark_fuel_codes_notified_empty_list(fuel_code_repo, mock_db):
    """Test marking fuel codes as notified with empty list does nothing"""
    await fuel_code_repo.mark_fuel_codes_notified([])

    mock_db.execute.assert_not_called()


@pytest.mark.anyio
@pytest.mark.parametrize("bulletin_type", ["current", "archived"])
async def test_public_bulletin_query_selects_only_public_projection(
    fuel_code_repo, mock_db, bulletin_type
):
    result = MagicMock()
    result.all.return_value = []
    mock_db.execute.return_value = result
    mock_db.scalar.return_value = 0
    await fuel_code_repo.get_fuel_code_bulletin_rows(date(2025, 3, 31), bulletin_type)
    statement = mock_db.execute.await_args.args[0]
    assert set(statement.selected_columns.keys()) == {
        "fuel_code",
        "fuel",
        "company",
        "carbon_intensity",
        "effective_date",
        "expiry_date",
    }


@pytest.mark.parametrize(
    "field", ["edrms", "contactEmail", "notes", "feedstock", "fuelCodeId"]
)
def test_public_bulletin_cannot_filter_on_internal_fields(fuel_code_repo, field):
    from fastapi import HTTPException

    pagination = PaginationRequestSchema(
        filters=[{"field": field, "filter": "private"}]
    )
    with pytest.raises(HTTPException) as exc:
        fuel_code_repo.get_fuel_code_bulletin_pagination_params(pagination)
    assert exc.value.status_code == 400
