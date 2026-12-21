"""LCFS-SEC-043 regression: the public calculator may only resolve fuel codes
that are Approved and in effect during the compliance period. Runs against the
database through the API."""

from datetime import date

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from lcfs.db.models.fuel.FuelCodeStatus import FuelCodeStatusEnum
from lcfs.tests.compliance_report.report_write_seed import (
    YEAR,
    fuel_reference,
    seed_fuel_code,
)
from lcfs.web.api.fuel_code.repo import FuelCodeRepository

SECRET_CI = 3.21


@pytest.fixture
async def ref(dbsession):
    return await fuel_reference(dbsession)


async def _calculate(client: AsyncClient, ref, fuel_code_id: int, path="calculate/"):
    params = {
        "fuelTypeId": ref.fuel_type.fuel_type_id,
        "fuelCategoryId": ref.fuel_category.fuel_category_id,
        "endUseId": ref.end_use.end_use_type_id,
        "fuelCodeId": fuel_code_id,
    }
    if path == "calculate/":
        params["quantity"] = 1000
    else:
        params["complianceUnits"] = 100
    return await client.get(f"/api/calculator/{YEAR}/{path}", params=params)


NOT_PUBLIC = [
    pytest.param({"status": FuelCodeStatusEnum.Draft}, id="draft"),
    pytest.param({"status": FuelCodeStatusEnum.Recommended}, id="recommended"),
    pytest.param(
        {
            "effective_date": date(YEAR - 3, 1, 1),
            "expiration_date": date(YEAR - 1, 12, 31),
        },
        id="expired-before-period",
    ),
    pytest.param(
        {
            "effective_date": date(YEAR + 1, 1, 1),
            "expiration_date": date(YEAR + 3, 12, 31),
        },
        id="effective-after-period",
    ),
]


@pytest.mark.anyio
@pytest.mark.parametrize("path", ["calculate/", "calculate/quantity/"])
@pytest.mark.parametrize("overrides", NOT_PUBLIC)
async def test_calculator_does_not_resolve_non_public_fuel_code(
    client: AsyncClient, fastapi_app: FastAPI, dbsession, add_models, ref, overrides, path
):
    fuel_code = await seed_fuel_code(
        dbsession,
        add_models,
        fuel_type_id=ref.fuel_type.fuel_type_id,
        carbon_intensity=SECRET_CI,
        **overrides,
    )

    response = await _calculate(client, ref, fuel_code.fuel_code_id, path)

    assert response.status_code == 404
    assert str(SECRET_CI) not in response.text


@pytest.mark.anyio
async def test_calculator_reports_unknown_fuel_code_like_a_hidden_one(
    client: AsyncClient, fastapi_app: FastAPI, dbsession, add_models, ref
):
    hidden = await seed_fuel_code(
        dbsession,
        add_models,
        fuel_type_id=ref.fuel_type.fuel_type_id,
        status=FuelCodeStatusEnum.Draft,
    )

    hidden_response = await _calculate(client, ref, hidden.fuel_code_id)
    missing_response = await _calculate(client, ref, 2_000_000_000)

    assert missing_response.status_code == hidden_response.status_code == 404
    assert missing_response.json() == hidden_response.json()


@pytest.mark.anyio
@pytest.mark.parametrize("path", ["calculate/", "calculate/quantity/"])
async def test_calculator_resolves_approved_in_date_fuel_code(
    client: AsyncClient, fastapi_app: FastAPI, dbsession, add_models, ref, path
):
    fuel_code = await seed_fuel_code(
        dbsession,
        add_models,
        fuel_type_id=ref.fuel_type.fuel_type_id,
        carbon_intensity=SECRET_CI,
    )

    response = await _calculate(client, ref, fuel_code.fuel_code_id, path)

    assert response.status_code == 200
    assert response.json()["rci"] == SECRET_CI


@pytest.mark.anyio
async def test_fuel_code_without_dates_is_treated_as_open_ended(
    dbsession, add_models, ref
):
    fuel_code = await seed_fuel_code(
        dbsession,
        add_models,
        fuel_type_id=ref.fuel_type.fuel_type_id,
        effective_date=None,
        expiration_date=None,
    )

    repo = FuelCodeRepository(db=dbsession)

    assert await repo.is_fuel_code_public_for_year(fuel_code.fuel_code_id, YEAR)
