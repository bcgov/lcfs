from typing import List, Optional
import hashlib
import re

import structlog
from fastapi import Depends, HTTPException
from sqlalchemy import (
    and_,
    select,
    asc,
    desc,
    union_all,
    literal_column,
    func,
    cast,
    String,
    text,
    case,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.admin_adjustment.AdminAdjustmentHistory import (
    AdminAdjustmentHistory,
)
from lcfs.db.models.admin_adjustment.AdminAdjustmentStatus import AdminAdjustmentStatus
from lcfs.db.models.compliance.ComplianceReportHistory import ComplianceReportHistory
from lcfs.db.models.compliance.ComplianceReportStatus import ComplianceReportStatus
from lcfs.db.models.compliance.ComplianceReport import ComplianceReport
from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
from lcfs.db.models.initiative_agreement.InitiativeAgreementHistory import (
    InitiativeAgreementHistory,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreementStatus import (
    InitiativeAgreementStatus,
)
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.organization.OrganizationAvailableRole import (
    OrganizationAvailableRole,
)
from lcfs.db.models.transfer.TransferHistory import TransferHistory
from lcfs.db.models.transfer.TransferStatus import TransferStatus
from lcfs.db.models.user import UserLoginHistory
from lcfs.db.models.user.Role import Role, RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.db.models.user.UserRole import UserRole
from lcfs.db.models.notification.NotificationChannelSubscription import (
    NotificationChannelSubscription,
)
from lcfs.web.api.base import (
    PaginationRequestSchema,
    PaginatedQueryBuilder,
    apply_filter_conditions,
    get_field_for_filter,
)
from lcfs.web.api.user.schema import (
    UserCreateSchema,
    UserBaseSchema,
    UserLoginHistorySchema,
)
from lcfs.db.seeders.user_seed_data import get_seed_usernames
from lcfs.web.core.decorators import repo_handler

logger = structlog.get_logger(__name__)
ORG_BOUND_TEST_USER_RE = re.compile(r"^(lcfs|tfs)\d+$", re.IGNORECASE)
USER_LIST_FILTER_FIELDS = {
    "first_name",
    "role",
    "email",
    "phone",
    "is_active",
    "organization_id",
}


class UserRepository:
    EXCLUDED_USER_ACTIVITY_STATUSES = ["Draft"]

    def __init__(
        self, db: AsyncSession = Depends(get_async_db_session, scope="function")
    ):
        self.db = db

    @staticmethod
    def is_test_user(user: UserProfile) -> bool:
        username = getattr(user, "keycloak_username", "") or ""
        return bool(ORG_BOUND_TEST_USER_RE.match(username))

    def apply_filters(self, pagination, conditions, full_name):
        def _role_filter(filter_model):
            return Role.name.in_(
                [RoleEnum(role.strip()) for role in filter_model.filter.split(",")]
            )

        def _is_active_filter(filter_model):
            is_active = filter_model.filter == "Active"
            field = get_field_for_filter(UserProfile, "is_active")
            return apply_filter_conditions(
                field,
                is_active,
                "true" if is_active else "false",
                filter_model.filter_type,
            )

        def _first_name_filter(filter_model):
            return full_name.ilike(f"%{filter_model.filter}%")

        builder = PaginatedQueryBuilder(
            UserProfile,
            custom_filters={
                "role": _role_filter,
                "is_active": _is_active_filter,
                "first_name": _first_name_filter,
            },
            allowed_fields=USER_LIST_FILTER_FIELDS,
        )
        conditions.extend(builder.build_conditions(pagination.filters))
        return any(f.field == "role" for f in pagination.filters)

    async def find_user_role(self, role_name):
        role_result = await self.db.execute(select(Role).filter(Role.name == role_name))
        role = role_result.scalar_one_or_none()
        if role:
            db_user_role = UserRole(role=role)
            return db_user_role
        return None

    @repo_handler
    async def get_organization_available_roles(self, organization_id: int) -> set:
        """
        Roles the organization has been granted for assignment to its BCeID
        users (#4565), as RoleEnum members.
        """
        result = await self.db.execute(
            select(Role.name)
            .join(
                OrganizationAvailableRole,
                OrganizationAvailableRole.role_id == Role.role_id,
            )
            .where(OrganizationAvailableRole.organization_id == organization_id)
        )
        return set(result.scalars().all())

    async def update_idir_roles(self, user, new_roles, existing_roles_set):
        COMPLIANCE_DIR_GROUP = {
            RoleEnum.ANALYST,
            RoleEnum.COMPLIANCE_MANAGER,
            RoleEnum.DIRECTOR,
        }

        IA_GROUP = {RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER}

        new_roles_set = set(new_roles)

        for new_role in new_roles:
            if new_role in COMPLIANCE_DIR_GROUP:
                if new_role not in existing_roles_set:
                    # Enforce mutual exclusivity within the compliance/director group
                    user.user_roles = [
                        ur
                        for ur in user.user_roles
                        if ur.role.name not in COMPLIANCE_DIR_GROUP
                    ]
                    user.user_roles.append(await self.find_user_role(new_role))
            elif new_role in IA_GROUP:
                if new_role not in existing_roles_set:
                    # Enforce mutual exclusivity within the IA group
                    user.user_roles = [
                        ur for ur in user.user_roles if ur.role.name not in IA_GROUP
                    ]
                    user.user_roles.append(await self.find_user_role(new_role))
            elif new_role in {RoleEnum.ADMINISTRATOR, RoleEnum.SYSTEM_ADMIN}:
                if new_role not in existing_roles_set:
                    user.user_roles.append(await self.find_user_role(new_role))
            elif (
                new_role == RoleEnum.GOVERNMENT
                and RoleEnum.GOVERNMENT not in existing_roles_set
            ):
                user.user_roles.append(await self.find_user_role(new_role))

        # Remove compliance/director role if none is in new_roles
        if not new_roles_set.intersection(COMPLIANCE_DIR_GROUP):
            user.user_roles = [
                ur
                for ur in user.user_roles
                if ur.role.name not in COMPLIANCE_DIR_GROUP
            ]

        # Remove IA roles if none is requested OR if Director was assigned
        # (Director cannot be combined with IA roles)
        if not new_roles_set.intersection(IA_GROUP) or RoleEnum.DIRECTOR in new_roles_set:
            user.user_roles = [
                ur for ur in user.user_roles if ur.role.name not in IA_GROUP
            ]

        # Remove ADMINISTRATOR if not in new_roles
        if (
            RoleEnum.ADMINISTRATOR not in new_roles_set
            and RoleEnum.ADMINISTRATOR in existing_roles_set
        ):
            user.user_roles = [
                ur
                for ur in user.user_roles
                if ur.role.name != RoleEnum.ADMINISTRATOR
            ]

        # Remove SYSTEM_ADMIN if not in new_roles
        if (
            RoleEnum.SYSTEM_ADMIN not in new_roles_set
            and RoleEnum.SYSTEM_ADMIN in existing_roles_set
        ):
            user.user_roles = [
                ur
                for ur in user.user_roles
                if ur.role.name != RoleEnum.SYSTEM_ADMIN
            ]

    async def update_bceid_roles(self, user, new_roles, existing_roles_set):
        for new_role in new_roles:
            if (
                new_role == RoleEnum.READ_ONLY
                and RoleEnum.READ_ONLY not in existing_roles_set
            ):
                # Read-only is mutually exclusive with all other BCeID roles
                roles_to_keep = [
                    user_role
                    for user_role in user.user_roles
                    if user_role.role.name == RoleEnum.SUPPLIER
                ]
                user.user_roles = roles_to_keep
                user.user_roles.append(await self.find_user_role(new_role))
            elif (
                new_role == RoleEnum.SUPPLIER
                and RoleEnum.SUPPLIER not in existing_roles_set
            ):
                user.user_roles.append(await self.find_user_role(new_role))
            elif new_role in {
                RoleEnum.COMPLIANCE_REPORTING,
                RoleEnum.MANAGE_USERS,
                RoleEnum.TRANSFER,
                RoleEnum.SIGNING_AUTHORITY,
                RoleEnum.CI_APPLICANT,
                RoleEnum.IA_PROPONENT,
                RoleEnum.IA_SIGNER,
                RoleEnum.LCJFIP_APPLICANT,
                RoleEnum.LCJFIP_ADMINISTRATOR,
            }:
                if new_role not in existing_roles_set:
                    user.user_roles.append(await self.find_user_role(new_role))
        user_roles_to_keep = [user_role for user_role in user.user_roles]
        for user_role in user.user_roles:
            if (
                user_role.role.name
                in {
                    RoleEnum.COMPLIANCE_REPORTING,
                    RoleEnum.MANAGE_USERS,
                    RoleEnum.TRANSFER,
                    RoleEnum.SIGNING_AUTHORITY,
                    RoleEnum.READ_ONLY,
                    RoleEnum.CI_APPLICANT,
                    RoleEnum.IA_PROPONENT,
                    RoleEnum.IA_SIGNER,
                    RoleEnum.LCJFIP_APPLICANT,
                    RoleEnum.LCJFIP_ADMINISTRATOR,
                }
                and user_role.role.name not in new_roles
            ):
                user_roles_to_keep.remove(user_role)
        user.user_roles = user_roles_to_keep

    @repo_handler
    async def get_users_paginated(
        self,
        pagination: PaginationRequestSchema,
    ) -> tuple[list[UserBaseSchema], int]:
        """
        Queries users from the database with optional filters for username, surname,
        organization, and active status. Supports pagination and sorting.

        Args:
            username (Optional[str]): Filter for users with a username similar to the provided value.
            organization (Optional[str]): Filter for users belonging to a specific organization.
            surname (Optional[str]): Filter for users with a surname similar to the provided value.
            include_inactive (bool): Whether to include inactive users in the results.
            pagination (dict): Pagination and sorting parameters.

        Returns:
            List[UserBaseSchema]: A list of user profiles matching the query.
        """
        # Build the base query statement
        conditions = []
        role_filter_present = False
        full_name = func.concat_ws(" ", UserProfile.first_name, UserProfile.last_name)

        if pagination.filters and len(pagination.filters) > 0:
            try:
                role_filter_present = self.apply_filters(
                    pagination, conditions, full_name
                )
            except HTTPException:
                raise
            except Exception as e:
                raise ValueError(f"Invalid filter provided: {pagination.filters}.")

        # Apply pagination and sorting parameters
        offset = 0 if (pagination.page < 1) else (pagination.page - 1) * pagination.size
        limit = pagination.size
        # get distinct profile ids from UserProfile
        unique_ids_query = select(
            UserProfile,
            full_name,
        ).where(and_(*conditions))
        if role_filter_present:
            unique_ids_query = unique_ids_query.join(
                UserRole, UserProfile.user_profile_id == UserRole.user_profile_id
            ).join(Role, UserRole.role_id == Role.role_id)

        # Applying pagination, sorting, and filters to the query
        query = (
            select(UserProfile)
            .join(
                UserRole,
                UserProfile.user_profile_id == UserRole.user_profile_id,
                isouter=True,
            )
            .join(Role, UserRole.role_id == Role.role_id, isouter=True)
            .options(
                joinedload(UserProfile.organization),
                joinedload(UserProfile.user_roles).options(joinedload(UserRole.role)),
            )
        )

        query_result = (
            (await self.db.execute(unique_ids_query)).unique().scalars().all()
        )
        total_count = len(query_result)
        # Sort the query results
        sort_columns = {
            "first_name": UserProfile.first_name,
            "email": UserProfile.email,
            "phone": UserProfile.phone,
            "is_active": UserProfile.is_active,
            "organization_id": UserProfile.organization_id,
            "role": Role.name,
        }
        for order in pagination.sort_orders:
            sort_column = sort_columns.get(order.field)
            if sort_column is None:
                continue
            sort_method = asc if order.direction == "asc" else desc
            unique_ids_query = unique_ids_query.order_by(sort_method(sort_column))
            query = query.order_by(sort_method(sort_column))
        unique_ids = (
            (await self.db.execute(unique_ids_query.offset(offset).limit(limit)))
            .unique()
            .scalars()
            .all()
        )

        profile_id_list = [user.user_profile_id for user in unique_ids]
        if limit <= 0:
            query = query.where(*conditions)
        else:
            query = query.where(
                and_(UserProfile.user_profile_id.in_(profile_id_list), *conditions)
            )
        # Execute the query
        user_results = await self.db.execute(query)
        results = user_results.scalars().unique().all()

        # Convert the results to UserBaseSchema schemas
        return [UserBaseSchema.model_validate(user) for user in results], total_count

    @repo_handler
    async def get_user_by_id(self, user_id: int) -> UserProfile:
        query = (
            select(UserProfile)
            .options(
                joinedload(UserProfile.organization),
                joinedload(UserProfile.user_roles).options(joinedload(UserRole.role)),
            )
            .where(UserProfile.user_profile_id == user_id)
        )

        # Execute the query
        user_result = await self.db.execute(query)
        return user_result.unique().scalar_one_or_none() if user_result else None

    @repo_handler
    async def get_user_by_username(self, username: str) -> UserProfile:
        query = (
            select(UserProfile)
            .options(
                joinedload(UserProfile.organization),
                joinedload(UserProfile.user_roles).options(joinedload(UserRole.role)),
            )
            .where(UserProfile.keycloak_username == username)
        )

        # Execute the query
        user_result = await self.db.execute(query)
        return user_result.unique().scalar_one_or_none() if user_result else None

    @repo_handler
    async def get_seeded_test_users(self, seed_env: str) -> list[UserBaseSchema]:
        usernames = get_seed_usernames(seed_env)
        if not usernames:
            return []

        query = (
            select(UserProfile)
            .join(
                UserRole,
                UserProfile.user_profile_id == UserRole.user_profile_id,
                isouter=True,
            )
            .join(Role, UserRole.role_id == Role.role_id, isouter=True)
            .options(
                joinedload(UserProfile.organization),
                joinedload(UserProfile.user_roles).options(joinedload(UserRole.role)),
            )
            .where(UserProfile.keycloak_username.in_(usernames))
            .order_by(asc(UserProfile.first_name), asc(UserProfile.last_name))
        )

        results = (await self.db.execute(query)).scalars().unique().all()
        return [UserBaseSchema.model_validate(user) for user in results]

    @repo_handler
    async def resolve_org_name(self, organization_name: str, salt_phrase: str) -> dict:
        input_name = (organization_name or "").strip()
        if not input_name:
            return {
                "resolved": False,
                "input_name": input_name,
                "message": "Organization name is required.",
            }

        table_exists = await self.db.execute(
            text("SELECT to_regclass('public.anonymizer_original_values')")
        )
        if table_exists.scalar_one_or_none() is None:
            return {
                "resolved": False,
                "input_name": input_name,
                "message": "No anonymizer backup table found.",
            }

        # Masked -> Original (expects suffix ... #<10-hex>)
        masked_row = (
            (
                await self.db.execute(
                    text(
                        """
                    SELECT
                        o.organization_id,
                        o.name AS masked_name,
                        a.original_value AS original_name
                    FROM organization o
                    JOIN anonymizer_original_values a
                      ON a.table_name = 'organization'
                     AND a.column_name = 'name'
                     AND a.record_id = o.organization_id
                    WHERE o.name = :input_name
                    LIMIT 1
                    """
                    ),
                    {"input_name": input_name},
                )
            )
            .mappings()
            .first()
        )

        if masked_row:
            suffix_match = re.search(
                r"\s#([a-f0-9]{10})$", masked_row["masked_name"] or ""
            )
            if suffix_match:
                expected_hash = hashlib.md5(
                    f"{(masked_row['original_name'] or '').lower()}:{salt_phrase}:{masked_row['organization_id']}".encode(
                        "utf-8"
                    )
                ).hexdigest()[:10]
                if suffix_match.group(1) == expected_hash:
                    return {
                        "resolved": True,
                        "organization_id": masked_row["organization_id"],
                        "input_name": input_name,
                        "masked_name": masked_row["masked_name"],
                        "original_name": masked_row["original_name"],
                        "direction": "masked_to_original",
                        "message": "Resolved masked organization name to original.",
                    }
            return {
                "resolved": False,
                "organization_id": masked_row["organization_id"],
                "input_name": input_name,
                "masked_name": masked_row["masked_name"],
                "message": "Salt phrase did not match this masked organization name.",
            }

        # Original -> Masked
        original_row = (
            (
                await self.db.execute(
                    text(
                        """
                    SELECT
                        o.organization_id,
                        o.name AS masked_name,
                        a.original_value AS original_name
                    FROM anonymizer_original_values a
                    JOIN organization o
                      ON o.organization_id = a.record_id
                    WHERE a.table_name = 'organization'
                      AND a.column_name = 'name'
                      AND a.original_value = :input_name
                    LIMIT 1
                    """
                    ),
                    {"input_name": input_name},
                )
            )
            .mappings()
            .first()
        )

        if not original_row:
            return {
                "resolved": False,
                "input_name": input_name,
                "message": "Organization name not found in anonymizer mapping.",
            }

        suffix_match = re.search(
            r"\s#([a-f0-9]{10})$", original_row["masked_name"] or ""
        )
        expected_hash = hashlib.md5(
            f"{(original_row['original_name'] or '').lower()}:{salt_phrase}:{original_row['organization_id']}".encode(
                "utf-8"
            )
        ).hexdigest()[:10]
        if not suffix_match or suffix_match.group(1) != expected_hash:
            return {
                "resolved": False,
                "organization_id": original_row["organization_id"],
                "input_name": input_name,
                "original_name": original_row["original_name"],
                "message": "Salt phrase did not match this original organization name.",
            }

        return {
            "resolved": True,
            "organization_id": original_row["organization_id"],
            "input_name": input_name,
            "masked_name": original_row["masked_name"],
            "original_name": original_row["original_name"],
            "direction": "original_to_masked",
            "message": "Resolved original organization name to masked.",
        }

    @repo_handler
    async def create_user(
        self, user_create: UserCreateSchema, user_id: int = None
    ) -> UserProfile:
        db_user_profile = UserProfile(**user_create.model_dump(exclude={"roles"}))
        user_data = user_create.model_dump()
        roles = user_data.pop("roles", {})

        # For IDIR users (no organization), ensure email field matches keycloak_email
        # This is critical for notification delivery
        if not db_user_profile.organization_id:
            if (
                not db_user_profile.email
                or db_user_profile.email != db_user_profile.keycloak_email
            ):
                db_user_profile.email = db_user_profile.keycloak_email

        # Find the RoleEnum member corresponding to each role
        role_enum_members = [
            role_enum for role_enum in RoleEnum if role_enum.value.lower() in roles
        ]

        # no_autoflush: the profile (and its pending UserRole links) is not in
        # the session yet, so an autoflush from these lookup queries would
        # trip the "Object not in session" warning.
        with self.db.no_autoflush:
            if db_user_profile.is_active:
                for role_name in role_enum_members:
                    role_result = await self.db.execute(
                        select(Role).filter(Role.name == role_name)
                    )
                    role = role_result.scalar_one_or_none()
                    if role:
                        db_user_role = UserRole(role=role)
                        db_user_profile.user_roles.append(db_user_role)
            if db_user_profile.organization_id:
                org_result = await self.db.execute(
                    select(Organization).filter(
                        Organization.organization_id == db_user_profile.organization_id
                    )
                )
                org = org_result.scalar_one_or_none()
                db_user_profile.organization = org
        self.db.add(db_user_profile)
        await self.db.flush()
        return db_user_profile

    @repo_handler
    async def update_user(
        self, user: UserProfile, user_update: UserCreateSchema
    ) -> None:
        """
        Update an existing UserProfile with new data.
        """

        # Extract incoming data from the Pydantic schema
        user_data = user_update.model_dump()
        new_roles = user_data.pop("roles", {})

        # Update basic fields directly
        user.email = user_update.email
        user.title = user_update.title
        user.first_name = user_update.first_name
        user.last_name = user_update.last_name
        user.is_active = user_update.is_active
        if self.is_test_user(user):
            user.organization_id = user_update.organization_id
        user.keycloak_email = user_update.keycloak_email
        user.keycloak_username = user_update.keycloak_username
        user.phone = user_update.phone
        user.mobile_phone = user_update.mobile_phone

        # For IDIR users (no organization), ensure email field matches keycloak_email
        # This is critical for notification delivery
        if not user.organization_id:
            if not user.email or user.email != user.keycloak_email:
                user.email = user.keycloak_email

        roles_lower = {r.lower() for r in new_roles}
        new_role_enums = [
            role_enum
            for role_enum in RoleEnum
            if role_enum.value.lower() in roles_lower
        ]

        # Create a set for faster membership checks
        existing_roles_set = set(user.role_names)

        if user.organization:
            # BCEID logic
            await self.update_bceid_roles(user, new_role_enums, existing_roles_set)
        else:
            # IDIR logic
            await self.update_idir_roles(user, new_role_enums, existing_roles_set)

        # Add the updated user to the session
        self.db.add(user)
        return user

    @repo_handler
    async def delete_user(self, user: UserProfile) -> None:
        await self.db.delete(user)
        logger.info("Deleted user", user_profile_id=user.user_profile_id)
        return None

    @repo_handler
    async def get_full_name(self, username: str) -> str:
        """
        Fetches the full name of a user based on their username.

        Args:
            username (str): Username of the user whose full name is to be fetched.

        Returns:
            str: The full name of the user.
        """
        full_name_result = await self.db.execute(
            select(
                (UserProfile.first_name + " " + UserProfile.last_name).label(
                    "full_name"
                )
            ).where(UserProfile.keycloak_username == username)
        )
        return full_name_result.scalars().first()

    def _build_activity_queries(self, user_id: int = None):
        """
        Builds the activity queries for user-specific or all-user activity logs.

        Args:
            user_id (Optional[int]): If provided, filters activities for a specific user.

        Returns:
            Tuple: Combined query for user activities, list of relevant conditions.
        """

        # Note: If we encounter performance issues in the future,
        # consider replacing the current UNION ALL with a materialized view to pre-compute the union of activity logs.
        # We also need to add indexes on create_date and other sorting columns to improve performance across the system.

        # TransferHistory Query
        transfer_query = (
            select(
                cast(TransferHistory.transfer_id, String).label("transaction_id"),
                cast(TransferStatus.status, String).label("action_taken"),
                literal_column("'Transfer'").label("transaction_type"),
                TransferHistory.create_date.label("create_date"),
                TransferHistory.user_profile_id.label("user_id"),
                literal_column("NULL").label("compliance_period"),
            )
            .select_from(TransferHistory)
            .join(
                TransferStatus,
                TransferHistory.transfer_status_id == TransferStatus.transfer_status_id,
            )
            .where(
                cast(TransferStatus.status, String).notin_(
                    self.EXCLUDED_USER_ACTIVITY_STATUSES
                )
            )
        )

        # InitiativeAgreementHistory Query
        initiative_query = (
            select(
                cast(InitiativeAgreementHistory.initiative_agreement_id, String).label(
                    "transaction_id"
                ),
                cast(InitiativeAgreementStatus.status, String).label("action_taken"),
                literal_column("'InitiativeAgreement'").label("transaction_type"),
                InitiativeAgreementHistory.create_date.label("create_date"),
                InitiativeAgreementHistory.user_profile_id.label("user_id"),
                literal_column("NULL").label("compliance_period"),
            )
            .select_from(InitiativeAgreementHistory)
            .join(
                InitiativeAgreementStatus,
                InitiativeAgreementHistory.initiative_agreement_status_id
                == InitiativeAgreementStatus.initiative_agreement_status_id,
            )
            .where(
                cast(InitiativeAgreementStatus.status, String).notin_(
                    self.EXCLUDED_USER_ACTIVITY_STATUSES
                )
            )
        )

        # AdminAdjustmentHistory Query
        admin_adjustment_query = (
            select(
                cast(AdminAdjustmentHistory.admin_adjustment_id, String).label(
                    "transaction_id"
                ),
                cast(AdminAdjustmentStatus.status, String).label("action_taken"),
                literal_column("'AdminAdjustment'").label("transaction_type"),
                AdminAdjustmentHistory.create_date.label("create_date"),
                AdminAdjustmentHistory.user_profile_id.label("user_id"),
                literal_column("NULL").label("compliance_period"),
            )
            .select_from(AdminAdjustmentHistory)
            .join(
                AdminAdjustmentStatus,
                AdminAdjustmentHistory.admin_adjustment_status_id
                == AdminAdjustmentStatus.admin_adjustment_status_id,
            )
            .where(
                cast(AdminAdjustmentStatus.status, String).notin_(
                    self.EXCLUDED_USER_ACTIVITY_STATUSES
                )
            )
        )

        # ComplianceReportHistory Query
        compliance_report_query = (
            select(
                cast(ComplianceReportHistory.compliance_report_id, String).label(
                    "transaction_id"
                ),
                func.replace(
                    cast(ComplianceReportStatus.status, String), "_", " "
                ).label("action_taken"),
                literal_column("'ComplianceReport'").label("transaction_type"),
                ComplianceReportHistory.create_date.label("create_date"),
                ComplianceReportHistory.user_profile_id.label("user_id"),
                CompliancePeriod.description.label("compliance_period"),
            )
            .select_from(ComplianceReportHistory)
            .join(
                ComplianceReport,
                ComplianceReportHistory.compliance_report_id
                == ComplianceReport.compliance_report_id,
            )
            .join(
                CompliancePeriod,
                ComplianceReport.compliance_period_id
                == CompliancePeriod.compliance_period_id,
            )
            .join(
                ComplianceReportStatus,
                ComplianceReportHistory.status_id
                == ComplianceReportStatus.compliance_report_status_id,
            )
            .where(
                cast(ComplianceReportStatus.status, String).notin_(
                    self.EXCLUDED_USER_ACTIVITY_STATUSES
                )
            )
        )

        # Combine all queries using union_all
        combined_query = union_all(
            transfer_query,
            initiative_query,
            admin_adjustment_query,
            compliance_report_query,
        ).alias("activities")

        # If a specific user_id is provided, filter by that user_id
        conditions = []
        if user_id is not None:
            conditions.append(combined_query.c.user_id == user_id)

        return combined_query, conditions

    async def _get_paginated_user_activities(
        self, combined_query, conditions, pagination
    ):
        """
        Handles pagination, filtering, and sorting for user activities.

        Args:
            combined_query: The SQLAlchemy query for activities.
            conditions: List of conditions to apply to the query.
            pagination: PaginationRequestSchema for pagination and filtering.

        Returns:
            Tuple: List of activities and total count.
        """
        # Resolve the actor once after applying any per-user scope. This gives
        # the all-user feed a filterable name/username without changing the
        # activity rows' user_profile_id semantics.
        user_scope_conditions = conditions
        scoped_activities = (
            select(combined_query)
            .where(and_(*user_scope_conditions))
            .subquery("scoped_activities")
        )
        actor_name = func.nullif(
            func.trim(
                func.concat_ws(
                    " ", UserProfile.first_name, UserProfile.last_name
                )
            ),
            "",
        )
        actor_username = func.nullif(UserProfile.keycloak_username, "")
        user_label = case(
            (
                and_(actor_name.is_not(None), actor_username.is_not(None)),
                func.concat(actor_name, " (", actor_username, ")"),
            ),
            (actor_name.is_not(None), actor_name),
            else_=func.coalesce(actor_username, "Unknown user"),
        )
        activities_with_user = (
            select(*scoped_activities.c, user_label.label("user"))
            .select_from(
                scoped_activities.outerjoin(
                    UserProfile,
                    scoped_activities.c.user_id == UserProfile.user_profile_id,
                )
            )
            .subquery("activities_with_user")
        )

        # Only columns on the activity response query are filterable; the
        # builder ignores (and logs) anything else.
        displayed_transaction_id = case(
            (activities_with_user.c.transaction_type == "Transfer", "CT"),
            (activities_with_user.c.transaction_type == "AdminAdjustment", "AA"),
            (activities_with_user.c.transaction_type == "InitiativeAgreement", "IA"),
            (activities_with_user.c.transaction_type == "ComplianceReport", "CR"),
            else_="",
        ) + cast(activities_with_user.c.transaction_id, String)

        def _transaction_id_filter(filter_model):
            filter_value = (
                filter_model.values
                if filter_model.filter_type == "set"
                and filter_model.values is not None
                else filter_model.filter
            )
            return apply_filter_conditions(
                displayed_transaction_id,
                filter_value,
                filter_model.type,
                filter_model.filter_type,
            )

        builder = PaginatedQueryBuilder(
            activities_with_user.c,
            custom_sorts={"transaction_id": displayed_transaction_id},
            custom_filters={"transaction_id": _transaction_id_filter},
        )
        filter_conditions = builder.build_conditions(pagination.filters)

        final_query = builder.apply_sorting(
            select(activities_with_user).where(and_(*filter_conditions)),
            pagination.sort_orders,
            default_field="create_date",
        )
        final_query = final_query.offset((pagination.page - 1) * pagination.size).limit(
            pagination.size
        )

        # Execute the query
        result = await self.db.execute(final_query)
        activities = result.fetchall()

        # Get total count for pagination
        count_query = (
            select(func.count())
            .select_from(activities_with_user)
            .where(and_(*filter_conditions))
        )
        total_count_result = await self.db.execute(count_query)
        total_count = total_count_result.scalar()

        return activities, total_count

    @repo_handler
    async def get_user_activities_paginated(
        self, user_id: int, pagination: PaginationRequestSchema
    ) -> List[dict]:
        """
        Fetches major activities for a specific user with pagination and filters,
        excluding specified statuses.
        """
        combined_query, conditions = self._build_activity_queries(user_id=user_id)
        return await self._get_paginated_user_activities(
            combined_query, conditions, pagination
        )

    @repo_handler
    async def get_all_user_activities_paginated(
        self, pagination: PaginationRequestSchema
    ) -> List[dict]:
        """
        Fetches major activities for all users with pagination and filters,
        excluding specified statuses.
        """
        combined_query, conditions = self._build_activity_queries()
        return await self._get_paginated_user_activities(
            combined_query, conditions, pagination
        )

    def _apply_login_history_filters(self, query, pagination):
        """
        Applies filters and sorting orders to the login history query based on the pagination parameters.

        Args:
            query: The SQLAlchemy query for login history.
            conditions: List of conditions to apply to the query.
            pagination: PaginationRequestSchema for pagination and filtering.

        Returns:
            Tuple: The modified query and conditions.
        """

        def _is_login_successful_filter(filter_model):
            field = get_field_for_filter(UserLoginHistory, "is_login_successful")
            filter_option = "true" if filter_model.filter == "Success" else "false"
            return apply_filter_conditions(
                field, filter_model.filter, filter_option, filter_model.filter_type
            )

        builder = PaginatedQueryBuilder(
            UserLoginHistory,
            custom_filters={"is_login_successful": _is_login_successful_filter},
        )
        conditions = builder.build_conditions(pagination.filters)

        query = query.where(and_(*conditions))
        return builder.apply_sorting(
            query, pagination.sort_orders, default_field="create_date"
        )

    @repo_handler
    async def get_all_user_login_history_paginated(
        self, pagination: PaginationRequestSchema
    ) -> List[UserLoginHistorySchema]:
        """
        Fetches major activities for all users with pagination and filters,
        excluding specified statuses.
        """
        query = self._apply_login_history_filters(select(UserLoginHistory), pagination)
        total_count = len((await self.db.execute(query)).scalars().unique().all())
        offset = 0 if (pagination.page < 1) else (pagination.page - 1) * pagination.size
        limit = pagination.size
        result = (
            (await self.db.execute(query.offset(offset).limit(limit)))
            .scalars()
            .unique()
            .all()
        )
        return [
            UserLoginHistorySchema.model_validate(history) for history in result
        ], total_count

    @repo_handler
    async def create_login_history(
        self,
        user: UserProfile,
        bceid_business_guid: Optional[str] = None,
        bceid_business_name: Optional[str] = None,
        login_note: Optional[str] = None,
    ):
        """
        Creates a user login history entry asynchronously.

        The BCeID business claims come from the login token, already
        normalized by the authentication backend. They are None for IDIR.
        login_note is the BCeID business check's note for an allowed login
        (report mode, or an organization without a business GUID).
        """
        login_history = UserLoginHistory(
            keycloak_email=user.keycloak_email if user.keycloak_email else user.email,
            external_username=user.keycloak_username,
            keycloak_user_id=user.keycloak_user_id,
            is_login_successful=True,
            login_error_message=login_note,
            bceid_business_guid=bceid_business_guid,
            bceid_business_name=bceid_business_name,
        )

        self.db.add(login_history)

    @repo_handler
    async def update_email(self, user_profile_id: int, email: str) -> UserProfile:
        # Fetch the user profile
        query = select(UserProfile).where(
            UserProfile.user_profile_id == user_profile_id
        )
        result = await self.db.execute(query)
        user_profile = result.scalar_one_or_none()

        user_profile.email = email

        # Flush and refresh without committing
        await self.db.flush()
        await self.db.refresh(user_profile)

        return user_profile

    @repo_handler
    async def get_user_assigned_work(self, user_profile_id: int) -> dict:
        from lcfs.db.models.compliance.ComplianceReport import ComplianceReport
        from lcfs.db.models.compliance.ComplianceReportStatus import (
            ComplianceReportStatus,
            ComplianceReportStatusEnum,
        )
        from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
        from lcfs.db.models.organization.Organization import Organization
        from lcfs.db.models.ci_application.CIApplication import CIApplication
        from lcfs.db.models.ci_application.CIApplicationStatus import CIApplicationStatus

        terminal_cr_ids_result = await self.db.execute(
            select(ComplianceReportStatus.compliance_report_status_id)
            .where(
                ComplianceReportStatus.status.in_([
                    ComplianceReportStatusEnum.Assessed,
                    ComplianceReportStatusEnum.Exempted,
                    ComplianceReportStatusEnum.Rejected,
                ])
            )
        )
        terminal_cr_ids = terminal_cr_ids_result.scalars().all()

        cr_query = (
            select(
                ComplianceReport.compliance_report_id,
                Organization.name.label("organization"),
                CompliancePeriod.description.label("period"),
                ComplianceReportStatus.status.label("status"),
            )
            .join(
                ComplianceReportStatus,
                ComplianceReport.current_status_id
                == ComplianceReportStatus.compliance_report_status_id,
            )
            .join(
                CompliancePeriod,
                ComplianceReport.compliance_period_id
                == CompliancePeriod.compliance_period_id,
            )
            .join(
                Organization,
                ComplianceReport.organization_id == Organization.organization_id,
            )
            .where(ComplianceReport.assigned_analyst_id == user_profile_id)
        )
        if terminal_cr_ids:
            cr_query = cr_query.where(
                ComplianceReport.current_status_id.notin_(terminal_cr_ids)
            )
        cr_rows = (await self.db.execute(cr_query)).mappings().all()

        compliance_reports = [
            {
                "compliance_report_id": row["compliance_report_id"],
                "organization": row["organization"],
                "period": str(row["period"]),
                "status": row["status"].value
                if hasattr(row["status"], "value")
                else str(row["status"]),
            }
            for row in cr_rows
        ]

        terminal_ci_ids_result = await self.db.execute(
            select(CIApplicationStatus.ci_application_status_id)
            .where(
                CIApplicationStatus.status.in_(["Completed", "Withdrawn", "Rejected"])
            )
        )
        terminal_ci_ids = terminal_ci_ids_result.scalars().all()

        ci_query = (
            select(
                CIApplication.ci_application_id,
                Organization.name.label("organization"),
                CIApplicationStatus.status.label("status"),
            )
            .join(
                CIApplicationStatus,
                CIApplication.status_id
                == CIApplicationStatus.ci_application_status_id,
            )
            .join(
                Organization,
                CIApplication.organization_id == Organization.organization_id,
            )
            .where(CIApplication.assigned_analyst_id == user_profile_id)
        )
        if terminal_ci_ids:
            ci_query = ci_query.where(
                CIApplication.status_id.notin_(terminal_ci_ids)
            )
        ci_rows = (await self.db.execute(ci_query)).mappings().all()

        ci_applications = [
            {
                "ci_application_id": row["ci_application_id"],
                "organization": row["organization"],
                "status": str(row["status"]),
            }
            for row in ci_rows
        ]

        return {
            "compliance_reports": compliance_reports,
            "ci_applications": ci_applications,
        }

    @repo_handler
    async def is_user_safe_to_remove(self, keycloak_username: str) -> bool:
        """
        Invokes the is_user_safe_to_remove() SQL function,
        returning True if no references exist in create_user/update_user columns.
        """
        query_text = text("SELECT is_user_safe_to_remove(:username) AS safe")
        result = await self.db.execute(query_text, {"username": keycloak_username})
        safe_to_remove = result.scalar()
        return safe_to_remove

    @repo_handler
    async def delete_user(self, user: UserProfile) -> None:
        """
        Deletes the user.
        """
        await self.db.delete(user)
        await self.db.flush()
