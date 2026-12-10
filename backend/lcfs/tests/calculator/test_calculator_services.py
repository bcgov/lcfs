import pytest
from types import SimpleNamespace
from unittest.mock import MagicMock, AsyncMock, patch

from lcfs.utils.constants import LCFS_Constants
from lcfs.web.api.common.schema import CompliancePeriodBaseSchema
from lcfs.web.api.fuel_supply.schema import FuelTypeOptionsSchema
from lcfs.web.api.calculator.schema import CreditsResultSchema
from lcfs.web.api.calculator.services import CalculatorService
from lcfs.web.exception.exceptions import ServiceException


@pytest.fixture
def mock_repo():
    mock = MagicMock()
    mock.get_compliance_periods = AsyncMock()
    mock.get_fuel_types = AsyncMock()
    mock.get_fuel_type_options = AsyncMock()
    mock.get_lookup_table_data = AsyncMock()
    return mock


@pytest.fixture
def mock_fs_service():
    mock = MagicMock()
    mock.fuel_type_row_mapper = MagicMock()
    return mock


@pytest.fixture
def mock_fuel_repo():
    mock = MagicMock()
    mock.get_standardized_fuel_data = AsyncMock()
    mock.is_fuel_code_public_for_year = AsyncMock(return_value=True)
    return mock


@pytest.fixture
def calculator_service(mock_repo, mock_fs_service, mock_fuel_repo):
    return CalculatorService(
        repo=mock_repo, fs_service=mock_fs_service, fuel_repo=mock_fuel_repo
    )


# Tests for get_compliance_periods
@pytest.mark.anyio
async def test_get_compliance_periods_success(calculator_service, mock_repo):
    # Mock data
    mock_periods = [
        {"compliance_period_id": 1, "description": "2024 Compliance Period"},
        {"compliance_period_id": 2, "description": "2025 Compliance Period"},
    ]
    mock_repo.get_compliance_periods.return_value = mock_periods

    # Call the service
    result = await calculator_service.get_compliance_periods()

    # Assertions
    assert len(result) == 2
    assert isinstance(result[0], CompliancePeriodBaseSchema)
    assert result[0].compliance_period_id == 1
    assert result[0].description == "2024 Compliance Period"
    assert result[1].compliance_period_id == 2
    assert result[1].description == "2025 Compliance Period"
    mock_repo.get_compliance_periods.assert_called_once()


@pytest.mark.anyio
async def test_get_compliance_periods_unexpected_error(calculator_service, mock_repo):
    # Mock an unexpected error
    mock_repo.get_compliance_periods.side_effect = Exception("Unexpected error")

    # Call the service and expect a ServiceException
    with pytest.raises(ServiceException):
        await calculator_service.get_compliance_periods()

    mock_repo.get_compliance_periods.assert_called_once()


# Tests for get_fuel_types
@pytest.mark.anyio
async def test_get_fuel_types_success(calculator_service, mock_repo):
    # Mock data for a modern compliance period
    mock_fuel_types = [
        {
            "fuelType": "Gasoline",
            "fuelTypeId": 1,
            "fuelCategory": "Gasoline",
            "fuelCategoryId": 1,
        },
        {
            "fuelType": "Diesel",
            "fuelTypeId": 2,
            "fuelCategory": "Diesel",
            "fuelCategoryId": 2,
        },
    ]
    mock_repo.get_fuel_types.return_value = mock_fuel_types

    # Call the service
    result = await calculator_service.get_fuel_types("2024", False, "Gasoline")

    # Assertions
    assert result == mock_fuel_types
    mock_repo.get_fuel_types.assert_called_once_with(False, "Gasoline", is_legacy=False)


