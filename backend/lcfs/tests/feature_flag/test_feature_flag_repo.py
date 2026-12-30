"""Repository tests against the test database."""

from unittest.mock import Mock

import pytest

from lcfs.db.base import current_user_var
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.web.api.feature_flag.repo import FeatureFlagOverrideRepository


@pytest.fixture
def repo(dbsession):
    return FeatureFlagOverrideRepository(db=dbsession)


@pytest.fixture
async def admin_user():
    # Async so the context variable is set in the task the test runs in
    user = Mock(keycloak_username="sys_admin")
    current_user_var.set(user)
    return user


@pytest.mark.anyio
async def test_upsert_creates_then_updates_one_row(repo, admin_user):
    created = await repo.upsert("ciApplications", False)
    updated = await repo.upsert("ciApplications", True)

    assert updated.feature_flag_override_id == created.feature_flag_override_id
    assert updated.enabled is True
    assert updated.create_user == "sys_admin"
    assert updated.update_user == "sys_admin"
    assert [(o.name, o.enabled) for o in await repo.get_all()] == [
        ("ciApplications", True)
    ]


@pytest.mark.anyio
async def test_delete_by_name(repo, admin_user):
    await repo.upsert("lcjfip", True)

    assert await repo.delete_by_name("lcjfip") is True
    assert await repo.delete_by_name("lcjfip") is False
    assert await repo.get_all() == []


@pytest.mark.anyio
async def test_get_all_with_names_includes_who_made_the_change(
    dbsession, repo, admin_user
):
    dbsession.add(
        UserProfile(keycloak_username="sys_admin", first_name="Sys", last_name="Admin")
    )
    await dbsession.flush()
    await repo.upsert("manageFse", True)

    [(override, first, last)] = await repo.get_all_with_names()

    assert (override.name, first, last) == ("manageFse", "Sys", "Admin")


@pytest.mark.anyio
async def test_get_all_with_names_keeps_changes_by_unknown_users(repo, admin_user):
    await repo.upsert("manageFse", True)

    [(_, first, last)] = await repo.get_all_with_names()

    assert (first, last) == (None, None)


@pytest.mark.anyio
async def test_get_history_returns_one_flag_newest_first(repo, admin_user):
    await repo.add_change("manageFse", False)
    await repo.add_change("lcjfip", True)
    await repo.add_change("manageFse", True)
    await repo.add_change("manageFse", None)

    history = await repo.get_history("manageFse", limit=50)

    assert [change.enabled for change, _, _ in history] == [None, True, False]
    assert {change.create_user for change, _, _ in history} == {"sys_admin"}


@pytest.mark.anyio
async def test_get_history_respects_the_limit(repo, admin_user):
    for enabled in (True, False, True):
        await repo.add_change("manageFse", enabled)

    history = await repo.get_history("manageFse", limit=2)

    assert len(history) == 2


@pytest.mark.anyio
async def test_get_history_includes_who_made_the_change(dbsession, repo, admin_user):
    dbsession.add(
        UserProfile(keycloak_username="sys_admin", first_name="Sys", last_name="Admin")
    )
    await dbsession.flush()
    await repo.add_change("manageFse", True)

    [(change, first, last)] = await repo.get_history("manageFse", limit=50)

    assert (change.enabled, first, last) == (True, "Sys", "Admin")
