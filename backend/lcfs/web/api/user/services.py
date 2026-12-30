import io
from datetime import datetime, timezone
import structlog
from typing import Any, List, Optional

from fastapi import Depends, Request, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from lcfs.web.api.role.schema import RoleSchema, user_has_roles
from lcfs.db.dependencies import get_async_db_session
from lcfs.utils.constants import LCFS_Constants, FILE_MEDIA_TYPE
from lcfs.web.core.decorators import service_handler
from lcfs.web.exception.exceptions import DataNotFoundException
from lcfs.web.api.base import (
    calculate_total_pages,
    FilterModel,
    NotificationTypeEnum,
    PaginationRequestSchema,
    PaginationResponseSchema,
    validate_pagination,
)
from lcfs.db.models import UserProfile
from lcfs.web.api.user.schema import (
    UserCreateSchema,
    UserBaseSchema,
    UserLoginHistoryResponseSchema,
    UsersSchema,
    UserActivitySchema,
    UserActivitiesResponseSchema,
    UserAssignedWorkSchema,
    ResolveOrgNameResponseSchema,
    UserUpdateResponseSchema,
)
from lcfs.utils.spreadsheet_builder import SpreadsheetBuilder
from lcfs.web.api.user.repo import UserRepository
from fastapi_cache import FastAPICache
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.role_domains import (
    IDIR_GENERAL_ACCESS_ROLES,
    allowed_roles_for_org,
)
from lcfs.web.api.notification.services import NotificationService
from lcfs.web.api.role.services import RoleServices
from lcfs.web.api.email.services import CHESEmailService
from lcfs.web.api.user.account_change import (
    SubscriptionSnapshot,
    build_account_change_context,
    subscription_snapshot,
)
from lcfs.settings import settings

logger = structlog.get_logger(__name__)

# Set to True to auto-create notification subscriptions on user creation
# and role changes. Set to False to require users to opt in manually.
AUTO_SUBSCRIBE_NOTIFICATIONS = False

# For government users, we manage subscriptions for these roles only
IDIR_NOTIFICATION_ROLES = {
    RoleEnum.ANALYST,
    RoleEnum.COMPLIANCE_MANAGER,
    RoleEnum.DIRECTOR,
}
NON_GOV_NOTIFICATION_ROLES = {
    RoleEnum.SUPPLIER,
    RoleEnum.CI_APPLICANT,
}
GOVERNMENT_MANAGED_BCEID_ROLES = {
    RoleEnum.IA_SIGNER,
    RoleEnum.LCJFIP_ADMINISTRATOR,
}

# Government notification types to keep enabled for each IDIR role.
GOV_NOTIFICATION_BY_ROLE = {
    RoleEnum.ANALYST: NotificationTypeEnum.IDIR_ANALYST__GOVERNMENT_NOTIFICATION,
    RoleEnum.COMPLIANCE_MANAGER: NotificationTypeEnum.IDIR_COMPLIANCE_MANAGER__GOVERNMENT_NOTIFICATION,
    RoleEnum.DIRECTOR: NotificationTypeEnum.IDIR_DIRECTOR__GOVERNMENT_NOTIFICATION,
}
BCEID_GOV_NOTIFICATION = NotificationTypeEnum.BCEID__GOVERNMENT_NOTIFICATION

# Outside production (PR zones and TEST, where the Role switcher is on), a
# government user may switch their own IDIR work role. Every other own role or
# status change stays blocked.
SELF_ADDABLE_IDIR_ROLES = {
    RoleEnum.ANALYST,
    RoleEnum.COMPLIANCE_MANAGER,
    RoleEnum.DIRECTOR,
}
# IA roles may only be removed: the user form drops them when Director is chosen.
SELF_REMOVABLE_IDIR_ROLES = {
    *SELF_ADDABLE_IDIR_ROLES,
    RoleEnum.IA_ANALYST,
    RoleEnum.IA_MANAGER,
}