@pytest.mark.anyio
async def test_get_fuel_types_legacy_period(calculator_service, mock_repo):
    # Mock data for a legacy compliance period
    mock_fuel_types = [
        {
            "fuelType": "Gasoline",
            "fuelTypeId": 1,
            "fuelCategory": "Gasoline",
            "fuelCategoryId": 1,
        }
    ]
    mock_repo.get_fuel_types.return_value = mock_fuel_types

    # Call the service with a legacy period
    result = await calculator_service.get_fuel_types("2023", False, "Gasoline")

    # Assertions
    assert result == mock_fuel_types
    mock_repo.get_fuel_types.assert_called_once_with(False, "Gasoline", is_legacy=True)


@pytest.mark.anyio
async def test_get_fuel_types_invalid_compliance_period(calculator_service):
    # Call the service with an invalid compliance period
    with pytest.raises(
        ValueError, match="Invalid compliance_period: 'invalid' must be an integer"
    ):
        await calculator_service.get_fuel_types("invalid", False, "Gasoline")


@pytest.mark.anyio
async def test_get_fuel_types_unexpected_error(calculator_service, mock_repo):
    # Mock an unexpected error
    mock_repo.get_fuel_types.side_effect = Exception("Unexpected error")

    # Call the service and expect a ServiceException
    with pytest.raises(ServiceException):
        await calculator_service.get_fuel_types("2024", False, "Gasoline")


# Tests for get_fuel_type_options
@pytest.mark.anyio
async def test_get_fuel_type_options_success(
    calculator_service, mock_repo, mock_fs_service
):
    # Mock fuel type options
    mock_options = {
        "fuel_types": [
            {
                "fuelType": "Gasoline",
                "provisions": [{"id": 1, "name": "Provision 1"}],
                "fuelCodes": [{"id": 1, "fuelCode": "FC001"}],
                "eerRatios": [{"endUseType": {"type": "Type1", "endUseTypeId": 1}}],
                "unit": "liters",
                "energyDensity": {"value": 36.4, "unit": {"name": "MJ/L"}},
            }
        ]
    }
    mock_repo.get_fuel_type_options.return_value = mock_options

    # Mock a transformed fuel types list
    transformed_fuel_type = {
        "fuelType": "Gasoline",
        "provisions": [{"id": 1, "name": "Provision 1"}],
        "fuelCodes": [{"id": 1, "fuelCode": "FC001"}],
        "eerRatios": [{"endUseType": {"type": "Type1", "endUseTypeId": 1}}],
        "unit": "liters",
        "energyDensity": {"value": 36.4, "unit": {"name": "MJ/L"}},
    }

    # Set up the fs_service.fuel_type_row_mapper to add to fuel_types
    def mock_mapper(compliance_period, fuel_types, row):
        fuel_types.append(transformed_fuel_type)

    mock_fs_service.fuel_type_row_mapper.side_effect = mock_mapper

    # Mock validation
    with patch.object(
        FuelTypeOptionsSchema, "model_validate", return_value=transformed_fuel_type
    ):
        # Call the service
        result = await calculator_service.get_fuel_type_options("2024", 1, 1, False)

        # Assertions
        assert result == transformed_fuel_type
        mock_repo.get_fuel_type_options.assert_called_once_with(
            "2024", 1, 1, lcfs_only=False, include_legacy=False
        )
        mock_fs_service.fuel_type_row_mapper.assert_called_once()


