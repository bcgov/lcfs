from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Column, Index, Integer, MetaData, Table, create_engine

from lcfs.db.migrations.autogenerate import include_object
from lcfs.db.models.schema_comments import (
    COMMENTED_COLUMNS,
    NULL_COMMENT_COLUMNS,
    TABLE_COMMENTS,
)
from lcfs.db.base import Base
from lcfs.db.models.Location import Location
from lcfs.db.models.compliance.ComplianceReportStatus import (
    ComplianceReportStatusEnum,
    LegacyComplianceReportStatusEnum,
)
from lcfs.db.models.compliance.ComplianceReport import (
    QuantityUnitsEnum as ComplianceReportQuantityUnitsEnum,
)
from lcfs.db.models.fuel.FuelCodeStatus import FuelCodeStatusEnum
from lcfs.db.models.fuel.FuelType import QuantityUnitsEnum
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.other_uses.schema import OtherUsesCreateSchema


def test_schema_comment_overrides_are_explicit_and_applied():
    overridden = len(NULL_COMMENT_COLUMNS) + sum(
        len(columns) for columns in COMMENTED_COLUMNS.values()
    )

    assert overridden == 104
    assert all(
        Base.metadata.tables[table_name].c[column_name].comment is None
        for table_name, column_name in NULL_COMMENT_COLUMNS
    )
    assert all(
        Base.metadata.tables[table_name].c[column_name].comment == comment
        for comment, columns in COMMENTED_COLUMNS.items()
        for table_name, column_name in columns
    )
    assert len(TABLE_COMMENTS) == 12
    assert all(
        Base.metadata.tables[table_name].comment == comment
        for table_name, comment in TABLE_COMMENTS.items()
    )


def test_charging_site_fk_does_not_redeclare_dropped_index():
    indexes = Base.metadata.tables["charging_equipment"].indexes

    assert "ix_charging_equipment_charging_site_id" not in {
        index.name for index in indexes
    }


def test_location_orm_matches_migration_owned_shape():
    assert Location.__tablename__ == "location"
    assert {column.name: str(column.type) for column in Location.__table__.columns} == {
        "id": "INTEGER",
        "city": "VARCHAR(1000)",
        "province_state": "VARCHAR(1000)",
        "country": "VARCHAR(1000)",
        "latitude": "NUMERIC(10, 6)",
        "longitude": "NUMERIC(10, 6)",
    }
    assert not any(
        column.name in {"create_date", "update_date", "create_user", "update_user"}
        for column in Location.__table__.columns
    )


def test_catalog_nullability_alignment_preserves_write_defaults():
    timestamp_pairs = {
        "forms": ("create_date", "update_date"),
        "organization_link_keys": ("create_date", "update_date"),
        "fuel_production_facility": ("create_date", "update_date"),
    }
    for table_name, column_names in timestamp_pairs.items():
        for column_name in column_names:
            column = Base.metadata.tables[table_name].c[column_name]
            assert column.nullable is False
            assert str(column.server_default.arg) == "now()"

    for table_name in ("category_carbon_intensity", "default_carbon_intensity"):
        for column_name in ("effective_date", "expiration_date"):
            assert Base.metadata.tables[table_name].c[column_name].nullable is False

    for column_name in ("group_uuid", "version", "action_type"):
        assert Base.metadata.tables["fuel_code"].c[column_name].nullable is True

    assert OtherUsesCreateSchema.model_fields["provision_of_the_act"].is_required()
    assert OtherUsesCreateSchema.model_fields["ci_of_fuel"].default is None


