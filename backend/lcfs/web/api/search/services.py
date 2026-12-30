from typing import Optional, cast

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.role_domains import (
    CI_APPLICATION_ACCESS_ROLES,
    COMPLIANCE_REPORT_ACCESS_ROLES,
    FUEL_CODE_ACCESS_ROLES,
    IDIR_GENERAL_ACCESS_ROLES,
    LEGACY_AWARD_READ_ACCESS_ROLES,
    TRANSACTION_ACCESS_ROLES,
    TRANSFER_READ_ACCESS_ROLES,
)
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.web.api.role.schema import user_has_roles
from lcfs.web.api.search.entities import SEARCH_ENTITIES
from lcfs.web.api.search.entities.base import SearchContext
from lcfs.web.api.search.query import parse_query
from lcfs.web.api.search.schema import SearchGroup, SearchResponse

SEARCH_ENTITY_ACCESS_ROLES = {
    "organization": IDIR_GENERAL_ACCESS_ROLES,
    "report": COMPLIANCE_REPORT_ACCESS_ROLES + (RoleEnum.SIGNING_AUTHORITY,),
    "transfer": TRANSFER_READ_ACCESS_ROLES,
    "fuel_code": FUEL_CODE_ACCESS_ROLES,
    "ci_application": CI_APPLICATION_ACCESS_ROLES,
    "initiative_agreement": LEGACY_AWARD_READ_ACCESS_ROLES,
    "admin_adjustment": TRANSACTION_ACCESS_ROLES,
    "user": IDIR_GENERAL_ACCESS_ROLES + (RoleEnum.SUPPLIER,),
}


class SearchService:
    """Parse one query and collect results from registered entity searches."""

    def __init__(
        self, db: AsyncSession = Depends(get_async_db_session, scope="function")
    ):
        self.db = db

    async def search(self, raw_query: str, user: UserProfile) -> SearchResponse:
        """Search every applicable entity in stable display order."""
        query = parse_query(raw_query)
        if query.is_empty:
            return SearchResponse(query=raw_query, groups=[], total=0)

        idir_roles = IDIR_GENERAL_ACCESS_ROLES + (
            RoleEnum.IA_ANALYST,
            RoleEnum.IA_MANAGER,
        )
        government_user = any(role in user.role_names for role in idir_roles)
        has_other_fuel_code_role = any(
            role in user.role_names
            for role in FUEL_CODE_ACCESS_ROLES
            if role != RoleEnum.CI_APPLICANT
        )
        context = SearchContext(
            query=query,
            organization_id=(
                None if government_user else cast(Optional[int], user.organization_id)
            ),
            is_government=government_user,
            is_analyst=user_has_roles(user, [RoleEnum.ANALYST]),
            can_search_idir_users=any(
                role in user.role_names
                for role in (RoleEnum.ADMINISTRATOR, RoleEnum.SYSTEM_ADMIN)
            ),
            is_ci_applicant=(
                not government_user
                and RoleEnum.CI_APPLICANT in user.role_names
                and not has_other_fuel_code_role
            ),
        )
        groups = await self._search_entities(context, user.role_names)
        return SearchResponse(
            query=raw_query,
            groups=groups,
            total=sum(len(group.items) for group in groups),
            applied_filters=query.applied_filters,
        )

    async def _search_entities(
        self, context: SearchContext, user_roles: list[RoleEnum]
    ) -> list[SearchGroup]:
        """Execute the registry sequentially on this request's DB session."""
        groups = []
        for entity in SEARCH_ENTITIES:
            allowed_roles = SEARCH_ENTITY_ACCESS_ROLES.get(entity.entity_type, ())
            if not any(role in user_roles for role in allowed_roles):
                continue
            items = await entity.execute(self.db, context)
            if items:
                groups.append(
                    SearchGroup(
                        entity_type=entity.entity_type,
                        label=entity.label,
                        items=items,
                    )
                )
        return groups