@pytest.mark.anyio
async def test_get_fuel_type_options_legacy_period(
    calculator_service, mock_repo, mock_fs_service
):
    # Mock fuel type options
    mock_options = {
        "fuel_types": [
            {
                "fuelType": "Gasoline",
                "provisions": [{"id": 1, "name": "Provision 1"}],
                "fuelCodes": [{"id": 1, "fuelCode": "FC001"}],
                "unit": "liters",
                "energyDensity": {"value": 36.4, "unit": {"name": "MJ/L"}},
            }
        ]
    }
    mock_repo.get_fuel_type_options.return_value = mock_options

    # Mock a transformed fuel types list
    transformed_fuel_type = {
        "fuelType": "Gasoline",
        "provisions": [{"id": 1, "name": "Provision 1"}],
        "fuelCodes": [{"id": 1, "fuelCode": "FC001"}],
        "unit": "liters",
        "energyDensity": {"value": 36.4, "unit": {"name": "MJ/L"}},
    }

    # Set up the fs_service.fuel_type_row_mapper to add to fuel_types
    def mock_mapper(compliance_period, fuel_types, row):
        fuel_types.append(transformed_fuel_type)

    mock_fs_service.fuel_type_row_mapper.side_effect = mock_mapper

    # Mock validation
    with patch.object(
        FuelTypeOptionsSchema, "model_validate", return_value=transformed_fuel_type
    ):
        # Call the service with a legacy period
        result = await calculator_service.get_fuel_type_options("2023", 1, 1, False)

        # Assertions
        assert result == transformed_fuel_type
        mock_repo.get_fuel_type_options.assert_called_once_with(
            "2023", 1, 1, lcfs_only=False, include_legacy=True
        )
        mock_fs_service.fuel_type_row_mapper.assert_called_once()


@pytest.mark.anyio
async def test_get_fuel_type_options_no_fuel_types(
    calculator_service, mock_repo, mock_fs_service
):
    # Mock fuel type options with no fuel types
    mock_options = {"fuel_types": []}
    mock_repo.get_fuel_type_options.return_value = mock_options

    # Call the service
    result = await calculator_service.get_fuel_type_options("2024", 1, 1, False)

    # Assertions
    assert result == {}
    mock_repo.get_fuel_type_options.assert_called_once()
    # fs_service.fuel_type_row_mapper should not be called as there are no fuel types
    mock_fs_service.fuel_type_row_mapper.assert_not_called()


@pytest.mark.anyio
async def test_get_fuel_type_options_invalid_compliance_period(calculator_service):
    # Call the service with an invalid compliance period
    with pytest.raises(
        ValueError, match="Invalid compliance_period: 'invalid' must be an integer"
    ):
        await calculator_service.get_fuel_type_options("invalid", 1, 1)


@pytest.mark.anyio
async def test_get_fuel_type_options_unexpected_error(calculator_service, mock_repo):
    # Mock an unexpected error
    mock_repo.get_fuel_type_options.side_effect = Exception("Unexpected error")

    # Call the service and expect a ServiceException
    with pytest.raises(ServiceException):
        await calculator_service.get_fuel_type_options("2024", 1, 1)


# Tests for get_calculated_data
@pytest.mark.anyio
async def test_get_calculated_data_modern_period(calculator_service, mock_fuel_repo):
    # Set up LEGISLATION_TRANSITION_YEAR
    with patch.object(LCFS_Constants, "LEGISLATION_TRANSITION_YEAR", "2024"):
        # Mock standardized fuel data
        mock_fuel_data = MagicMock()
        mock_fuel_data.target_ci = 90.0
        mock_fuel_data.eer = 1.0
        mock_fuel_data.effective_carbon_intensity = 75.0
        mock_fuel_data.uci = 5.0
        mock_fuel_data.energy_density = 38.5
        mock_fuel_repo.get_standardized_fuel_data.return_value = mock_fuel_data

        # Mock calculate_compliance_units function
        with patch(
            "lcfs.web.api.calculator.services.calculate_compliance_units",
            return_value=100,
        ):
            # Call the service
            result = await calculator_service.get_calculated_data(
                "2024", 1, 1, 1, 1, 1000
            )

            # Assertions
            assert isinstance(result, CreditsResultSchema)
            assert result.rci == 75.0
            assert result.tci == 90.0
            assert result.eer == 1.0
            assert result.energy_density == 38.5
            assert result.uci == 5.0
            assert result.quantity == 1000
            assert result.energy_content == 1000 * 38.5
            assert result.compliance_units == 100

            # Verify the correct calculation function was called
            from lcfs.web.api.calculator.services import calculate_compliance_units

            calculate_compliance_units.assert_called_once_with(
                TCI=90.0, EER=1.0, RCI=75.0, UCI=5.0, Q=1000, ED=38.5
            )


