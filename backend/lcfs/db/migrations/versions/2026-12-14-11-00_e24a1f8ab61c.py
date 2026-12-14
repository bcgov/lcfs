"""Add additional attributes to the fuel code Metabase view.

Rebuilds vw_fuel_code_base from sql/views/metabase.sql so it carries the
fuel code's active additional attribute names.

Revision ID: e24a1f8ab61c
Revises: 5665b2c3d4e5
Create Date: 2026-12-14 11:00:00.000000
"""

import re

from lcfs.db.dependencies import (
    create_role_if_not_exists,
    execute_sql_sections,
    find_and_read_sql_file,
    parse_sql_sections,
)

revision = "e24a1f8ab61c"
down_revision = "5665b2c3d4e5"
branch_labels = None
depends_on = None

SECTION = "Fuel Code Base View"


def _fuel_code_view_sections():
    create_role_if_not_exists()
    return parse_sql_sections(find_and_read_sql_file(sqlFile="metabase.sql"))


def upgrade() -> None:
    execute_sql_sections(_fuel_code_view_sections(), [SECTION])


def downgrade() -> None:
    # Rebuild the view without the attribute join, so the previous migration
    # can drop the attribute tables.
    sql = _fuel_code_view_sections()[SECTION]
    sql = re.sub(
        r"\n\s*additional_attrs\.attribute_names AS additional_attributes,", "", sql
    )
    sql = re.sub(
        r"\nLEFT JOIN LATERAL \(\n(?:(?!\nLEFT JOIN LATERAL).)*?\) additional_attrs ON TRUE",
        "",
        sql,
        flags=re.S,
    )
    if "additional_attribute" in sql:
        raise RuntimeError("Could not remove additional attributes from the view.")
    execute_sql_sections({SECTION: sql}, [SECTION])
