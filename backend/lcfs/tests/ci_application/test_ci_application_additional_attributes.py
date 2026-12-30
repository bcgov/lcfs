"""
Additional attributes and co-processing on CI application pathways and the
fuel codes generated from them, run against the database. Each read starts
from an empty identity map, as the next request would: the lookup rows must
load with their associations, since a lazy load fails in an async session.
"""

import uuid
from datetime import date, datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy import select

from lcfs.db.models import Organization
from lcfs.db.models.ci_application import CIApplication, CIApplicationStatus
from lcfs.db.models.fuel.AdditionalAttribute import AdditionalAttribute
from lcfs.db.models.fuel.FuelType import QuantityUnitsEnum
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.ci_application.repo import CIApplicationRepository
from lcfs.web.api.ci_application.schema import (
    CIApplicationStep2Schema,
    CIGeneratedFuelCodeUpdateSchema,
    PathwayInputSchema,
)
from lcfs.web.api.ci_application.services import CIApplicationServices
from lcfs.web.api.fuel_code.repo import FuelCodeRepository
from lcfs.web.api.fuel_code.schema import FuelCodeSchema


async def _scalar(dbsession, stmt):
    return (await dbsession.execute(stmt)).scalar_one()


@pytest.fixture
def repo(dbsession):
    return CIApplicationRepository(db=dbsession)


@pytest.fixture
def fuel_repo(dbsession):
    return FuelCodeRepository(db=dbsession)


@pytest.fixture
def service(repo, fuel_repo):
    return CIApplicationServices(
        repo=repo,
        user_repo=AsyncMock(get_full_name=AsyncMock(return_value=None)),
        fuel_repo=fuel_repo,
        geocoder=AsyncMock(),
        notification_service=AsyncMock(),
    )


@pytest.fixture
def analyst():
    user = MagicMock()
    user.keycloak_username = "test_user"
    user.user_profile_id = 1
    user.role_names = {RoleEnum.ANALYST}
    return user


async def _seed_draft_application(dbsession, add_models):
    organization_id = await _scalar(
        dbsession,
        select(Organization.organization_id)
        .order_by(Organization.organization_id)
        .limit(1),
    )
    status_id = await _scalar(
        dbsession,
        select(CIApplicationStatus.ci_application_status_id).where(
            CIApplicationStatus.status == "Draft"
        ),
    )
    application = CIApplication(
        organization_id=organization_id,
        status_id=status_id,
        facility_city="Example City",
        facility_province_state="BC",
        facility_country="Canada",
        facility_nameplate_capacity=1000,
        facility_nameplate_capacity_unit=QuantityUnitsEnum.Litres,
        group_uuid=str(uuid.uuid4()),
        version=0,
    )
    await add_models([application])
    return application.ci_application_id


async def _pathway_input(repo, **overrides):
    application_type = next(
        item
        for item in await repo.get_pathway_application_types()
        if item.type == "New"
    )
    fuel_code_type = (await repo.get_pathway_fuel_code_types())[0]
    fuel_type = (await repo.get_fuel_types())[0]
    transport_mode = (await repo.get_transport_modes())[0].transport_mode
    values = dict(
        application_type_id=application_type.pathway_application_type_id,
        fuel_code_type_id=fuel_code_type.pathway_fuel_code_type_id,
        data_types=["Operational"],
        operating_data_from=date(2025, 1, 1),
        operating_data_to=date(2025, 12, 31),
        proposed_ci=12.5,
        fuel_type_id=fuel_type.fuel_type_id,
        feedstock="Example feedstock",
        feedstock_region="BC",
        feedstock_transport_mode=[{"transportMode": transport_mode, "distance": 100}],
        finished_fuel_transport_mode=[
            {"transportMode": transport_mode, "distance": 200}
        ],
    )
    values.update(overrides)
    return PathwayInputSchema(**values)


@pytest.mark.anyio
async def test_pathway_and_generated_fuel_code_attributes_round_trip(
    dbsession, add_models, repo, fuel_repo, service, analyst
):
    # Plain (id, name) values, so the test holds no lookup rows in the session
    # that could hide a lazy load.
    (first_id, first), (second_id, second), (third_id, third) = [
        tuple(row)
        for row in await dbsession.execute(
            select(
                AdditionalAttribute.additional_attribute_id, AdditionalAttribute.name
            )
            .where(AdditionalAttribute.active.is_(True))
            .order_by(AdditionalAttribute.display_order)
            .limit(3)
        )
    ]
    ci_application_id = await _seed_draft_application(dbsession, add_models)
    pathway = await _pathway_input(
        repo,
        co_processed="Yes - FCC",
        additional_attribute_ids=[second_id, first_id],
    )

    # Step 2 saves the pathway and answers with its attributes.
    dbsession.expunge_all()
    saved = await service.update_step2(
        await repo.get_by_id(ci_application_id),
        CIApplicationStep2Schema(pathways=[pathway]),
        analyst,
    )
    expected = [first, second]
    assert [a.name for a in saved.pathways[0].additional_attributes] == expected
    assert saved.pathways[0].co_processed == "Yes - FCC"

    dbsession.expunge_all()
    reopened = await service.get_ci_application(ci_application_id, analyst)
    assert [a.name for a in reopened.pathways[0].additional_attributes] == expected

    # Generated fuel codes carry the pathway's co-processing and attributes.
    ci_application = await repo.get_by_id(ci_application_id)
    ci_application.ci_application_status = (
        await dbsession.execute(
            select(CIApplicationStatus).where(CIApplicationStatus.status == "Submitted")
        )
    ).scalar_one()
    ci_application.preliminary_risk_assessment = "Low"
    ci_application.verification_1_date = datetime.now(timezone.utc)
    await dbsession.flush()
    dbsession.expunge_all()

    generated = await service.generate_fuel_codes(
        await repo.get_by_id(ci_application_id), analyst
    )
    row = generated.generated_fuel_codes[0]
    assert row.co_processed == "Yes - FCC"
    assert [a.name for a in row.additional_attributes] == expected
    assert row.additional_attribute_ids == [first_id, second_id]

    # Editing a generated fuel code's attributes is saved.
    dbsession.expunge_all()
    updated = await service.update_generated_fuel_code(
        await repo.get_by_id(ci_application_id),
        row.id,
        CIGeneratedFuelCodeUpdateSchema(additional_attribute_ids=[third_id, second_id]),
        analyst,
    )
    assert [a.name for a in updated.additional_attributes] == [second, third]

    dbsession.expunge_all()
    reopened = await service.get_ci_application(ci_application_id, analyst)
    assert reopened.generated_fuel_codes[0].additional_attribute_ids == [
        second_id,
        third_id,
    ]
    dbsession.expunge_all()
    fuel_code = FuelCodeSchema.model_validate(
        await fuel_repo.get_fuel_code(int(row.id))
    )
    assert {a.name for a in fuel_code.additional_attributes} == {second, third}

    # Clearing the selection removes them.
    dbsession.expunge_all()
    cleared = await service.update_generated_fuel_code(
        await repo.get_by_id(ci_application_id),
        row.id,
        CIGeneratedFuelCodeUpdateSchema(additional_attribute_ids=[]),
        analyst,
    )
    assert cleared.additional_attribute_ids == []
    dbsession.expunge_all()
    reopened = await service.get_ci_application(ci_application_id, analyst)
    assert reopened.generated_fuel_codes[0].additional_attribute_ids == []