@pytest.mark.anyio
async def test_get_calculated_data_legacy_period(calculator_service, mock_fuel_repo):
    # Set up LEGISLATION_TRANSITION_YEAR
    with patch.object(LCFS_Constants, "LEGISLATION_TRANSITION_YEAR", "2024"):
        # Mock standardized fuel data
        mock_fuel_data = MagicMock()
        mock_fuel_data.target_ci = 90.0
        mock_fuel_data.eer = 1.0
        mock_fuel_data.effective_carbon_intensity = 75.0
        mock_fuel_data.uci = None
        mock_fuel_data.energy_density = 38.5
        mock_fuel_repo.get_standardized_fuel_data.return_value = mock_fuel_data

        # Mock calculate_legacy_compliance_units function
        with patch(
            "lcfs.web.api.calculator.services.calculate_legacy_compliance_units",
            return_value=100,
        ):
            # Call the service with a legacy period
            result = await calculator_service.get_calculated_data(
                "2023", 1, 1, 1, 1, 1000
            )

            # Assertions
            assert isinstance(result, CreditsResultSchema)
            assert result.rci == 75.0
            assert result.tci == 90.0
            assert result.eer == 1.0
            assert result.energy_density == 38.5
            assert result.uci is None
            assert result.quantity == 1000
            assert result.energy_content == 1000 * 38.5
            assert result.compliance_units == 100

            # Verify the correct calculation function was called
            from lcfs.web.api.calculator.services import (
                calculate_legacy_compliance_units,
            )

            calculate_legacy_compliance_units.assert_called_once_with(
                TCI=90.0, EER=1.0, RCI=75.0, Q=1000, ED=38.5
            )


@pytest.mark.anyio
async def test_get_calculated_data_with_custom_ci(calculator_service, mock_fuel_repo):
    with patch.object(LCFS_Constants, "LEGISLATION_TRANSITION_YEAR", "2024"):
        mock_fuel_data = MagicMock()
        mock_fuel_data.target_ci = 90.0
        mock_fuel_data.eer = 1.0
        mock_fuel_data.effective_carbon_intensity = 45.0
        mock_fuel_data.uci = 5.0
        mock_fuel_data.energy_density = 38.5
        mock_fuel_repo.get_standardized_fuel_data.return_value = mock_fuel_data

        with patch(
            "lcfs.web.api.calculator.services.calculate_compliance_units",
            return_value=120,
        ):
            result = await calculator_service.get_calculated_data(
                "2024", 1, 1, 1, 1, 1000, True, 60.5
            )

            assert result.rci == 60.5

            from lcfs.web.api.calculator.services import calculate_compliance_units

            calculate_compliance_units.assert_called_once_with(
                TCI=90.0, EER=1.0, RCI=60.5, UCI=5.0, Q=1000, ED=38.5
            )


@pytest.mark.anyio
async def test_get_calculated_data_rounds_values_correctly(
    calculator_service, mock_fuel_repo
):
    # Mock standardized fuel data with values that need rounding
    mock_fuel_data = MagicMock()
    mock_fuel_data.target_ci = 90.12345
    mock_fuel_data.eer = 1.12345
    mock_fuel_data.effective_carbon_intensity = 75.12345
    mock_fuel_data.uci = 5.12345
    mock_fuel_data.energy_density = 38.12345
    mock_fuel_repo.get_standardized_fuel_data.return_value = mock_fuel_data

    # Mock calculate_compliance_units function
    with patch(
        "lcfs.web.api.calculator.services.calculate_compliance_units",
        return_value=100.6,
    ):
        # Call the service
        result = await calculator_service.get_calculated_data("2024", 1, 1, 1, 1, 1000)

        # Assertions for rounded values
        assert result.rci == 75.12  # rounded to 2 decimal places
        assert result.tci == 90.12345  # rounded to 2 decimal places
        assert result.eer == 1.12  # rounded to 2 decimal places
        assert result.energy_density == 38.12  # rounded to 2 decimal places
        assert result.energy_content == 1000 * 38.12345  # not rounded in calculation
        assert result.compliance_units == 101  # rounded to integer


