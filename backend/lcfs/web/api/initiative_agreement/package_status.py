"""Designated action statuses that follow their package (#5758).

A designated action's status is its package's: Underway once the package is
released, then Completed or Cancelled when it is closed. The services that
move a package call this in the same transaction, so the two never disagree.
"""

from typing import Iterable, Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from lcfs.db.models.initiative_agreement.DesignatedActionHistory import (
    EVENT_STATUS_CHANGE,
    DesignatedActionHistory,
)
from lcfs.db.models.initiative_agreement.DesignatedActionStatus import (
    DesignatedActionStatus,
)
from lcfs.web.api.initiative_agreement.workflow import DA_STATUS_BY_LIFECYCLE


async def move_actions_with_package(
    db: AsyncSession,
    actions: Iterable,
    lifecycle: str,
    user,
    *,
    display_name: Optional[str] = None,
) -> None:
    """Give these designated actions the status of a package entering
    ``lifecycle``, with a history row for each one that changes."""
    status_name = DA_STATUS_BY_LIFECYCLE[lifecycle]
    status = (
        (
            await db.execute(
                select(DesignatedActionStatus).where(
                    DesignatedActionStatus.status == status_name
                )
            )
        )
        .scalars()
        .first()
    )
    if status is None:
        raise HTTPException(
            status_code=500, detail=f"Status '{status_name}' is not configured."
        )
    username = getattr(user, "keycloak_username", None)
    for action in actions:
        if action.current_status_id == status.designated_action_status_id:
            continue
        action.current_status_id = status.designated_action_status_id
        action.current_status = status
        action.update_user = username
        db.add(
            DesignatedActionHistory(
                designated_action_id=action.designated_action_id,
                designated_action_group_uuid=action.group_uuid,
                event=EVENT_STATUS_CHANGE,
                status_id=status.designated_action_status_id,
                user_profile_id=getattr(user, "user_profile_id", None),
                display_name=display_name or None,
                snapshot={"package_status": lifecycle},
            )
        )
    await db.flush()
