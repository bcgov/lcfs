"""The BCeID business GUID columns added for #5525 exist and accept data."""

import pytest
from sqlalchemy import select, text

from lcfs.db.models.user import UserLoginHistory


@pytest.mark.anyio
async def test_bceid_business_columns_are_nullable_without_defaults(dbsession):
    result = await dbsession.execute(
        text(
            """
            SELECT table_name, column_name, is_nullable, column_default,
                   character_maximum_length
            FROM information_schema.columns
            WHERE table_schema = current_schema()
              AND table_name IN ('organization', 'user_login_history')
              AND column_name IN ('bceid_business_guid', 'bceid_business_name')
            """
        )
    )
    columns = {(row.table_name, row.column_name): row for row in result}

    assert set(columns) == {
        ("organization", "bceid_business_guid"),
        ("organization", "bceid_business_name"),
        ("user_login_history", "bceid_business_guid"),
        ("user_login_history", "bceid_business_name"),
    }
    for (_, column_name), row in columns.items():
        assert row.is_nullable == "YES"
        assert row.column_default is None
        expected_length = 64 if column_name == "bceid_business_guid" else 500
        assert row.character_maximum_length == expected_length


@pytest.mark.anyio
async def test_login_history_stores_bceid_business_claims(dbsession, add_models):
    history = UserLoginHistory(
        keycloak_email="bceid.user@example.com",
        external_username="testbceiduser",
        keycloak_user_id="fedcba9876543210fedcba9876543210@bceidbusiness",
        is_login_successful=True,
        bceid_business_guid="0123456789ABCDEF0123456789ABCDEF",
        bceid_business_name="Test Business Ltd.",
    )
    await add_models([history])

    stored = (
        await dbsession.execute(
            select(UserLoginHistory).where(
                UserLoginHistory.user_login_history_id
                == history.user_login_history_id
            )
        )
    ).scalar_one()
    assert stored.bceid_business_guid == "0123456789ABCDEF0123456789ABCDEF"
    assert stored.bceid_business_name == "Test Business Ltd."