# Login links a profile to the signed-in account by these fields, so only
# government administrators may change them on an existing profile.
IDENTITY_FIELDS = ("keycloak_username", "keycloak_email")


class UserServices:

    def __init__(
        self,
        request: Request = None,
        repo: UserRepository = Depends(UserRepository),
        session: AsyncSession = Depends(get_async_db_session, scope="function"),
        notification_service: NotificationService = Depends(NotificationService),
        role_service: RoleServices = Depends(RoleServices),
        email_service: CHESEmailService = Depends(CHESEmailService),
    ) -> None:
        self.repo = repo
        self.request = request
        self.session = session
        self.notification_service = notification_service
        self.role_service = role_service
        self.email_service = email_service

    @staticmethod
    def _is_local_env() -> bool:
        env = settings.environment.lower()
        return env in {"local", "dev", "development"}

    @staticmethod
    def _is_nonprod_env() -> bool:
        # TEST runs with APP_ENVIRONMENT=staging; PR zones and local use dev.
        env = settings.environment.lower()
        return env in {"local", "dev", "development", "test", "staging"}

    @service_handler
    async def export_users(self, export_format) -> StreamingResponse:
        """
        Prepares a list of users in a file that is downloadable
        """
        if not export_format in ["xls", "xlsx", "csv"]:
            raise DataNotFoundException("Export format not supported")

        exclude_government_users = FilterModel(
            filter_type="number",
            type="notBlank",
            field="organization_id",
            filter=None,
        )
        # Query database for the list of users. Exclude government users.
        results = await self.repo.get_users_paginated(
            pagination=PaginationRequestSchema(
                page=1,
                size=0,
                filters=[exclude_government_users],
                sortOrders=[],
            )
        )

        # Prepare data for the spreadsheet
        data = []
        for u in results[0]:
            user = u if isinstance(u, dict) else u.dict()
            data.append(
                [
                    user["last_name"],
                    user["first_name"],
                    user.get("email") or user.get("keycloak_email"),
                    user["keycloak_username"],
                    user["title"],
                    user["phone"],
                    user["mobile_phone"],
                    "Active" if user["is_active"] else "Inactive",
                    ", ".join(role["name"] for role in user["roles"]),
                    user["organization"]["name"],
                ]
            )

        # Create a spreadsheet
        builder = SpreadsheetBuilder(file_format=export_format)

        builder.add_sheet(
            sheet_name=LCFS_Constants.USERS_EXPORT_SHEETNAME,
            columns=LCFS_Constants.USERS_EXPORT_COLUMNS,
            rows=data,
            styles={"bold_headers": True},
        )

        file_content = builder.build_spreadsheet()

        # Get the current date in YYYY-MM-DD format
        current_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        filename = (
            f"{LCFS_Constants.USERS_EXPORT_FILENAME}-{current_date}.{export_format}"
        )
        headers = {"Content-Disposition": f'attachment; filename="{filename}"'}

        return StreamingResponse(
            io.BytesIO(file_content),
            media_type=FILE_MEDIA_TYPE[export_format.upper()].value,
            headers=headers,
        )

    @service_handler
    async def get_all_users(self, pagination: PaginationRequestSchema) -> UsersSchema:
        """
        Get all users
        """
        users, total_count = await self.repo.get_users_paginated(pagination=pagination)
        return UsersSchema(
            pagination=PaginationResponseSchema(
                total=total_count,
                page=pagination.page,
                size=pagination.size,
                total_pages=(calculate_total_pages(total_count, pagination.size)),
            ),
            users=users,
        )

    @service_handler
    async def get_seeded_test_users(
        self, seed_env: str | None = None
    ) -> list[UserBaseSchema]:
        resolved_env = (seed_env or "").lower().strip()
        if resolved_env not in {"local", "test"}:
            resolved_env = "test" if settings.environment.lower() == "test" else "local"
        return await self.repo.get_seeded_test_users(resolved_env)

    @service_handler
    async def resolve_org_name(
        self, organization_name: str, salt_phrase: str
    ) -> ResolveOrgNameResponseSchema:
        if not self._is_local_env():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Org-name resolver is only available in local environment.",
            )
        if not organization_name or not organization_name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Organization name is required.",
            )
        if not salt_phrase or not salt_phrase.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Salt phrase is required.",
            )
        return ResolveOrgNameResponseSchema.model_validate(
            await self.repo.resolve_org_name(
                organization_name=organization_name.strip(),
                salt_phrase=salt_phrase.strip(),
            )
        )

    @service_handler
    async def get_user_by_id(self, user_id: int) -> UserBaseSchema:
        """
        Get information of a user by ID, plus indicates if they're safe to remove.
        """
        user = await self.repo.get_user_by_id(user_id)
        if not user:
            raise DataNotFoundException("User not found")

        caller_roles = self.request.user.role_names
        user_organization = getattr(user, "organization", None)
        is_directory_admin = any(
            role in caller_roles
            for role in (RoleEnum.ADMINISTRATOR, RoleEnum.SYSTEM_ADMIN)
        )
        is_self = getattr(self.request.user, "user_profile_id", None) == user_id
        if user_organization is None and not (is_directory_admin or is_self):
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to view this user's information.",
            )
        if (
            user_organization is not None
            and not is_directory_admin
            and not any(role in caller_roles for role in IDIR_GENERAL_ACCESS_ROLES)
            and (
                not getattr(self.request.user, "organization", None)
                or getattr(self.request.user.organization, "organization_id", None)
                != getattr(user_organization, "organization_id", None)
            )
        ):
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to view this user's information.",
            )

        user_schema = UserBaseSchema.model_validate(user)

        # Check if the user is safe to remove
        is_safe = await self.repo.is_user_safe_to_remove(user.keycloak_username)
        user_schema.is_safe_to_remove = is_safe

        return user_schema

    @staticmethod
    def _requested_role_enums(roles: List[str] | None) -> set[RoleEnum]:
        """Submitted role names as RoleEnum members.

        Matches names case-insensitively, as the repository does when it saves
        roles, and ignores names that are not roles.
        """
        requested = {role.lower() for role in roles or []}
        return {e for e in RoleEnum if e.value.lower() in requested}

    def _is_allowed_own_change(
        self,
        user: UserProfile,
        requested_roles: set[RoleEnum],
        existing_roles: set[RoleEnum],
        requested_is_active: bool,
    ) -> bool:
        """Whether a change to the caller's own roles or status is allowed.

        Locally, settings.allow_any_self_role_change allows any change,
        System Admin included.
        Otherwise only outside production, only for government users, only
        with the active status unchanged, and only when every added and
        removed role is an IDIR work role.
        """
        if settings.allow_any_self_role_change:
            return True
        return (
            self._is_nonprod_env()
            and not user.organization
            and RoleEnum.GOVERNMENT in existing_roles
            and requested_is_active == user.is_active
            and requested_roles - existing_roles <= SELF_ADDABLE_IDIR_ROLES
            and existing_roles - requested_roles <= SELF_REMOVABLE_IDIR_ROLES
        )

    def _check_system_admin_change(
        self, requested_roles: set[RoleEnum], existing_roles: set[RoleEnum]
    ) -> None:
        """Only a System Admin may grant or remove the System Admin role."""
        if (RoleEnum.SYSTEM_ADMIN in requested_roles) == (
            RoleEnum.SYSTEM_ADMIN in existing_roles
        ):
            return
        if not user_has_roles(self.request.user, [RoleEnum.SYSTEM_ADMIN]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only a System Admin can grant or remove the System Admin role.",
            )

    async def _validate_roles_for_org(
        self, roles: List[str], organization_id: int
    ) -> None:
        """Reject roles the organization has not been granted (#4565).

        Always-available roles (Manage Users, Signing Authority, Read Only,
        Supplier) pass regardless; org-controllable roles must be in the
        organization's available-role set, and dependent roles (IA Signer,
        LCJFIP Administrator) require their parent role's availability.
        Government roles are never valid for organization users.
        """
        if not organization_id or not roles:
            return
        requested_enums = self._requested_role_enums(roles)
        available = await self.repo.get_organization_available_roles(organization_id)
        invalid = requested_enums - allowed_roles_for_org(available)
        if invalid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Role(s) not available for this organization: "
                + ", ".join(sorted(e.value for e in invalid)),
            )

    @staticmethod
    def _changed_identity_fields(
        user: UserProfile, user_update: UserCreateSchema
    ) -> List[str]:
        """Identity fields whose submitted value differs from the stored one.

        Login compares them case-insensitively, so case and surrounding
        whitespace do not count as a change.
        """
        return [
            field
            for field in IDENTITY_FIELDS
            if (getattr(user, field) or "").strip().lower()
            != (getattr(user_update, field) or "").strip().lower()
        ]

    @service_handler
    async def create_user(self, user_create: UserCreateSchema) -> str:
        """
        Create a new user. Government notifications are always enabled.
        Other notifications are only auto-subscribed when
        AUTO_SUBSCRIBE_NOTIFICATIONS is True.
        """
        self._check_system_admin_change(
            self._requested_role_enums(user_create.roles), set()
        )

        if user_create.organization_id:
            # Only government (IDIR) users may assign these BCeID roles.
            if not self.request.user.is_government:
                restricted_roles = {
                    role.value.lower() for role in GOVERNMENT_MANAGED_BCEID_ROLES
                }
                user_create.roles = [
                    r
                    for r in (user_create.roles or [])
                    if r.lower() not in restricted_roles
                ]
            await self._validate_roles_for_org(
                user_create.roles or [], user_create.organization_id
            )

        user = await self.repo.create_user(user_create)

        user = await self.repo.get_user_by_id(user.user_profile_id)
        if user.is_active:
            roles = {RoleEnum(r) for r in user.role_names}
            await self._ensure_government_notification_subscriptions(user, roles)
            if AUTO_SUBSCRIBE_NOTIFICATIONS:
                if user.is_government:
                    for role_enum in roles.intersection(IDIR_NOTIFICATION_ROLES):
                        await self.notification_service.add_subscriptions_for_user_role(
                            user.user_profile_id, role_enum
                        )
                else:
                    for role_enum in roles.intersection(NON_GOV_NOTIFICATION_ROLES):
                        await self.notification_service.add_subscriptions_for_user_role(
                            user.user_profile_id, role_enum
                        )

        await FastAPICache.clear(namespace="users")
        return "User created successfully"

    @service_handler
    async def update_user(
        self, user_create: UserCreateSchema, user_id: int
    ) -> UserProfile:
        """
        Update user info along with updating subscriptions based on the changes.
        Subscriptions for removed roles are always deleted. New-role subscriptions
        are only created when AUTO_SUBSCRIBE_NOTIFICATIONS is True.
        """
        user = await self.repo.get_user_by_id(user_id)
        if not user:
            raise DataNotFoundException("User not found")

        is_own_profile = user.user_profile_id == self.request.user.user_profile_id
        if (
            not is_own_profile
            and not user_has_roles(self.request.user, [RoleEnum.GOVERNMENT])
            and (
                not getattr(self.request.user, "organization", None)
                or not getattr(user, "organization", None)
                or getattr(self.request.user.organization, "organization_id", None)
                != getattr(user.organization, "organization_id", None)
            )
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to update this user's information.",
            )

        # Only government administrators may change identity fields. Other
        # callers must resubmit the stored values, which are written back as-is.
        changed_identity = self._changed_identity_fields(user, user_create)
        if not user_has_roles(
            self.request.user, [RoleEnum.GOVERNMENT, RoleEnum.ADMINISTRATOR]
        ):
            if changed_identity:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="The user name and email used to log in cannot be changed.",
                )
            user_create.keycloak_username = user.keycloak_username
            user_create.keycloak_email = user.keycloak_email
        elif changed_identity:
            # The account bound to the old identity must not keep signing in.
            # The next sign in binds again by email and username, and goes
            # through the BCeID business check.
            user.keycloak_user_id = None
            logger.info(
                "User identity fields changed",
                user_profile_id=user.user_profile_id,
                changed_fields=changed_identity,
                changed_by=self.request.user.user_profile_id,
                login_binding_cleared=True,
            )

        # Only government (IDIR) users may grant or remove these BCeID roles.
        # Preserve existing assignments for non-government callers.
        if user.organization and not self.request.user.is_government:
            submitted_roles = list(user_create.roles or [])
            submitted_roles_lower = {role.lower() for role in submitted_roles}
            existing_roles = set(user.role_names)
            for role in GOVERNMENT_MANAGED_BCEID_ROLES:
                role_value_lower = role.value.lower()
                if role in existing_roles:
                    if role_value_lower not in submitted_roles_lower:
                        submitted_roles.append(role.value)
                else:
                    submitted_roles = [
                        value
                        for value in submitted_roles
                        if value.lower() != role_value_lower
                    ]
            user_create.roles = submitted_roles

        # Runs after the government-managed role guard, which restores roles a
        # caller cannot submit, so an unchanged resubmission compares equal.
        requested_roles = self._requested_role_enums(user_create.roles)
        existing_roles = set(user.role_names)

        # Users cannot change their own roles or active status. Other fields on
        # their own profile stay editable.
        is_own_profile = user.user_profile_id == self.request.user.user_profile_id
        if (
            is_own_profile
            and (
                requested_roles != existing_roles
                or user_create.is_active != user.is_active
            )
            and not self._is_allowed_own_change(
                user, requested_roles, existing_roles, user_create.is_active
            )
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot change your own roles or active status.",
            )

        # Locally, allow_any_self_role_change also lets you grant or remove
        # System Admin on your own profile.
        if not (is_own_profile and settings.allow_any_self_role_change):
            self._check_system_admin_change(requested_roles, existing_roles)

        # Enforce the organization's available-role set (#4565). Runs after the
        # government-managed role guard so a preserved assignment is validated too.
        if user.organization:
            await self._validate_roles_for_org(
                user_create.roles or [], user.organization.organization_id
            )

        # Snapshot old roles & active status
        old_roles = {RoleEnum(r) for r in user.role_names}
        was_active = user.is_active

        # Update the user in DB
        user = await self.repo.update_user(user, user_create)

        new_roles = {RoleEnum(r) for r in user.role_names}
        is_active_now = user.is_active

        # 1) Inactive → Active
        if not was_active and is_active_now:
            await self._ensure_government_notification_subscriptions(user, new_roles)
            if AUTO_SUBSCRIBE_NOTIFICATIONS:
                if user.is_government:
                    for role in new_roles.intersection(IDIR_NOTIFICATION_ROLES):
                        await self.notification_service.add_subscriptions_for_user_role(
                            user.user_profile_id, role
                        )
                    logger.info(
                        "User %s became active (gov) -> subscriptions added.",
                        user.user_profile_id,
                    )
                else:
                    for role in new_roles.intersection(NON_GOV_NOTIFICATION_ROLES):
                        await self.notification_service.add_subscriptions_for_user_role(
                            user.user_profile_id, role
                        )
                    logger.info(
                        "User %s became active (non-gov) -> subscriptions added.",
                        user.user_profile_id,
                    )
            else:
                logger.info(
                    "User %s became active -> auto-subscribe disabled.",
                    user.user_profile_id,
                )

        # 2) Active → Inactive: always remove existing subscriptions.
        elif was_active and not is_active_now:
            if user.is_government:
                for role in old_roles.intersection(IDIR_NOTIFICATION_ROLES):
                    await self.notification_service.delete_subscriptions_for_user_role(
                        user.user_profile_id, role
                    )
            else:
                for role in old_roles.intersection(NON_GOV_NOTIFICATION_ROLES):
                    await self.notification_service.delete_subscriptions_for_user_role(
                        user.user_profile_id, role
                    )
            logger.info(
                "User %s became inactive -> subscriptions removed.",
                user.user_profile_id,
            )

        # 3) Remains Active: always delete removed-role subs;
        #    always keep government notifications enabled for added roles.
        #    only add other new-role subs when AUTO_SUBSCRIBE_NOTIFICATIONS is True.
        elif is_active_now:
            if user.is_government:
                removed_roles = old_roles - new_roles
                added_roles = new_roles - old_roles

                for role in removed_roles.intersection(IDIR_NOTIFICATION_ROLES):
                    await self.notification_service.delete_subscriptions_for_user_role(
                        user.user_profile_id, role
                    )
                    logger.info(
                        "User %s lost role %s -> subscriptions removed.",
                        user.user_profile_id,
                        role.value,
                    )

                if added_roles:
                    await self._ensure_government_notification_subscriptions(
                        user, added_roles
                    )

                if AUTO_SUBSCRIBE_NOTIFICATIONS:
                    for role in added_roles.intersection(IDIR_NOTIFICATION_ROLES):
                        await self.notification_service.add_subscriptions_for_user_role(
                            user.user_profile_id, role
                        )
                        logger.info(
                            "User %s gained role %s -> subscriptions added.",
                            user.user_profile_id,
                            role.value,
                        )
            else:
                removed_roles = old_roles - new_roles
                added_roles = new_roles - old_roles

                for role in removed_roles.intersection(NON_GOV_NOTIFICATION_ROLES):
                    await self.notification_service.delete_subscriptions_for_user_role(
                        user.user_profile_id, role
                    )
                    logger.info(
                        "User %s lost role %s -> subscriptions removed.",
                        user.user_profile_id,
                        role.value,
                    )

                if AUTO_SUBSCRIBE_NOTIFICATIONS:
                    for role in added_roles.intersection(NON_GOV_NOTIFICATION_ROLES):
                        await self.notification_service.add_subscriptions_for_user_role(
                            user.user_profile_id, role
                        )
                        logger.info(
                            "User %s gained role %s -> subscriptions added.",
                            user.user_profile_id,
                            role.value,
                        )

        await FastAPICache.clear(namespace="users")
        return user

    @service_handler
    async def update_user_and_notify(
        self, user_create: UserCreateSchema, user_id: int
    ) -> UserUpdateResponseSchema:
        """Save an account update and send its mandatory email after commit."""
        # Authorize and copy the old values before the repository mutates its ORM
        # instance. Build the response before committing, which expires ORM data.
        before = await self.get_user_by_id(user_id)
        before_subscriptions = await self._account_subscription_snapshot(user_id)
        await self.update_user(user_create, user_id)
        after = await self.get_user_by_id(user_id)
        after_subscriptions = await self._account_subscription_snapshot(user_id)
        response = UserUpdateResponseSchema(**after.model_dump())
        context = await self._get_account_change_email_context(
            before, after, before_subscriptions, after_subscriptions
        )
        if context is None:
            return response

        recipient = after.email or after.keycloak_email
        # The request dependency owns a session.begin() context. Finish all
        # database reads and response construction before this commit; no queries
        # may follow it. A commit failure must prevent sending an unsaved change.
        await self.session.commit()
        try:
            sent = await self.email_service.send_account_change_email(
                recipient, context
            )
        except Exception:
            logger.exception("Mandatory account change email failed")
            sent = False
        response.account_change_email_sent = bool(sent)
        if not sent:
            logger.warning(
                "Account change saved but mandatory email was not accepted",
                user_profile_id=user_id,
            )
        return response

    async def _account_subscription_snapshot(
        self, user_id: int
    ) -> SubscriptionSnapshot:
        subscriptions = await self.notification_service.get_notification_channel_subscriptions_by_user_id(
            user_id
        )
        return subscription_snapshot(subscriptions)

    async def _get_account_change_email_context(
        self,
        before: UserBaseSchema,
        after: UserBaseSchema,
        before_subscriptions: SubscriptionSnapshot,
        after_subscriptions: SubscriptionSnapshot,
    ) -> dict[str, Any] | None:
        actor = self.request.user
        actor_name = " ".join(
            name for name in [actor.first_name, actor.last_name] if name
        )
        changed_by = (
            f"{actor_name} ({actor.keycloak_username})"
            if actor_name
            else actor.keycloak_username
        )
        if actor.is_government and not before.is_government_user:
            changed_by = "Government of British Columbia"
        context = build_account_change_context(
            before, after, before_subscriptions, after_subscriptions, changed_by
        )
        if context is None:
            return None

        if before.is_government_user:
            work = await self.repo.get_user_assigned_work(before.user_profile_id)
            context["assigned_work"] = {
                label: len(work[key])
                for key, label in [
                    ("compliance_reports", "Compliance reports"),
                    ("ci_applications", "CI applications"),
                ]
                if work[key]
            }

        return context

    def _get_government_notification_types(
        self, roles: set[RoleEnum], is_government: bool
    ) -> list[NotificationTypeEnum]:
        if is_government:
            return [
                GOV_NOTIFICATION_BY_ROLE[role]
                for role in sorted(roles, key=lambda r: r.value)
                if role in GOV_NOTIFICATION_BY_ROLE
            ]
        return [BCEID_GOV_NOTIFICATION]

    async def _ensure_government_notification_subscriptions(
        self, user: UserProfile, roles: set[RoleEnum]
    ) -> None:
        notification_types = self._get_government_notification_types(
            roles, user.is_government
        )
        if not notification_types:
            return
        await self.notification_service.add_subscriptions_for_notification_types(
            user.user_profile_id,
            notification_types,
            is_enabled=True,
        )

    @service_handler
    async def get_user_roles(self, user_id: int) -> List[dict]:
        """
        Get user roles
        """
        user = await self.repo.get_user_by_id(user_id)
        if not user:
            raise DataNotFoundException("User not found")
        return [RoleSchema.model_validate(role.to_dict()) for role in user.user_roles]

    @service_handler
    async def get_user_activities(
        self, user_id: int, current_user, pagination: PaginationRequestSchema
    ) -> UserActivitiesResponseSchema:
        """
        Retrieves activities for a specific user with proper permission checks.
        """
        # Permission Checks, pass no data found instead of 403
        if not await self._has_access_to_user_activities(current_user, user_id):
            raise HTTPException(
                status_code=404,
                detail="You do not have permission to view this user's activities.",
            )

        pagination = validate_pagination(pagination)

        activities, total_count = await self.repo.get_user_activities_paginated(
            user_id, pagination
        )
        activities_schema = [
            UserActivitySchema(**activity._asdict()) for activity in activities
        ]

        return UserActivitiesResponseSchema(
            activities=activities_schema,
            pagination=PaginationResponseSchema(
                total=total_count,
                page=pagination.page,
                size=pagination.size,
                total_pages=calculate_total_pages(total_count, pagination.size),
            ),
        )

    @service_handler
    async def get_all_user_activities(
        self, current_user, pagination: PaginationRequestSchema
    ) -> UserActivitiesResponseSchema:
        """
        Retrieves activities for all users (Administrator role only).
        """
        if not any(
            role.role.name == RoleEnum.ADMINISTRATOR for role in current_user.user_roles
        ):
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to view all user activities.",
            )

        pagination = validate_pagination(pagination)

        activities, total_count = await self.repo.get_all_user_activities_paginated(
            pagination
        )
        activities_schema = [
            UserActivitySchema(**activity._asdict()) for activity in activities
        ]

        return UserActivitiesResponseSchema(
            activities=activities_schema,
            pagination=PaginationResponseSchema(
                total=total_count,
                page=pagination.page,
                size=pagination.size,
                total_pages=calculate_total_pages(total_count, pagination.size),
            ),
        )

    @service_handler
    async def get_all_user_login_history(
        self, current_user, pagination: PaginationRequestSchema
    ) -> UserLoginHistoryResponseSchema:
        """
        Retrieves login histories for all users (Administrator role only).
        """
        if not any(
            role.role.name == RoleEnum.ADMINISTRATOR for role in current_user.user_roles
        ):
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to view all user login histories.",
            )

        pagination = validate_pagination(pagination)
        login_history, total_count = (
            await self.repo.get_all_user_login_history_paginated(pagination)
        )

        return UserLoginHistoryResponseSchema(
            histories=login_history,
            pagination=PaginationResponseSchema(
                total=total_count,
                page=pagination.page,
                size=pagination.size,
                total_pages=calculate_total_pages(total_count, pagination.size),
            ),
        )

    async def _has_access_to_user_activities(
        self, current_user: UserProfile, target_user_id: int
    ) -> bool:
        """
        Checks if the current user has access to the target user's activities.
        """
        target_user = await self.repo.get_user_by_id(target_user_id)
        if not target_user:
            raise HTTPException(
                status_code=404,
                detail="User not found.",
            )

        current_user_roles = current_user.role_names

        # Administrator users can access any user's activities
        if RoleEnum.ADMINISTRATOR in current_user_roles:
            return True

        # Manage Users can access activities of users within the same organization
        if (
            RoleEnum.MANAGE_USERS in current_user_roles
            and current_user.organization_id == target_user.organization_id
        ):
            return True

        return False

    @service_handler
    async def get_user_assigned_work(self, user_id: int) -> UserAssignedWorkSchema:
        items = await self.repo.get_user_assigned_work(user_id)
        return UserAssignedWorkSchema(**items)

    async def track_user_login(
        self,
        user: UserProfile,
        bceid_business_guid: Optional[str] = None,
        bceid_business_name: Optional[str] = None,
        login_note: Optional[str] = None,
    ):
        await self.repo.create_login_history(
            user,
            bceid_business_guid=bceid_business_guid,
            bceid_business_name=bceid_business_name,
            login_note=login_note,
        )

    @service_handler
    async def update_email(self, user_id: int, email: str):
        try:
            return await self.repo.update_email(user_id, email)
        except DataNotFoundException as e:
            logger.error(f"User not found: {e}")
            raise HTTPException(status_code=404, detail=str(e))
        except Exception as e:
            logger.error(f"Error updating email: {e}")
            raise HTTPException(status_code=500, detail="Internal Server Error")

    @service_handler
    async def remove_user(self, user_id: int) -> None:
        """
        Removes user from the system following the safe-to-remove check.
        """
        user = await self.repo.get_user_by_id(user_id)
        if not user:
            raise DataNotFoundException("User not found")

        # Check if safe to remove
        is_safe = await self.repo.is_user_safe_to_remove(user.keycloak_username)
        if not is_safe:
            raise HTTPException(status_code=400, detail="User is not safe to remove.")

        await self.role_service.remove_roles_for_user(user.user_profile_id)
        await self.notification_service.remove_subscriptions_for_user(
            user.user_profile_id
        )
        await self.repo.delete_user(user)
        await FastAPICache.clear(namespace="users")

        return None