@pytest.mark.anyio
async def test_get_calculated_data_unexpected_error(calculator_service, mock_fuel_repo):
    # Mock an unexpected error in get_standardized_fuel_data
    mock_fuel_repo.get_standardized_fuel_data.side_effect = Exception(
        "Unexpected error"
    )

    # Call the service and expect a ServiceException
    with pytest.raises(ServiceException):
        await calculator_service.get_calculated_data("2024", 1, 1, 1, 1, 1000)


@pytest.mark.anyio
async def test_get_quantity_from_compliance_units_modern(
    calculator_service, mock_fuel_repo
):
    with patch.object(LCFS_Constants, "LEGISLATION_TRANSITION_YEAR", "2024"):
        mock_fuel_data = MagicMock()
        mock_fuel_data.target_ci = 90.0
        mock_fuel_data.eer = 1.0
        mock_fuel_data.effective_carbon_intensity = 75.0
        mock_fuel_data.uci = 5.0
        mock_fuel_data.energy_density = 38.5
        mock_fuel_repo.get_standardized_fuel_data.return_value = mock_fuel_data

        with patch(
            "lcfs.web.api.calculator.services.calculate_quantity_from_compliance_units",
            return_value=550.5,
        ) as mock_calc:
            result = await calculator_service.get_quantity_from_compliance_units(
                "2024", 1, 1, 1, 1, 100
            )

            assert isinstance(result, CreditsResultSchema)
            assert result.quantity == 550.5
            assert result.compliance_units == 100
            assert result.energy_content == 550.5 * 38.5

            mock_calc.assert_called_once_with(
                TCI=90.0,
                EER=1.0,
                RCI=75.0,
                UCI=5.0,
                compliance_units=100,
                ED=38.5,
            )


@pytest.mark.anyio
async def test_get_quantity_from_compliance_units_legacy(
    calculator_service, mock_fuel_repo
):
    with patch.object(LCFS_Constants, "LEGISLATION_TRANSITION_YEAR", "2024"):
        mock_fuel_data = MagicMock()
        mock_fuel_data.target_ci = 90.0
        mock_fuel_data.eer = 1.0
        mock_fuel_data.effective_carbon_intensity = 75.0
        mock_fuel_data.uci = None
        mock_fuel_data.energy_density = 38.5
        mock_fuel_repo.get_standardized_fuel_data.return_value = mock_fuel_data

        with patch(
            "lcfs.web.api.calculator.services.calculate_legacy_quantity_from_compliance_units",
            return_value=275.25,
        ) as mock_calc:
            result = await calculator_service.get_quantity_from_compliance_units(
                "2023", 1, 1, 1, 1, 250
            )

            assert isinstance(result, CreditsResultSchema)
            assert result.quantity == 275.25
            assert result.compliance_units == 250
            assert result.energy_content == 275.25 * 38.5

            mock_calc.assert_called_once_with(
                TCI=90.0,
                EER=1.0,
                RCI=75.0,
                compliance_units=250,
                ED=38.5,
            )


@pytest.mark.anyio
async def test_get_quantity_from_compliance_units_with_custom_ci(
    calculator_service, mock_fuel_repo
):
    with patch.object(LCFS_Constants, "LEGISLATION_TRANSITION_YEAR", "2024"):
        mock_fuel_data = MagicMock()
        mock_fuel_data.target_ci = 90.0
        mock_fuel_data.eer = 1.0
        mock_fuel_data.effective_carbon_intensity = 65.0
        mock_fuel_data.uci = 5.0
        mock_fuel_data.energy_density = 38.5
        mock_fuel_repo.get_standardized_fuel_data.return_value = mock_fuel_data

        with patch(
            "lcfs.web.api.calculator.services.calculate_quantity_from_compliance_units",
            return_value=600,
        ) as mock_calc:
            result = await calculator_service.get_quantity_from_compliance_units(
                "2024", 1, 1, 1, 1, 200, True, 55.5
            )

            assert result.rci == 55.5

            mock_calc.assert_called_once_with(
                TCI=90.0,
                EER=1.0,
                RCI=55.5,
                UCI=5.0,
                compliance_units=200,
                ED=38.5,
            )