def test_orm_enums_match_preserved_catalog_order():
    from lcfs.web.api.compliance_report.workflow import TRANSITIONS

    assert [item.name for item in ComplianceReportStatusEnum] == [
        "Draft",
        "Submitted",
        "Analyst_adjustment",
        "Recommended_by_analyst",
        "Recommended_by_manager",
        "Assessed",
        "Exempted",
        "Not_recommended_by_analyst",
        "Not_recommended_by_manager",
        "Rejected",
        "Supplemental_requested",
    ]
    assert "Reassessed" not in ComplianceReportStatusEnum.__members__
    assert "Reassessed" not in TRANSITIONS
    assert [item.name for item in QuantityUnitsEnum] == [
        "Litres",
        "Kilograms",
        "Kilowatt_hour",
        "Gigajoules",
        "Cubic_metres",
    ]
    assert [item.name for item in ComplianceReportQuantityUnitsEnum] == [
        "Litres",
        "Kilograms",
        "Kilowatt_hour",
        "Gigajoules",
        "Cubic_metres",
    ]
    assert [item.name for item in FuelCodeStatusEnum] == [
        "Draft",
        "Recommended",
        "Approved",
        "Deleted",
    ]
    assert [item.name for item in RoleEnum] == [
        "SYSTEM_ADMIN",
        "GOVERNMENT",
        "ADMINISTRATOR",
        "ANALYST",
        "COMPLIANCE_MANAGER",
        "DIRECTOR",
        "SUPPLIER",
        "MANAGE_USERS",
        "TRANSFER",
        "COMPLIANCE_REPORTING",
        "SIGNING_AUTHORITY",
        "READ_ONLY",
        "CI_APPLICANT",
        "IA_PROPONENT",
        "IA_ANALYST",
        "IA_MANAGER",
        "IA_SIGNER",
        "LCJFIP_APPLICANT",
        "LCJFIP_ADMINISTRATOR",
    ]

    assert Base.metadata.tables["compliance_report_status"].c.status.type.enums == [
        "Draft",
        "Submitted",
        "Recommended_by_analyst",
        "Recommended_by_manager",
        "Assessed",
        "Reassessed",
        "Rejected",
        "Not_recommended_by_analyst",
        "Not_recommended_by_manager",
        "Analyst_adjustment",
        "Supplemental_requested",
        "Exempted",
    ]
    assert Base.metadata.tables["fuel_code"].c.facility_nameplate_capacity_unit.type.enums == [
        "Litres",
        "Kilograms",
        "Kilowatt_hour",
        "Cubic_metres",
        "Gigajoules",
    ]
    assert Base.metadata.tables["fuel_code_status"].c.status.type.enums == [
        "Draft",
        "Approved",
        "Deleted",
        "Recommended",
    ]
    assert Base.metadata.tables["role"].c.name.type.enums == [
        "GOVERNMENT",
        "ADMINISTRATOR",
        "ANALYST",
        "COMPLIANCE_MANAGER",
        "DIRECTOR",
        "SUPPLIER",
        "MANAGE_USERS",
        "TRANSFER",
        "COMPLIANCE_REPORTING",
        "SIGNING_AUTHORITY",
        "READ_ONLY",
        "CI_APPLICANT",
        "IA_PROPONENT",
        "SYSTEM_ADMIN",
        "IA_ANALYST",
        "IA_MANAGER",
        "IA_SIGNER",
        "LCJFIP_APPLICANT",
        "LCJFIP_ADMINISTRATOR",
    ]
    from sqlalchemy.dialects.postgresql import dialect

    catalog_status_type = (
        Base.metadata.tables["compliance_report_status"]
        .c.status.type.dialect_impl(dialect())
    )
    assert "Reassessed" in catalog_status_type.enums
    status_processor = catalog_status_type.result_processor(None, None)
    assert (
        status_processor("Reassessed")
        is LegacyComplianceReportStatusEnum.Reassessed
    )

    from sqlalchemy.dialects.sqlite import dialect as sqlite_dialect

    sqlite_status_type = (
        Base.metadata.tables["compliance_report_status"]
        .c.status.type.dialect_impl(sqlite_dialect())
    )
    assert "Reassessed" in sqlite_status_type.enums


def test_autogenerate_excludes_only_sql_owned_objects():
    actual = MetaData()
    allocation = Table(
        "allocation_agreement", actual, Column("id", Integer, primary_key=True)
    )
    Index("idx_allocation_agreement_addr_norm", allocation.c.id)
    Index("unexpected_index", allocation.c.id)
    Table("scheduled_job_lease", actual, Column("id", Integer, primary_key=True))
    Table("location", actual, Column("id", Integer, primary_key=True))
    Table("unexpected_table", actual, Column("id", Integer, primary_key=True))

    desired = MetaData()
    Table("allocation_agreement", desired, Column("id", Integer, primary_key=True))
    Table("mv_credit_ledger", desired, Column("id", Integer, primary_key=True))

    with create_engine("sqlite://").connect() as connection:
        actual.create_all(connection)
        context = MigrationContext.configure(
            connection, opts={"include_object": include_object}
        )
        differences = compare_metadata(context, desired)

    assert {(diff[0], diff[1].name) for diff in differences} == {
        ("remove_index", "unexpected_index"),
        ("remove_table", "location"),
        ("remove_table", "unexpected_table"),
    }


def test_autogenerate_checks_sql_owned_table_if_orm_starts_managing_it():
    actual = MetaData()
    desired = MetaData()
    Table("scheduled_job_lease", actual, Column("id", Integer, primary_key=True))
    Table(
        "scheduled_job_lease",
        desired,
        Column("id", Integer, primary_key=True),
        Column("new_column", Integer),
    )

    with create_engine("sqlite://").connect() as connection:
        actual.create_all(connection)
        context = MigrationContext.configure(
            connection, opts={"include_object": include_object}
        )
        differences = compare_metadata(context, desired)

    assert len(differences) == 1
    assert differences[0][0:3] == ("add_column", None, "scheduled_job_lease")
    assert differences[0][3].name == "new_column"


def test_autogenerate_reports_owned_index_name_on_unrelated_table():
    actual = MetaData()
    table = Table("other_table", actual, Column("id", Integer, primary_key=True))
    Index("idx_allocation_agreement_addr_norm", table.c.id)
    desired = MetaData()
    Table("other_table", desired, Column("id", Integer, primary_key=True))

    with create_engine("sqlite://").connect() as connection:
        actual.create_all(connection)
        context = MigrationContext.configure(
            connection, opts={"include_object": include_object}
        )
        differences = compare_metadata(context, desired)

    assert len(differences) == 1
    assert differences[0][0] == "remove_index"
    assert differences[0][1].name == "idx_allocation_agreement_addr_norm"
