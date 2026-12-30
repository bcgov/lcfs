"""Autogenerate ownership boundaries for objects maintained outside ORM metadata."""

SQL_MANAGED_TABLES = frozenset(
    {
        "charging_equipment_snapshot_c7e4d9a1b2f6",
        "fse_reporting_mv_refresh_state",
        "organization_company_overview_backup",
        "scheduled_job_lease",
    }
)

SQL_MANAGED_INDEXES = frozenset(
    {
        ("allocation_agreement", "idx_allocation_agreement_addr_norm"),
        ("final_supply_equipment", "idx_fse_full_address_norm"),
        ("final_supply_equipment", "idx_fse_organization_name_norm"),
    }
)

SQL_MANAGED_LEGACY_ENUMS = frozenset({"usertypeenum"})


def include_enum(name):
    return name not in SQL_MANAGED_LEGACY_ENUMS


def include_object(object, name, type_, reflected, compare_to):
    if type_ == "table":
        if name == "mv_credit_ledger":
            return False
        if reflected and compare_to is None and name in SQL_MANAGED_TABLES:
            return False
    elif type_ == "index" and reflected and compare_to is None:
        if (object.table.name, name) in SQL_MANAGED_INDEXES:
            return False
    return True
