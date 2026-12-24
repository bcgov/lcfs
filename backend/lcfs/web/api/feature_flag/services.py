from typing import List, Optional

from fastapi import Depends

from lcfs.web.api.feature_flag.repo import FeatureFlagOverrideRepository
from lcfs.web.api.feature_flag.schema import (
    FeatureFlagChange,
    FeatureFlagHistoryEntrySchema,
    FeatureFlagOverrideDetailSchema,
    FeatureFlagOverrideSchema,
    ManagedFeatureFlag,
)
from lcfs.web.core.decorators import service_handler

MANAGED_FLAG_NAMES = {flag.value for flag in ManagedFeatureFlag}

# Most recent changes returned for one flag
FEATURE_FLAG_HISTORY_LIMIT = 50


def _display_name(
    first_name: Optional[str], last_name: Optional[str], username: Optional[str]
) -> Optional[str]:
    """A user's full name, or their username when the profile has none."""
    full_name = " ".join(part for part in (first_name, last_name) if part)
    return full_name or username


def _to_change(enabled: Optional[bool]) -> FeatureFlagChange:
    if enabled is None:
        return FeatureFlagChange.RESET_TO_DEFAULT
    return FeatureFlagChange.TURNED_ON if enabled else FeatureFlagChange.TURNED_OFF


class FeatureFlagService:
    def __init__(self, repo: FeatureFlagOverrideRepository = Depends()):
        self.repo = repo

    @service_handler
    async def get_overrides(self) -> List[FeatureFlagOverrideSchema]:
        """
        Every override stored for this environment. A row for a flag that is
        no longer managed (removed from ManagedFeatureFlag) is not returned,
        so retiring a flag cannot leave a stale value in force.
        """
        overrides = await self.repo.get_all()
        return [
            FeatureFlagOverrideSchema.model_validate(o)
            for o in overrides
            if o.name in MANAGED_FLAG_NAMES
        ]

    @service_handler
    async def get_override_details(self) -> List[FeatureFlagOverrideDetailSchema]:
        """The overrides with who last changed each one and when."""
        rows = await self.repo.get_all_with_names()
        return [
            FeatureFlagOverrideDetailSchema(
                name=override.name,
                enabled=override.enabled,
                changed_by=_display_name(first, last, override.update_user),
                changed_at=override.update_date,
            )
            for override, first, last in rows
            if override.name in MANAGED_FLAG_NAMES
        ]

    @service_handler
    async def set_flag(
        self, flag: ManagedFeatureFlag, enabled: bool
    ) -> FeatureFlagOverrideSchema:
        override = await self.repo.upsert(flag.value, enabled)
        await self.repo.add_change(flag.value, enabled)
        return FeatureFlagOverrideSchema.model_validate(override)

    @service_handler
    async def get_history(
        self, flag: ManagedFeatureFlag
    ) -> List[FeatureFlagHistoryEntrySchema]:
        """The most recent changes to a flag in this environment, newest first."""
        rows = await self.repo.get_history(flag.value, FEATURE_FLAG_HISTORY_LIMIT)
        return [
            FeatureFlagHistoryEntrySchema(
                change=_to_change(change.enabled),
                changed_by=_display_name(first, last, change.create_user),
                changed_at=change.create_date,
            )
            for change, first, last in rows
        ]

    @service_handler
    async def reset_flag(self, flag: ManagedFeatureFlag) -> bool:
        """Removes the override so the deployment configuration applies again."""
        deleted = await self.repo.delete_by_name(flag.value)
        # Resetting a flag that already uses its default changes nothing
        if deleted:
            await self.repo.add_change(flag.value, None)
        return deleted