@pytest.mark.anyio
async def test_get_lookup_table_data_builds_rows(calculator_service, mock_repo):
    row_1 = SimpleNamespace(
        fuel_category="Diesel",
        fuel_type="Fossil-derived diesel",
        end_use_type="Any",
        provision_of_the_act="Default carbon intensity",
        target_carbon_intensity=79.281,
        default_carbon_intensity=94.389,
        category_carbon_intensity=88.8,
        energy_density=38.654,
        energy_density_unit="MJ/L",
        eer=1.234,
        fuel_type_id=1,
        end_use_type_id=2,
    )
    row_1_duplicate = SimpleNamespace(**row_1.__dict__)
    row_2 = SimpleNamespace(
        fuel_category="Gasoline",
        fuel_type="Renewable gasoline",
        end_use_type=None,
        provision_of_the_act=None,
        target_carbon_intensity=78.681,
        default_carbon_intensity=None,
        category_carbon_intensity=93.671,
        energy_density=34.691,
        energy_density_unit="MJ/L",
        eer=1.0,
        fuel_type_id=3,
        end_use_type_id=None,
    )

    mock_repo.get_lookup_table_data.return_value = {
        "data": [row_1, row_1_duplicate, row_2],
        "uci_map": {(1, 2): 10.555},
    }

    result = await calculator_service.get_lookup_table_data(2025)

    assert result.compliance_year == 2025
    assert len(result.data) == 2

    first = result.data[0]
    assert first.fuel_category == "Diesel"
    assert first.fuel_type == "Fossil-derived diesel"
    assert first.end_use == "Any"
    assert first.determining_carbon_intensity == "Default carbon intensity"
    assert first.target_ci == 79.28
    assert first.ci_of_fuel == 94.39
    assert first.uci == 10.55
    assert first.energy_density == 38.65
    assert first.energy_density_unit == "MJ/L"
    assert first.eer == 1.23

    second = result.data[1]
    assert second.fuel_category == "Gasoline"
    assert second.determining_carbon_intensity == "N/A"
    assert second.ci_of_fuel == 93.67
    assert second.uci is None


@pytest.mark.anyio
async def test_get_lookup_table_data_preserves_hydrogen_mass_unit(
    calculator_service, mock_repo
):
    hydrogen_row = SimpleNamespace(
        fuel_category="Diesel",
        fuel_type="Hydrogen",
        end_use_type="Fuel cell vehicle",
        provision_of_the_act="Default carbon intensity",
        target_carbon_intensity=79.28,
        default_carbon_intensity=94.38,
        category_carbon_intensity=None,
        energy_density=141.76,
        energy_density_unit="MJ/kg",
        eer=1.9,
        fuel_type_id=6,
        end_use_type_id=None,
    )
    mock_repo.get_lookup_table_data.return_value = {
        "data": [hydrogen_row],
        "uci_map": {},
    }

    result = await calculator_service.get_lookup_table_data(2025)

    assert result.data[0].fuel_type == "Hydrogen"
    assert result.data[0].energy_density == 141.76
    assert result.data[0].energy_density_unit == "MJ/kg"


