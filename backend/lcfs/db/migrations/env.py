import asyncio
import alembic_postgresql_enum
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio.engine import create_async_engine
from sqlalchemy.pool import NullPool
from sqlalchemy.future import Connection

from lcfs.db.meta import meta
from lcfs.db.models import load_all_models
from lcfs.settings import settings
from lcfs.db.base import Base

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

load_all_models()

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Add your model's MetaData object here
# for 'autogenerate' support
target_metadata = Base.metadata

# Only relations owned by the frozen SQL assets, not arbitrary unmapped tables.
exclude_tables = {
    "mv_transaction_aggregate",
    "mv_transaction_count",
    "mv_director_review_transaction_count",
    "mv_org_compliance_report_count",
    "mv_compliance_report_count",
    "mv_fuel_code_count",
    "mv_credit_ledger",
    "mv_fse_reporting_base_pref",
    "transaction_status_view",
    "v_compliance_report",
    "v_fse_reporting_base",
    "vw_allocation_agreement_analytics_base",
    "vw_allocation_agreement_base",
    "vw_allocation_agreement_chained",
    "vw_allocation_agreement_duplicate_check",
    "vw_allocation_agreement_extended_base",
    "vw_bceid_daily_login_summary",
    "vw_bceid_user_statistics",
    "vw_compliance_report_analytics_base",
    "vw_compliance_report_assignee_breakdown",
    "vw_compliance_report_base",
    "vw_compliance_report_chained",
    "vw_compliance_report_flow_metrics",
    "vw_compliance_report_fuel_supply_base",
    "vw_compliance_report_fuel_volume_history",
    "vw_compliance_report_fuel_volume_visualisation",
    "vw_compliance_report_queue_flow",
    "vw_compliance_report_service_levels",
    "vw_compliance_report_status_medians",
    "vw_compliance_report_status_timeline",
    "vw_compliance_report_throughput",
    "vw_compliance_report_versions",
    "vw_compliance_report_wip_summary",
    "vw_compliance_reports_time_per_status",
    "vw_electricity_allocation_fse_match",
    "vw_fse_base",
    "vw_fse_duplicate_check",
    "vw_fuel_category_yoy",
    "vw_fuel_code_base",
    "vw_fuel_export_analytics_base",
    "vw_fuel_supply_analytics_base",
    "vw_fuel_supply_annual",
    "vw_fuel_supply_base",
    "vw_fuel_supply_fuel_code_base",
    "vw_fuel_supply_map",
    "vw_fuel_supply_yoy",
    "vw_fuel_type_composition",
    "vw_fuels_other_use_base",
    "vw_lcjfip_application_base",
    "vw_lcjfip_purchase_detail_base",
    "vw_login_failures_analysis",
    "vw_notional_transfer_base",
    "vw_reports_waiting_review",
    "vw_transaction_base",
    "vw_transfer_base",
    "vw_user_login_analytics_base",
}


def include_object(object, name, type_, reflected, compare_to):
    if type_ == "table" and (
        name in exclude_tables
        or (
            name in {"fse_reporting_mv_refresh_state", "scheduled_job_lease"}
            and reflected
            and compare_to is None
        )
    ):
        return False
    return True


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well. By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    context.configure(
        url=str(settings.db_url),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
        transaction_per_migration=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """
    Run actual sync migrations.

    :param connection: connection to the database.
    """
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_object=include_object,
        transaction_per_migration=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """
    Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.
    """
    connectable = create_async_engine(str(settings.db_url), poolclass=NullPool)

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)


if context.is_offline_mode():
    run_migrations_offline()
else:
    try:
        # This will raise if there's already a running loop (e.g., in pytest)
        asyncio.run(run_migrations_online())
    except RuntimeError as e:
        if "asyncio.run() cannot be called from a running event loop" in str(e):
            # Fallback: Schedule task directly on the running loop (pytest/anyio case)
            loop = asyncio.get_event_loop()
            loop.create_task(run_migrations_online())
        else:
            raise
