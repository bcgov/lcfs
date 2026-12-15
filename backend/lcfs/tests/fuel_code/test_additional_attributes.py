from datetime import date
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from lcfs.db.models.ci_application.PathwayAdditionalAttribute import (
    PathwayAdditionalAttribute,
)
from lcfs.db.models.fuel.AdditionalAttribute import AdditionalAttribute
from lcfs.db.models.fuel.FuelCodeAdditionalAttribute import FuelCodeAdditionalAttribute
from lcfs.db.models.fuel.FuelCodePrefix import FuelCodePrefix
from lcfs.db.models.fuel.FuelType import FuelType
from lcfs.web.api.ci_application.schema import PathwayInputSchema
from lcfs.web.api.fuel_code.repo import FuelCodeRepository
from lcfs.web.api.fuel_code.schema import (
    AdditionalAttributeSchema,
    FuelCodeCreateUpdateSchema,
    FuelCodeSchema,
)
from lcfs.web.api.fuel_code.services import FuelCodeServices


def test_additional_attribute_schema_serializes_lookup_values():
    attribute = AdditionalAttributeSchema(
        additional_attribute_id=1,
        key="carbon_capture_and_storage",
        name="Carbon Capture and Storage (CCS)",
        active=True,
        display_order=1,
    )

    assert attribute.name == "Carbon Capture and Storage (CCS)"
    assert attribute.key == "carbon_capture_and_storage"


def test_fuel_code_schema_normalizes_association_links():
    class Attribute:
        additional_attribute_id = 1
        key = "carbon_capture_and_storage"
        name = "Carbon Capture and Storage (CCS)"
        active = True
        display_order = 1

    class Link:
        additional_attribute = Attribute()

    normalized = FuelCodeSchema.normalize_additional_attributes([Link()])

    assert normalized[0].additional_attribute_id == 1


def test_pathway_co_processed_defaults_to_no():
    assert PathwayInputSchema.model_fields["co_processed"].default.value == "No"


@pytest.mark.parametrize(
    "link_model", [FuelCodeAdditionalAttribute, PathwayAdditionalAttribute]
)
def test_association_loads_its_lookup_row_eagerly(link_model):
    # A lazy load of the lookup row fails in an async session (MissingGreenlet).
    assert link_model.additional_attribute.property.lazy in {"joined", "selectin"}


async def _active_attributes(dbsession):
    """(id, name) pairs. Plain values, so the test holds no lookup rows in
    the session that could hide a lazy load."""
    rows = await dbsession.execute(
        select(AdditionalAttribute.additional_attribute_id, AdditionalAttribute.name)
        .where(AdditionalAttribute.active.is_(True))
        .order_by(AdditionalAttribute.display_order)
    )
    return [tuple(row) for row in rows]


async def _fuel_code_payload(dbsession, **overrides):
    prefix = (
        await dbsession.execute(
            select(FuelCodePrefix).where(FuelCodePrefix.prefix == "BCLCF")
        )
    ).scalar_one()
    fuel_type = (
        (await dbsession.execute(select(FuelType).order_by(FuelType.fuel_type_id)))
        .scalars()
        .first()
    )
    values = dict(
        prefix_id=prefix.fuel_code_prefix_id,
        fuel_suffix="987.0",
        carbon_intensity=12.5,
        edrms="EDRMS-TEST",
        company="Example Org",
        application_date=date(2026, 1, 1),
        approval_date=date(2026, 1, 2),
        effective_date=date(2026, 1, 3),
        expiration_date=date(2027, 1, 2),
        fuel_type_id=fuel_type.fuel_type_id,
        feedstock="Example feedstock",
        feedstock_location="BC",
        fuel_production_facility_city="Example City",
        fuel_production_facility_province_state="BC",
        fuel_production_facility_country="Canada",
    )
    values.update(overrides)
    return FuelCodeCreateUpdateSchema(**values)


@pytest.mark.anyio
async def test_fuel_code_attributes_are_saved_updated_and_reopened(dbsession):
    (first_id, first), (second_id, second), (third_id, third) = (
        await _active_attributes(dbsession)
    )[:3]
    repo = FuelCodeRepository(db=dbsession)
    service = FuelCodeServices(repo=repo, notification_service=MagicMock())
    payload = await _fuel_code_payload(dbsession)

    def names(schema):
        return {attribute.name for attribute in schema.additional_attributes}

    # Each call starts from an empty identity map, as a request would.
    dbsession.expunge_all()
    created = await service.create_fuel_code(
        payload.model_copy(update={"additional_attribute_ids": [second_id, first_id]})
    )
    fuel_code_id = created.fuel_code_id
    assert names(created) == {first, second}

    async def reopen():
        dbsession.expunge_all()
        return names(
            FuelCodeSchema.model_validate(await repo.get_fuel_code(fuel_code_id))
        )

    async def update(**values):
        dbsession.expunge_all()
        return await service.update_fuel_code(
            payload.model_copy(
                update={
                    "fuel_code_id": fuel_code_id,
                    "fuel_suffix": created.fuel_suffix,
                    **values,
                }
            )
        )

    assert await reopen() == {first, second}

    # Drop one, keep one, add one.
    updated = await update(additional_attribute_ids=[second_id, third_id])
    assert names(updated) == {second, third}
    assert await reopen() == {second, third}

    # Saving without the ID list leaves the attributes alone.
    await service.update_fuel_code(
        await _fuel_code_payload(
            dbsession,
            fuel_code_id=fuel_code_id,
            fuel_suffix=created.fuel_suffix,
            notes="Example notes",
        )
    )
    assert await reopen() == {second, third}

    # An explicit empty list clears them.
    await update(additional_attribute_ids=[])
    assert await reopen() == set()


@pytest.mark.anyio
async def test_fuel_code_update_rejects_inactive_additional_attribute(dbsession):
    (first_id, _), (second_id, _) = (await _active_attributes(dbsession))[:2]
    repo = FuelCodeRepository(db=dbsession)
    service = FuelCodeServices(repo=repo, notification_service=MagicMock())
    created = await service.create_fuel_code(
        await _fuel_code_payload(dbsession, additional_attribute_ids=[first_id])
    )
    second = await dbsession.get(AdditionalAttribute, second_id)
    second.active = False
    await dbsession.flush()

    with pytest.raises(HTTPException) as exc:
        await service.update_fuel_code(
            await _fuel_code_payload(
                dbsession,
                fuel_code_id=created.fuel_code_id,
                fuel_suffix=created.fuel_suffix,
                additional_attribute_ids=[second_id],
            )
        )

    assert exc.value.status_code == 400


@pytest.mark.anyio
async def test_fuel_code_update_keeps_a_saved_attribute_after_it_is_retired(dbsession):
    (first_id, first), (second_id, second) = (await _active_attributes(dbsession))[:2]
    repo = FuelCodeRepository(db=dbsession)
    service = FuelCodeServices(repo=repo, notification_service=MagicMock())
    created = await service.create_fuel_code(
        await _fuel_code_payload(dbsession, additional_attribute_ids=[first_id])
    )
    retired = await dbsession.get(AdditionalAttribute, first_id)
    retired.active = False
    await dbsession.flush()

    dbsession.expunge_all()
    updated = await service.update_fuel_code(
        await _fuel_code_payload(
            dbsession,
            fuel_code_id=created.fuel_code_id,
            fuel_suffix=created.fuel_suffix,
            additional_attribute_ids=[first_id, second_id],
        )
    )

    assert {attribute.name for attribute in updated.additional_attributes} == {
        first,
        second,
    }