@pytest.mark.anyio
async def test_get_lookup_table_data_filters_fuel_code_rows(calculator_service, mock_repo):
    """Test that rows with 'Fuel code' determining CI are filtered out (Issue #3841)"""
    row_default_ci = SimpleNamespace(
        fuel_category="Diesel",
        fuel_type="Renewable diesel",
        end_use_type="Any",
        provision_of_the_act="Default carbon intensity",
        target_carbon_intensity=79.281,
        default_carbon_intensity=10.5,
        category_carbon_intensity=None,
        energy_density=38.654,
        energy_density_unit="MJ/L",
        eer=1.234,
        fuel_type_id=1,
        end_use_type_id=2,
    )
    row_fuel_code = SimpleNamespace(
        fuel_category="Diesel",
        fuel_type="Biodiesel",
        end_use_type="Any",
        provision_of_the_act="Fuel code",  # Should be filtered out
        target_carbon_intensity=79.281,
        default_carbon_intensity=None,
        category_carbon_intensity=50.0,
        energy_density=38.654,
        energy_density_unit="MJ/L",
        eer=1.234,
        fuel_type_id=2,
        end_use_type_id=2,
    )
    row_prescribed_ci = SimpleNamespace(
        fuel_category="Gasoline",
        fuel_type="Renewable gasoline",
        end_use_type=None,
        provision_of_the_act="Prescribed carbon intensity",
        target_carbon_intensity=78.681,
        default_carbon_intensity=None,
        category_carbon_intensity=20.0,
        energy_density=34.691,
        energy_density_unit="MJ/L",
        eer=1.0,
        fuel_type_id=3,
        end_use_type_id=None,
    )

    mock_repo.get_lookup_table_data.return_value = {
        "data": [row_default_ci, row_fuel_code, row_prescribed_ci],
        "uci_map": {(1, 2): 10.555},
    }

    result = await calculator_service.get_lookup_table_data(2025)

    # Should only have 2 rows (Fuel code row filtered out)
    assert result.compliance_year == 2025
    assert len(result.data) == 2

    # Verify the remaining rows are Default CI and Prescribed CI
    determining_cis = {row.determining_carbon_intensity for row in result.data}
    assert "Default carbon intensity" in determining_cis
    assert "Prescribed carbon intensity" in determining_cis
    assert "Fuel code" not in determining_cis

    # Verify the Default CI row
    default_row = next(r for r in result.data if r.fuel_type == "Renewable diesel")
    assert default_row.determining_carbon_intensity == "Default carbon intensity"
    assert default_row.ci_of_fuel == 10.5

    # Verify the Prescribed CI row
    prescribed_row = next(r for r in result.data if r.fuel_type == "Renewable gasoline")
    assert prescribed_row.determining_carbon_intensity == "Prescribed carbon intensity"
    assert prescribed_row.ci_of_fuel == 20.0


@pytest.mark.anyio
async def test_get_lookup_table_data_filters_other_fuel_type_rows(
    calculator_service, mock_repo
):
    """Test that rows with fuel_type 'Other' are excluded from the Calculation Data page (Issue #4138)."""
    row_other_jet_fuel = SimpleNamespace(
        fuel_category="Jet fuel",
        fuel_type="Other",
        end_use_type=None,
        provision_of_the_act=None,
        target_carbon_intensity=88.0,
        default_carbon_intensity=None,
        category_carbon_intensity=None,
        energy_density=100000.0,
        energy_density_unit="MJ/L",
        eer=1.0,
        fuel_type_id=19,
        end_use_type_id=None,
    )
    row_other_diesel = SimpleNamespace(
        fuel_category="Diesel",
        fuel_type="Other",
        end_use_type=None,
        provision_of_the_act=None,
        target_carbon_intensity=79.28,
        default_carbon_intensity=None,
        category_carbon_intensity=None,
        energy_density=100000.0,
        energy_density_unit="MJ/L",
        eer=1.0,
        fuel_type_id=19,
        end_use_type_id=None,
    )
    row_other_gasoline = SimpleNamespace(
        fuel_category="Gasoline",
        fuel_type="Other",
        end_use_type=None,
        provision_of_the_act=None,
        target_carbon_intensity=78.68,
        default_carbon_intensity=None,
        category_carbon_intensity=None,
        energy_density=100000.0,
        energy_density_unit="MJ/L",
        eer=1.0,
        fuel_type_id=19,
        end_use_type_id=None,
    )
    row_valid = SimpleNamespace(
        fuel_category="Diesel",
        fuel_type="Fossil-derived diesel",
        end_use_type="Any",
        provision_of_the_act="Default carbon intensity",
        target_carbon_intensity=79.281,
        default_carbon_intensity=94.389,
        category_carbon_intensity=None,
        energy_density=38.654,
        energy_density_unit="MJ/L",
        eer=1.0,
        fuel_type_id=1,
        end_use_type_id=2,
    )

    mock_repo.get_lookup_table_data.return_value = {
        "data": [row_other_jet_fuel, row_other_diesel, row_other_gasoline, row_valid],
        "uci_map": {},
    }

    result = await calculator_service.get_lookup_table_data(2025)

    # All three "Other" rows must be excluded; only the valid row remains
    assert len(result.data) == 1
    assert result.data[0].fuel_type == "Fossil-derived diesel"
    fuel_types_in_result = {row.fuel_type for row in result.data}
    assert "Other" not in fuel_types_in_result


