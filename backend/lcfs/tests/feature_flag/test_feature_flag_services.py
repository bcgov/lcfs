from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from lcfs.db.models.feature_flag.FeatureFlagChangeLog import FeatureFlagChangeLog
from lcfs.db.models.feature_flag.FeatureFlagOverride import FeatureFlagOverride
from lcfs.web.api.feature_flag.schema import FeatureFlagChange, ManagedFeatureFlag
from lcfs.web.api.feature_flag.services import FEATURE_FLAG_HISTORY_LIMIT


@pytest.mark.anyio
async def test_get_overrides_returns_managed_flags(
    feature_flag_service, mock_feature_flag_repo
):
    mock_feature_flag_repo.get_all = AsyncMock(
        return_value=[
            FeatureFlagOverride(name="ciApplications", enabled=True),
            FeatureFlagOverride(name="lcjfip", enabled=False),
        ]
    )

    result = await feature_flag_service.get_overrides()

    assert [(o.name, o.enabled) for o in result] == [
        ("ciApplications", True),
        ("lcjfip", False),
    ]


@pytest.mark.anyio
async def test_get_overrides_drops_unmanaged_flags(
    feature_flag_service, mock_feature_flag_repo
):
    """A stored row for a retired or deploy-managed flag is never served."""
    mock_feature_flag_repo.get_all = AsyncMock(
        return_value=[
            FeatureFlagOverride(name="macroEnabledUploads", enabled=True),
            FeatureFlagOverride(name="retiredFlag", enabled=True),
            FeatureFlagOverride(name="manageFse", enabled=True),
        ]
    )

    result = await feature_flag_service.get_overrides()

    assert [o.name for o in result] == ["manageFse"]


@pytest.mark.anyio
@pytest.mark.parametrize("enabled", [True, False])
async def test_set_flag_upserts_override(
    feature_flag_service, mock_feature_flag_repo, enabled
):
    mock_feature_flag_repo.upsert = AsyncMock(
        return_value=FeatureFlagOverride(name="ciApplications", enabled=enabled)
    )

    result = await feature_flag_service.set_flag(
        ManagedFeatureFlag.CI_APPLICATIONS, enabled
    )

    mock_feature_flag_repo.upsert.assert_called_once_with("ciApplications", enabled)
    mock_feature_flag_repo.add_change.assert_called_once_with("ciApplications", enabled)
    assert result.name == "ciApplications"
    assert result.enabled is enabled


@pytest.mark.anyio
async def test_reset_flag_deletes_override(
    feature_flag_service, mock_feature_flag_repo
):
    mock_feature_flag_repo.delete_by_name = AsyncMock(return_value=True)

    result = await feature_flag_service.reset_flag(ManagedFeatureFlag.LCJFIP)

    mock_feature_flag_repo.delete_by_name.assert_called_once_with("lcjfip")
    # Recorded as a reset in the flag's history
    mock_feature_flag_repo.add_change.assert_called_once_with("lcjfip", None)
    assert result is True


@pytest.mark.anyio
async def test_reset_without_an_override_records_nothing(
    feature_flag_service, mock_feature_flag_repo
):
    mock_feature_flag_repo.delete_by_name = AsyncMock(return_value=False)

    result = await feature_flag_service.reset_flag(ManagedFeatureFlag.LCJFIP)

    mock_feature_flag_repo.add_change.assert_not_called()
    assert result is False


@pytest.mark.anyio
async def test_get_override_details_names_who_changed_each_flag(
    feature_flag_service, mock_feature_flag_repo
):
    changed_at = datetime(2026, 12, 16, 18, tzinfo=timezone.utc)
    mock_feature_flag_repo.get_all_with_names = AsyncMock(
        return_value=[
            (
                FeatureFlagOverride(
                    name="ciApplications",
                    enabled=True,
                    update_user="sys_admin",
                    update_date=changed_at,
                ),
                "Sys",
                "Admin",
            ),
            (
                FeatureFlagOverride(
                    name="lcjfip", enabled=False, update_user="db_script"
                ),
                None,
                None,
            ),
            (FeatureFlagOverride(name="retiredFlag", enabled=True), None, None),
        ]
    )

    result = await feature_flag_service.get_override_details()

    assert [(o.name, o.enabled, o.changed_by, o.changed_at) for o in result] == [
        ("ciApplications", True, "Sys Admin", changed_at),
        # No user profile: the username stands in
        ("lcjfip", False, "db_script", None),
    ]


def change_row(enabled, user="sys_admin", hour=18, name=None):
    """A change log row as get_history returns it, with the user's names."""
    change = FeatureFlagChangeLog(
        name="lcjfip",
        enabled=enabled,
        create_user=user,
        create_date=datetime(2026, 12, 16, hour, tzinfo=timezone.utc),
    )
    first, last = name if name else (None, None)
    return (change, first, last)


@pytest.mark.anyio
async def test_get_history_describes_each_change(
    feature_flag_service, mock_feature_flag_repo
):
    mock_feature_flag_repo.get_history = AsyncMock(
        return_value=[
            change_row(None, hour=21, name=("Sys", "Admin")),
            change_row(True, user="other_admin", hour=20),
            change_row(False, hour=19, name=("Sys", "Admin")),
        ]
    )

    result = await feature_flag_service.get_history(ManagedFeatureFlag.LCJFIP)

    mock_feature_flag_repo.get_history.assert_called_once_with(
        "lcjfip", FEATURE_FLAG_HISTORY_LIMIT
    )
    assert [(e.change, e.changed_by, e.changed_at.hour) for e in result] == [
        (FeatureFlagChange.RESET_TO_DEFAULT, "Sys Admin", 21),
        # No user profile: the username stands in
        (FeatureFlagChange.TURNED_ON, "other_admin", 20),
        (FeatureFlagChange.TURNED_OFF, "Sys Admin", 19),
    ]


def test_macro_uploads_is_not_admin_managed():
    """The backend enforces macro uploads itself, so it stays deploy-managed."""
    assert "macroEnabledUploads" not in {f.value for f in ManagedFeatureFlag}
