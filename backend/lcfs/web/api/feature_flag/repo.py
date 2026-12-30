from typing import Any, Optional, Sequence

from fastapi import Depends
from sqlalchemy import Row, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from lcfs.db.base import get_current_user
from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.feature_flag.FeatureFlagChangeLog import FeatureFlagChangeLog
from lcfs.db.models.feature_flag.FeatureFlagOverride import FeatureFlagOverride
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.web.core.decorators import repo_handler


class FeatureFlagOverrideRepository:
    def __init__(
        self, db: AsyncSession = Depends(get_async_db_session, scope="function")
    ):
        self.db = db

    @repo_handler
    async def get_all(self) -> Sequence[FeatureFlagOverride]:
        result = await self.db.execute(
            select(FeatureFlagOverride).order_by(FeatureFlagOverride.name)
        )
        return result.scalars().all()

    @repo_handler
    async def get_all_with_names(self) -> Sequence[Row[Any]]:
        """
        Every override with the first and last name of whoever last changed
        it (None when the user is unknown, e.g. a database script).
        """
        result = await self.db.execute(
            select(FeatureFlagOverride, UserProfile.first_name, UserProfile.last_name)
            .outerjoin(
                UserProfile,
                UserProfile.keycloak_username == FeatureFlagOverride.update_user,
            )
            .order_by(FeatureFlagOverride.name)
        )
        return result.all()

    @repo_handler
    async def upsert(self, name: str, enabled: bool) -> FeatureFlagOverride:
        """
        Creates or updates the override in one statement, so two admins
        saving the same flag at once cannot collide on the unique name.
        """
        insert_stmt = insert(FeatureFlagOverride).values(name=name, enabled=enabled)
        upsert_stmt = insert_stmt.on_conflict_do_update(
            index_elements=[FeatureFlagOverride.name],
            # ON CONFLICT bypasses the ORM's onupdate hooks; set them here
            set_={
                "enabled": insert_stmt.excluded.enabled,
                "update_user": get_current_user(),
                "update_date": func.now(),
            },
        ).returning(FeatureFlagOverride)
        result = await self.db.execute(
            upsert_stmt, execution_options={"populate_existing": True}
        )
        return result.scalar_one()

    @repo_handler
    async def add_change(self, name: str, enabled: Optional[bool]) -> None:
        """Records a change to a flag; enabled is None for a reset."""
        self.db.add(FeatureFlagChangeLog(name=name, enabled=enabled))
        await self.db.flush()

    @repo_handler
    async def get_history(self, name: str, limit: int) -> Sequence[Row[Any]]:
        """
        A flag's recorded changes, newest first, each with the first and last
        name of the user who made it.
        """
        result = await self.db.execute(
            select(FeatureFlagChangeLog, UserProfile.first_name, UserProfile.last_name)
            .outerjoin(
                UserProfile,
                UserProfile.keycloak_username == FeatureFlagChangeLog.create_user,
            )
            .where(FeatureFlagChangeLog.name == name)
            .order_by(
                FeatureFlagChangeLog.create_date.desc(),
                FeatureFlagChangeLog.feature_flag_change_log_id.desc(),
            )
            .limit(limit)
        )
        return result.all()

    @repo_handler
    async def delete_by_name(self, name: str) -> bool:
        """Returns True if an override was found and deleted."""
        result = await self.db.execute(
            delete(FeatureFlagOverride).where(FeatureFlagOverride.name == name)
        )
        return result.rowcount > 0