@pytest.mark.anyio
async def test_get_lookup_table_data_excludes_other_but_keeps_other_diesel_fuel(
    calculator_service, mock_repo
):
    """'Other diesel fuel' is a distinct named fuel type and must NOT be filtered out."""
    row_other = SimpleNamespace(
        fuel_category="Diesel",
        fuel_type="Other",
        end_use_type=None,
        provision_of_the_act=None,
        target_carbon_intensity=79.28,
        default_carbon_intensity=None,
        category_carbon_intensity=None,
        energy_density=100000.0,
        energy_density_unit="MJ/L",
        eer=1.0,
        fuel_type_id=19,
        end_use_type_id=None,
    )
    row_other_diesel_fuel = SimpleNamespace(
        fuel_category="Diesel",
        fuel_type="Other diesel fuel",
        end_use_type=None,
        provision_of_the_act="Default carbon intensity",
        target_carbon_intensity=79.281,
        default_carbon_intensity=94.389,
        category_carbon_intensity=None,
        energy_density=38.654,
        energy_density_unit="MJ/L",
        eer=1.0,
        fuel_type_id=20,
        end_use_type_id=None,
    )

    mock_repo.get_lookup_table_data.return_value = {
        "data": [row_other, row_other_diesel_fuel],
        "uci_map": {},
    }

    result = await calculator_service.get_lookup_table_data(2025)

    assert len(result.data) == 1
    assert result.data[0].fuel_type == "Other diesel fuel"


# LCFS-SEC-043 regression: the public calculator must not resolve fuel codes
# that are unapproved or outside the compliance period.
@pytest.mark.anyio
@pytest.mark.parametrize(
    "method", ["get_calculated_data", "get_quantity_from_compliance_units"]
)
async def test_calculator_rejects_non_public_fuel_code(
    calculator_service, mock_fuel_repo, method
):
    from fastapi import HTTPException

    mock_fuel_repo.is_fuel_code_public_for_year.return_value = False

    with pytest.raises(HTTPException) as exc_info:
        await getattr(calculator_service, method)("2024", 1, 1, 1, 42, 1000)

    assert exc_info.value.status_code == 404
    mock_fuel_repo.is_fuel_code_public_for_year.assert_awaited_once_with(42, 2024)
    mock_fuel_repo.get_standardized_fuel_data.assert_not_called()


@pytest.mark.anyio
async def test_calculator_skips_fuel_code_check_without_fuel_code(
    calculator_service, mock_fuel_repo
):
    mock_fuel_data = MagicMock(
        target_ci=90.0, eer=1.0, effective_carbon_intensity=75.0, uci=5.0,
        energy_density=38.5,
    )
    mock_fuel_repo.get_standardized_fuel_data.return_value = mock_fuel_data

    await calculator_service.get_calculated_data("2024", 1, 1, 1, None, 1000)

    mock_fuel_repo.is_fuel_code_public_for_year.assert_not_called()
