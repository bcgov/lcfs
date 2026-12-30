from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import Column, MetaData, Table, TIMESTAMP, insert, select, text
from sqlalchemy.exc import IntegrityError

from lcfs.db.models import (
    CategoryCarbonIntensity,
    CompliancePeriod,
    ComplianceReport,
    DefaultCarbonIntensity,
    ExpectedUseType,
    FuelCategory,
    FuelCode,
    FuelProductionFacility,
    Form,
    Organization,
    OrganizationLinkKey,
    OrganizationType,
    OtherUses,
    FuelCodePrefix,
    FuelType,
    ProvisionOfTheAct,
)
from lcfs.db.models.fuel.FuelType import QuantityUnitsEnum
from lcfs.db.models.compliance.ComplianceReport import ReportingFrequency
from lcfs.db.models.catalog_timestamp import CatalogTimestamp


pytestmark = pytest.mark.anyio


async def test_catalog_timestamp_preserves_previous_asyncpg_binding(dbsession):
    table_name = "_catalog_timestamp_binding_test"
    physical = Table(
        table_name,
        MetaData(),
        Column("value", TIMESTAMP(timezone=False)),
    )
    previous_model = Table(
        table_name,
        MetaData(),
        Column("value", TIMESTAMP(timezone=True)),
    )
    current_model = Table(
        table_name,
        MetaData(),
        Column("value", CatalogTimestamp()),
    )
    connection = await dbsession.connection()
    await connection.run_sync(physical.create, checkfirst=True)

    inputs = [
        datetime(2025, 1, 2, 3, 4, 5),
        datetime(2025, 1, 2, 3, 4, 5, tzinfo=timezone.utc),
        datetime(
            2025,
            1,
            2,
            3,
            4,
            5,
            tzinfo=timezone(timedelta(hours=7)),
        ),
    ]
    for session_timezone in ("Etc/UTC", "America/Vancouver", "Pacific/Kiritimati"):
        await connection.execute(
            text(f"SET TIME ZONE '{session_timezone}'")
        )
        for input_value in inputs:
            previous_result = (
                await connection.execute(
                    insert(previous_model).values(value=input_value).returning(
                        previous_model.c.value
                    )
                )
            ).scalar_one()
            current_result = (
                await connection.execute(
                    insert(current_model).values(value=input_value).returning(
                        current_model.c.value
                    )
                )
            ).scalar_one()
            assert current_result == previous_result, session_timezone
            assert current_result.tzinfo is None
    await connection.execute(text("SET TIME ZONE 'Etc/UTC'"))


async def test_asyncpg_timestamp_binding_and_round_trip(dbsession):
    form = Form(
        name="Runtime catalog form",
        slug="runtime-catalog-form",
        create_date=datetime(2025, 1, 2, 3, 4, 5),
        update_date=datetime(2025, 1, 2, 3, 4, 6),
    )
    dbsession.add(form)
    await dbsession.flush()
    await dbsession.refresh(form)

    assert form.create_date.tzinfo is None
    assert form.update_date.tzinfo is None

    organization_id = (
        await dbsession.execute(select(Organization.organization_id).limit(1))
    ).scalar_one()
    link = OrganizationLinkKey(
        organization_id=organization_id,
        form_id=form.form_id,
        link_key="runtime-catalog-link-key",
    )
    facility = FuelProductionFacility(name="Runtime catalog facility")
    dbsession.add_all([link, facility])
    await dbsession.flush()
    await dbsession.refresh(link)
    await dbsession.refresh(facility)

    assert link.create_date.tzinfo is None
    assert link.update_date.tzinfo is None
    assert facility.create_date.utcoffset() == timezone.utc.utcoffset(None)
    assert facility.update_date.utcoffset() == timezone.utc.utcoffset(None)

    aware_form = Form(
        name="Aware timestamp compatibility",
        slug="aware-timestamp-compatibility",
        create_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
        update_date=datetime(
            2025, 1, 1, 2, tzinfo=timezone(timedelta(hours=7))
        ),
    )
    dbsession.add(aware_form)
    await dbsession.flush()
    await dbsession.refresh(aware_form)

    assert aware_form.create_date == datetime(2025, 1, 1)
    assert aware_form.update_date == datetime(2024, 12, 31, 19)
    assert aware_form.create_date.tzinfo is None
    assert aware_form.update_date.tzinfo is None


