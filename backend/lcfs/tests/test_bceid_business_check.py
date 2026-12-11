"""BCeID business GUID check at login (#5527). All GUIDs and names are made up.

These tests run the authentication backend against the test database inside
one outer transaction that is rolled back afterwards. Each `session.begin()`
in the backend becomes a savepoint, so a rolled-back attempt is really lost
and a committed one is really kept.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker
from starlette.exceptions import HTTPException
from starlette.requests import Request

from lcfs.db.models import UserLoginHistory
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.services.keycloak import authentication
from lcfs.services.keycloak.authentication import (
    RecordedLoginRejection,
    UserAuthentication,
)
from lcfs.settings import Settings

BUSINESS_A = "a" * 32
BUSINESS_B = "b" * 32
ORGANIZATION_ID = 9201
OTHER_ORGANIZATION_ID = 9202


@pytest.fixture
async def auth_db(_engine):
    """A session factory whose work is rolled back after the test."""
    async with _engine.connect() as connection:
        outer = await connection.begin()
        factory = async_sessionmaker(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield factory
        finally:
            await outer.rollback()


async def add_organization(factory, organization_id=ORGANIZATION_ID, guid=None):
    async with factory() as session, session.begin():
        session.add(
            Organization(
                organization_id=organization_id,
                name=f"Business Check Test Organization {organization_id}",
                organization_type_id=1,
                bceid_business_guid=guid,
            )
        )


async def add_user(
    factory,
    n,
    organization_id=ORGANIZATION_ID,
    bound=False,
    identity_provider="bceidbusiness",
):
    username = f"business-check-user-{n}"
    async with factory() as session, session.begin():
        session.add(
            UserProfile(
                keycloak_username=username,
                keycloak_email=f"{username}@example.com",
                email=f"{username}@example.com",
                first_name="Business",
                last_name=f"Check {n}",
                is_active=True,
                organization_id=organization_id,
                keycloak_user_id=user_login(n, identity_provider) if bound else None,
            )
        )


def user_login(n, identity_provider="bceidbusiness"):
    return f"{n:032x}@{identity_provider}"


def bceid_token(n, guid=BUSINESS_A, name="Test Business Ltd."):
    username = f"business-check-user-{n}"
    token = {
        "identity_provider": "bceidbusiness",
        "preferred_username": user_login(n),
        "bceid_username": username,
        "email": f"{username}@example.com",
    }
    if guid is not None:
        token["bceid_business_guid"] = guid
        token["bceid_business_name"] = name
    return token


def idir_token(n):
    username = f"business-check-user-{n}"
    return {
        "identity_provider": "idir",
        "preferred_username": user_login(n, "idir"),
        "idir_username": username,
        "email": f"{username}@example.com",
    }


def backend_for(factory, mode="off", token=None):
    backend = UserAuthentication(
        AsyncMock(), factory, Settings(bceid_business_guid_check=mode)
    )
    backend.refresh_jwk = AsyncMock()
    backend.test_keycloak_user = token
    return backend


def bearer_request():
    request = MagicMock(spec=Request)
    request.headers = {"Authorization": "Bearer test-token"}
    request.state.bceid_business_check = None
    return request


async def sign_in(factory, mode, token):
    request = bearer_request()
    _, user = await backend_for(factory, mode, token).authenticate(request)
    return user, request


async def history(factory, n, identity_provider="bceidbusiness"):
    async with factory() as session:
        rows = (
            await session.execute(
                select(UserLoginHistory)
                .where(
                    UserLoginHistory.keycloak_user_id
                    == user_login(n, identity_provider)
                )
                .order_by(UserLoginHistory.user_login_history_id)
            )
        ).scalars()
        return [(row.is_login_successful, row.login_error_message) for row in rows]


async def organization_business(factory, organization_id=ORGANIZATION_ID):
    async with factory() as session:
        row = (
            await session.execute(
                select(
                    Organization.bceid_business_guid,
                    Organization.bceid_business_name,
                ).where(Organization.organization_id == organization_id)
            )
        ).one()
        return tuple(row)


async def binding(factory, n):
    async with factory() as session:
        return await session.scalar(
            select(UserProfile.keycloak_user_id).where(
                UserProfile.keycloak_username == f"business-check-user-{n}"
            )
        )


# --------------------------------------------------------------------------
# Failed attempts are kept
# --------------------------------------------------------------------------


@pytest.mark.anyio
async def test_rejected_login_is_saved_to_login_history(auth_db):
    with pytest.raises(HTTPException) as exc_info:
        await sign_in(auth_db, "off", bceid_token(1))

    assert exc_info.value.status_code == 403
    assert not isinstance(exc_info.value, RecordedLoginRejection)
    assert await history(auth_db, 1) == [
        (False, "No User with that configuration exists.")
    ]


# --------------------------------------------------------------------------
# off
# --------------------------------------------------------------------------


@pytest.mark.anyio
async def test_off_binds_whatever_the_business(auth_db):
    await add_organization(auth_db, guid=BUSINESS_B.upper())
    await add_user(auth_db, 1)

    user, request = await sign_in(auth_db, "off", bceid_token(1, guid=BUSINESS_A))

    assert user.keycloak_username == "business-check-user-1"
    assert await binding(auth_db, 1) == user_login(1)
    assert await history(auth_db, 1) == [(True, None)]
    assert request.state.bceid_business_check is None


# --------------------------------------------------------------------------
# enforce
# --------------------------------------------------------------------------


@pytest.mark.anyio
async def test_enforce_binds_a_matching_business(auth_db):
    await add_organization(auth_db, guid=BUSINESS_A.upper())
    await add_user(auth_db, 1)

    # The token's GUID is compared case-insensitively.
    await sign_in(auth_db, "enforce", bceid_token(1, guid=BUSINESS_A))

    assert await binding(auth_db, 1) == user_login(1)
    assert await history(auth_db, 1) == [(True, None)]


@pytest.mark.anyio
@pytest.mark.parametrize(
    "guid, reason",
    [
        (BUSINESS_B, authentication.BUSINESS_GUID_MISMATCH),
        (None, authentication.BUSINESS_GUID_MISSING),
    ],
)
async def test_enforce_rejects_a_first_bind_from_another_business(
    auth_db, guid, reason
):
    await add_organization(auth_db, guid=BUSINESS_A.upper())
    await add_user(auth_db, 1)

    with pytest.raises(HTTPException) as exc_info:
        await sign_in(auth_db, "enforce", bceid_token(1, guid=guid))

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "No User with that configuration exists."
    assert await binding(auth_db, 1) is None
    assert await history(auth_db, 1) == [(False, reason)]


@pytest.mark.anyio
async def test_enforce_rejects_a_bound_user_from_another_business(auth_db):
    await add_organization(auth_db, guid=BUSINESS_A.upper())
    await add_user(auth_db, 1, bound=True)

    with pytest.raises(HTTPException) as exc_info:
        await sign_in(auth_db, "enforce", bceid_token(1, guid=BUSINESS_B))

    assert exc_info.value.status_code == 403
    assert await history(auth_db, 1) == [(False, authentication.BUSINESS_GUID_MISMATCH)]
    # The binding stays: the account is refused, not detached.
    assert await binding(auth_db, 1) == user_login(1)


@pytest.mark.anyio
async def test_enforce_stores_the_business_at_an_organizations_first_sign_in(
    auth_db,
):
    await add_organization(auth_db)
    await add_user(auth_db, 1)

    _, request = await sign_in(auth_db, "enforce", bceid_token(1))

    assert await organization_business(auth_db) == (
        BUSINESS_A.upper(),
        "Test Business Ltd.",
    )
    assert await history(auth_db, 1) == [
        (True, authentication.BUSINESS_GUID_SET_AT_FIRST_SIGN_IN)
    ]
    async with auth_db() as session:
        audited = await session.scalar(
            text(
                "SELECT count(*) FROM audit_log WHERE table_name = 'organization' "
                "AND row_id::text = :id AND create_user = :user"
            ),
            {"id": str(ORGANIZATION_ID), "user": "business-check-user-1"},
        )
    assert audited == 1

    # A second user from another business is then refused.
    await add_user(auth_db, 2)
    with pytest.raises(HTTPException):
        await sign_in(auth_db, "enforce", bceid_token(2, guid=BUSINESS_B))


@pytest.mark.anyio
async def test_enforce_leaves_an_organization_with_bound_users_unset(auth_db):
    await add_organization(auth_db)
    await add_user(auth_db, 1, bound=True)
    await add_user(auth_db, 2)

    await sign_in(auth_db, "enforce", bceid_token(2))

    assert await organization_business(auth_db) == (None, None)
    assert await binding(auth_db, 2) == user_login(2)
    assert await history(auth_db, 2) == [(True, authentication.BUSINESS_GUID_NOT_SET)]


@pytest.mark.anyio
async def test_enforce_does_not_check_idir_logins(auth_db):
    await add_user(auth_db, 1, organization_id=None, identity_provider="idir")

    user, _ = await sign_in(auth_db, "enforce", idir_token(1))

    assert user.organization_id is None
    assert await history(auth_db, 1, "idir") == [(True, None)]


@pytest.mark.anyio
@pytest.mark.parametrize(
    "stored, rejected", [(BUSINESS_A.upper(), False), (BUSINESS_B.upper(), True)]
)
async def test_storing_the_business_when_another_sign_in_got_there_first(
    auth_db, stored, rejected
):
    """The organization was set between the check and the update."""
    await add_organization(auth_db, guid=stored)
    await add_user(auth_db, 1)
    backend = backend_for(auth_db, "enforce")

    async with auth_db() as session, session.begin():
        user = await session.scalar(
            select(UserProfile).where(
                UserProfile.keycloak_username == "business-check-user-1"
            )
        )
        store = backend._store_organization_business(
            session, bceid_token(1), user, BUSINESS_A.upper(), "Test Business Ltd."
        )
        if rejected:
            with pytest.raises(RecordedLoginRejection):
                await store
        else:
            await store

    assert (await organization_business(auth_db))[0] == stored


# --------------------------------------------------------------------------
# report
# --------------------------------------------------------------------------


@pytest.mark.anyio
async def test_report_allows_a_mismatch_and_records_it(auth_db):
    await add_organization(auth_db, guid=BUSINESS_A.upper())
    await add_user(auth_db, 1)

    _, request = await sign_in(auth_db, "report", bceid_token(1, guid=BUSINESS_B))

    note = f"{authentication.BUSINESS_GUID_MISMATCH} Allowed in report mode."
    assert await binding(auth_db, 1) == user_login(1)
    assert await history(auth_db, 1) == [(True, note)]
    assert request.state.bceid_business_check == note


@pytest.mark.anyio
async def test_report_keeps_a_bound_users_note_for_the_logged_in_route(auth_db):
    await add_organization(auth_db, guid=BUSINESS_A.upper())
    await add_user(auth_db, 1, bound=True)

    _, request = await sign_in(auth_db, "report", bceid_token(1, guid=None))

    assert request.state.bceid_business_check == (
        f"{authentication.BUSINESS_GUID_MISSING} Allowed in report mode."
    )
    # Bound users are checked on every request; only POST /users/logged-in
    # writes their history, once per sign in.
    assert await history(auth_db, 1) == []


@pytest.mark.anyio
async def test_report_does_not_store_the_business(auth_db):
    await add_organization(auth_db)
    await add_user(auth_db, 1)

    await sign_in(auth_db, "report", bceid_token(1))

    assert await organization_business(auth_db) == (None, None)
    assert await history(auth_db, 1) == [
        (True, authentication.BUSINESS_GUID_WOULD_BE_SET)
    ]


def test_unknown_mode_counts_as_off():
    backend = UserAuthentication(AsyncMock(), MagicMock(), MagicMock())
    assert backend._business_check_mode() == authentication.BUSINESS_CHECK_OFF