async def test_orm_nullability_matches_existing_database_behavior(dbsession):
    prefix = FuelCodePrefix(fuel_code_prefix_id=987651, prefix="RUN")
    fuel_type = FuelType(
        fuel_type_id=987651,
        fuel_type="Runtime catalog fuel",
        units=QuantityUnitsEnum.Litres,
    )
    dbsession.add_all([prefix, fuel_type])
    await dbsession.flush()

    fuel_code = FuelCode(
        prefix_id=prefix.fuel_code_prefix_id,
        fuel_suffix="999.9",
        company="Runtime Catalog",
        carbon_intensity=0,
        edrms="runtime-catalog",
        application_date=date(2025, 1, 1),
        fuel_type_id=fuel_type.fuel_type_id,
        feedstock="Runtime feedstock",
        feedstock_location="Runtime location",
    )
    dbsession.add(fuel_code)
    await dbsession.flush()
    fuel_code.group_uuid = None
    fuel_code.version = None
    fuel_code.action_type = None
    await dbsession.flush()
    await dbsession.refresh(fuel_code)
    assert fuel_code.group_uuid is None
    assert fuel_code.version is None
    assert fuel_code.action_type is None

    nullable_organization_type = OrganizationType(
        organization_type_id=987651,
        description="Runtime catalog null organization type",
    )
    dbsession.add(nullable_organization_type)
    await dbsession.flush()
    nullable_organization_type.org_type = None
    await dbsession.flush()
    await dbsession.refresh(nullable_organization_type)
    assert nullable_organization_type.org_type is None

    compliance_report_id = (
        await dbsession.execute(select(ComplianceReport.compliance_report_id).limit(1))
    ).scalar_one_or_none()
    if compliance_report_id is None:
        report = ComplianceReport(
            compliance_report_id=987651,
            compliance_period_id=(
                await dbsession.execute(
                    select(CompliancePeriod.compliance_period_id).limit(1)
                )
            ).scalar_one(),
            organization_id=(
                await dbsession.execute(
                    select(Organization.organization_id).limit(1)
                )
            ).scalar_one(),
            compliance_report_group_uuid=str(uuid4()),
            version=0,
            reporting_frequency=ReportingFrequency.ANNUAL,
        )
        dbsession.add(report)
        await dbsession.flush()
        compliance_report_id = report.compliance_report_id

    fuel_type_id = (
        await dbsession.execute(select(FuelType.fuel_type_id).limit(1))
    ).scalar_one()
    fuel_category_id = (
        await dbsession.execute(select(FuelCategory.fuel_category_id).limit(1))
    ).scalar_one()
    provision_id = (
        await dbsession.execute(
            select(ProvisionOfTheAct.provision_of_the_act_id).limit(1)
        )
    ).scalar_one()
    expected_use_id = (
        await dbsession.execute(
            select(ExpectedUseType.expected_use_type_id).limit(1)
        )
    ).scalar_one()
    other_use = OtherUses(
        other_uses_id=987651,
        compliance_report_id=compliance_report_id,
        fuel_type_id=fuel_type_id,
        fuel_category_id=fuel_category_id,
        provision_of_the_act_id=provision_id,
        ci_of_fuel=10,
        quantity_supplied=1,
        units="Litres",
        expected_use_id=expected_use_id,
    )
    dbsession.add(other_use)
    await dbsession.flush()
    other_use.provision_of_the_act_id = None
    other_use.ci_of_fuel = None
    await dbsession.flush()
    await dbsession.refresh(other_use)
    assert other_use.provision_of_the_act_id is None
    assert other_use.ci_of_fuel is None

    facility = FuelProductionFacility(
        name="Explicit null timestamp defaults",
        create_date=None,
        update_date=None,
    )
    dbsession.add(facility)
    await dbsession.flush()
    await dbsession.refresh(facility)
    assert facility.create_date is not None
    assert facility.update_date is not None


@pytest.mark.parametrize("model", [CategoryCarbonIntensity, DefaultCarbonIntensity])
async def test_carbon_intensity_dates_remain_database_required(dbsession, model):
    record = (await dbsession.execute(select(model).limit(1))).scalar_one()
    savepoint = await dbsession.begin_nested()
    record.effective_date = None
    with pytest.raises(IntegrityError):
        await dbsession.flush()
    await savepoint.rollback()
