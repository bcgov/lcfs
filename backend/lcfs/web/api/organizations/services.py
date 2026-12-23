import io
from datetime import datetime, timezone
from typing import Dict, List, Optional

import structlog
from fastapi import Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi_cache import FastAPICache

from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.organization.OrganizationAddress import OrganizationAddress
from lcfs.db.models.organization.OrganizationAttorneyAddress import (
    OrganizationAttorneyAddress,
)
from lcfs.db.models.organization.OrganizationStatus import (
    OrganizationStatus,
    OrgStatusEnum,
)
from lcfs.db.models.organization.OrganizationType import OrganizationType
from lcfs.db.models.transaction import Transaction
from lcfs.db.models.transaction.Transaction import TransactionActionEnum
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.role_domains import (
    DEPENDENT_ORG_ROLES,
    ORG_CONTROLLABLE_ROLES,
)
from lcfs.utils.constants import LCFS_Constants
from lcfs.utils.spreadsheet_builder import SpreadsheetBuilder, SpreadsheetColumn
from lcfs.web.api.base import (
    calculate_total_pages,
    PaginationRequestSchema,
    PaginationResponseSchema,
    PaginatedQueryBuilder,
    apply_filter_conditions,
    get_field_for_filter,
    validate_pagination,
)
from lcfs.web.api.notification.services import NotificationService
from lcfs.web.api.transaction.repo import TransactionRepository
from lcfs.web.core.decorators import service_handler
from lcfs.web.exception.exceptions import DataNotFoundException

from .credit_market_audit import (
    CREDIT_MARKET_FIELDS,
    credit_market_audit_action,
    credit_market_snapshot,
    diff_credit_market_snapshots,
)
from .repo import OrganizationsRepository
from .schema import (
    AllocationAgreementAnalyticsResponseSchema,
    OrganizationCreateSchema,
    OrganizationDetailsSchema,
    OrganizationListSchema,
    OrganizationSchema,
    OrganizationSummaryResponseSchema,
    OrganizationTypeSchema,
    OrganizationUpdateSchema,
    OrganizationPhoneInputMixin,
    OptionalOrganizationAddressCreateSchema,
    OptionalOrganizationAttorneyAddressCreateSchema,
)

logger = structlog.get_logger(__name__)

SPECIAL_ADDRESS_TYPE_KEYS = frozenset({"fuel_producer", "lcjfip"})

# Only these roles may change an organization's early issuance setting.
EARLY_ISSUANCE_EDITOR_ROLES = (RoleEnum.COMPLIANCE_MANAGER, RoleEnum.DIRECTOR)

# Only these roles may record a representative (third-party reporting) agreement.
REPRESENTATIVE_AGREEMENT_EDITOR_ROLES = (
    RoleEnum.ANALYST,
    RoleEnum.COMPLIANCE_MANAGER,
    RoleEnum.DIRECTOR,
)
REPRESENTATIVE_NAME_MAX_LENGTH = 500


class OrganizationsService:
    def __init__(
        self,
        request: Request = None,
        repo: OrganizationsRepository = Depends(OrganizationsRepository),
        transaction_repo: TransactionRepository = Depends(TransactionRepository),
        notification_service: NotificationService = Depends(NotificationService),
    ) -> None:
        self.request = (request,)
        self.repo = repo
        self.transaction_repo = transaction_repo
        self.notification_service = notification_service

    async def _get_org_types(self, organization_type_ids: List[int]):
        """Resolve organization type ids, raising on unknown ids."""
        org_types = await self.repo.get_organization_types_by_ids(organization_type_ids)
        missing = set(organization_type_ids) - {
            t.organization_type_id for t in org_types
        }
        if missing:
            raise ValueError(f"Unknown organization type id(s): {sorted(missing)}")
        return org_types

    @staticmethod
    def _requires_bceid(org_types) -> bool:
        """An organization requires BCeID if any of its types is a BCeID type."""
        return any(t.is_bceid_user for t in org_types)

    @staticmethod
    def _requires_special_address(org_types) -> bool:
        """Fuel producer/LCJFIP organizations require head office instead of service address.

        Mixed selections containing any other organization type retain the
        existing BCeID-derived rules.
        """
        if not org_types:
            return False
        return all(t.org_type in SPECIAL_ADDRESS_TYPE_KEYS for t in org_types)

    @staticmethod
    def _has_required_address_fields(address) -> bool:
        return bool(address) and all(
            isinstance(value := getattr(address, field, None), str) and value.strip()
            for field in ("street_address", "city", "postalCode_zipCode")
        )

    @staticmethod
    def _primary_type_id(org_types) -> int:
        """Primary type (lowest display order) dual-written to the legacy FK."""
        return min(
            org_types,
            key=lambda t: (
                t.display_order if t.display_order is not None else 999,
                t.organization_type_id,
            ),
        ).organization_type_id

    async def _apply_available_role_changes(
        self, organization_id: int, available_role_names: List[str]
    ) -> None:
        """Persist the organization's available-role set and auto-remove
        withdrawn roles from the organization's users (#4565).

        Dependent roles ride on their parent: withdrawing IA Proponent also
        strips IA Signer, and withdrawing LCJFIP Applicant strips LCJFIP
        Administrator, though dependents are never stored in the
        available-role table.
        """
        role_id_map = await self.repo.get_role_ids_by_enums(
            list(ORG_CONTROLLABLE_ROLES | set(DEPENDENT_ORG_ROLES.values()))
        )
        new_ids = {role_id_map[RoleEnum(name)] for name in available_role_names}
        old_ids = await self.repo.get_available_role_ids(organization_id)

        await self.repo.set_available_roles(organization_id, list(new_ids))

        removed_ids = old_ids - new_ids
        if not removed_ids:
            return
        for parent, dependent in DEPENDENT_ORG_ROLES.items():
            if role_id_map.get(parent) in removed_ids and dependent in role_id_map:
                removed_ids.add(role_id_map[dependent])

        affected = await self.repo.delete_user_roles_for_org(
            organization_id, list(removed_ids)
        )
        id_to_enum = {role_id: enum for enum, role_id in role_id_map.items()}
        for user_profile_id, role_id in affected:
            role_enum = id_to_enum.get(role_id)
            if role_enum:
                await self.notification_service.delete_subscriptions_for_user_role(
                    user_profile_id, role_enum
                )
        logger.info(
            "Removed org-unavailable roles from users",
            organization_id=organization_id,
            removed_role_ids=sorted(removed_ids),
            affected_assignments=len(affected),
        )

    def apply_organization_filters(self, pagination, conditions):
        """
        Apply filters to the organizations query.

        Args:
            pagination (PaginationRequestSchema): The pagination object containing page and size information.
            conditions (List[Condition]): The list of conditions to apply.

        Returns:
            List[Organization]: The list of organizations after applying the filters.
        """
        builder = PaginatedQueryBuilder(
            Organization,
            field_map={"hasEarlyIssuance": "has_early_issuance"},
            custom_filters={
                "has_early_issuance": self._early_issuance_filter,
                "registration_status": self._registration_status_filter,
                # Has-type semantics across the organization's types (#4565)
                "org_type": lambda f: Organization.org_types.any(
                    OrganizationType.org_type == f.filter
                ),
                "status": lambda f: apply_filter_conditions(
                    get_field_for_filter(OrganizationStatus, "status"),
                    f.filter,
                    f.type,
                    f.filter_type,
                ),
            },
        )
        conditions.extend(builder.build_conditions(pagination.filters))
        return None

    def _early_issuance_filter(self, filter_model):
        early_issuance_field = self.repo.get_early_issuance_field()
        return apply_filter_conditions(
            early_issuance_field,
            filter_model.filter,
            filter_model.type,
            filter_model.filter_type,
        )

    def _registration_status_filter(self, filter_model):
        filter_value = filter_model.filter
        if isinstance(filter_value, bool):
            is_registered = filter_value
        elif isinstance(filter_value, str):
            is_registered = filter_value.lower() == "true"
        else:
            return None

        field = get_field_for_filter(OrganizationStatus, "status")
        if is_registered:
            return field == "Registered"
        return field.in_(["Unregistered", "Suspended", "Canceled"])

    @service_handler
    async def export_organizations(self) -> StreamingResponse:
        """
        Prepares a list of organizations in a .xls file that is downloadable
        """
        data = await self.repo.get_organizations_with_balances()

        export_format = "xlsx"

        builder = SpreadsheetBuilder(file_format=export_format)

        builder.add_sheet(
            sheet_name="Organizations",
            columns=[
                SpreadsheetColumn("ID", "int"),
                SpreadsheetColumn("Organization Name", "text"),
                SpreadsheetColumn("Organization Type", "text"),
                SpreadsheetColumn("Compliance Units", "int"),
                SpreadsheetColumn("In Reserve", "int"),
                SpreadsheetColumn("Registered", "date"),
            ],
            rows=data,
            styles={"bold_headers": True},
        )

        file_content = builder.build_spreadsheet()

        current_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        filename = f"BC-LCFS-organizations-{current_date}.{export_format}"
        headers = {"Content-Disposition": f'attachment; filename="{filename}"'}

        return StreamingResponse(
            io.BytesIO(file_content),
            media_type="application/vnd.ms-excel",
            headers=headers,
        )

    @service_handler
    async def create_organization(
        self, organization_data: OrganizationCreateSchema, user=None
    ):
        """handles creating an organization"""
        org_types = await self._get_org_types(organization_data.organization_type_ids)
        requires_bceid = self._requires_bceid(org_types)
        requires_special_address = self._requires_special_address(org_types)

        if not organization_data.email or not organization_data.email.strip():
            raise ValueError("Email is required for all organization types")

        org_address = None
        org_attorney_address = None

        if requires_special_address:
            if not self._has_required_address_fields(
                organization_data.attorney_address
            ):
                raise ValueError(
                    "Head office address is required for Fuel producer and LCJFIP organizations"
                )
            org_attorney_address = OrganizationAttorneyAddress(
                **organization_data.attorney_address.dict()
            )
            if organization_data.address and organization_data.address.street_address:
                org_address = OrganizationAddress(**organization_data.address.dict())
        elif requires_bceid:
            if not self._has_required_address_fields(organization_data.address):
                raise ValueError("Address is required for BCeID organization types")
            org_address = OrganizationAddress(**organization_data.address.dict())

            if not organization_data.attorney_address:
                raise ValueError(
                    "Attorney address is required for BCeID organization types"
                )
            org_attorney_address = OrganizationAttorneyAddress(
                **organization_data.attorney_address.dict()
            )
        else:
            if (
                organization_data.address
                and hasattr(organization_data.address, "street_address")
                and organization_data.address.street_address
            ):
                org_address = OrganizationAddress(**organization_data.address.dict())

            if (
                organization_data.attorney_address
                and hasattr(organization_data.attorney_address, "street_address")
                and organization_data.attorney_address.street_address
            ):
                org_attorney_address = OrganizationAttorneyAddress(
                    **organization_data.attorney_address.dict()
                )

        org_model = Organization(
            name=organization_data.name,
            operating_name=organization_data.operating_name,
            email=organization_data.email,
            phone=organization_data.phone,
            contact_name=organization_data.contact_name,
            edrms_record=organization_data.edrms_record,
            organization_status_id=organization_data.organization_status_id,
            organization_type_id=self._primary_type_id(org_types),
            org_address=org_address,
            org_attorney_address=org_attorney_address,
        )

        created_organization = await self.repo.create_organization(org_model)

        await self.repo.set_organization_types(
            created_organization.organization_id,
            organization_data.organization_type_ids,
        )
        await self._apply_available_role_changes(
            created_organization.organization_id, organization_data.available_roles
        )
        # Re-serialize so the response carries the persisted types and roles
        created_organization = await self.repo.get_organization_response(
            created_organization.organization_id
        )

        await FastAPICache.clear()

        return created_organization

    @service_handler
    async def update_organization(
        self,
        organization_id: int,
        organization_data: OrganizationUpdateSchema,
        user=None,
    ):
        """handles updating an organization"""

        organization = await self.repo.get_organization(organization_id)
        if not organization:
            raise DataNotFoundException("Organization not found")

        if (
            "phone" in organization_data.model_fields_set
            and organization_data.phone != organization.phone
        ):
            organization_data.phone = OrganizationPhoneInputMixin(
                phone=organization_data.phone
            ).phone

        for field, relationship, input_schema in (
            ("address", "org_address", OptionalOrganizationAddressCreateSchema),
            (
                "attorney_address",
                "org_attorney_address",
                OptionalOrganizationAttorneyAddressCreateSchema,
            ),
        ):
            address = getattr(organization_data, field)
            existing = getattr(organization, relationship)
            if address is not None and address.postalCode_zipCode != getattr(
                existing, "postalCode_zipCode", None
            ):
                address.postalCode_zipCode = input_schema(
                    postalCode_zipCode=address.postalCode_zipCode
                ).postalCode_zipCode

        org_types = await self._get_org_types(organization_data.organization_type_ids)
        requires_bceid = self._requires_bceid(org_types)
        requires_special_address = self._requires_special_address(org_types)

        existing_types = organization.org_types or (
            [organization.org_type] if organization.org_type else []
        )
        previously_required_head_office = self._requires_special_address(existing_types)
        previously_required_service_address = (
            self._requires_bceid(existing_types) and not previously_required_head_office
        )

        # Preserve omitted legacy addresses on unrelated edits. Submitted addresses
        # and newly required addresses must still satisfy the current rules.
        if requires_special_address and (
            "attorney_address" in organization_data.model_fields_set
            or not previously_required_head_office
        ):
            head_office = (
                organization_data.attorney_address
                if "attorney_address" in organization_data.model_fields_set
                else organization.org_attorney_address
            )
            if not self._has_required_address_fields(head_office):
                raise ValueError(
                    "Head office address is required for Fuel producer and LCJFIP organizations"
                )
        elif (
            requires_bceid
            and not requires_special_address
            and (
                "address" in organization_data.model_fields_set
                or not previously_required_service_address
            )
        ):
            service_address = (
                organization_data.address
                if "address" in organization_data.model_fields_set
                else organization.org_address
            )
            if not self._has_required_address_fields(service_address):
                raise ValueError("Address is required for BCeID organization types")

        # Credit market listing fields are owned by the credit market endpoints.
        # The generic organization edit form never sends them, so applying the
        # schema defaults here would silently wipe a BCeID user's listing (and
        # bypass the credit market audit log). Only apply them when the caller
        # explicitly provided them, and audit those changes like any other.
        explicitly_set = organization_data.model_fields_set
        credit_market_before = credit_market_snapshot(organization)

        for key, value in organization_data.dict().items():
            # Association-backed fields are persisted separately below;
            # available_roles would otherwise collide with the viewonly
            # relationship of the same name.
            if key in (
                "has_early_issuance",
                "organization_type_ids",
                "available_roles",
            ):
                continue
            if key in CREDIT_MARKET_FIELDS and key not in explicitly_set:
                continue
            if key == "phone" and key not in explicitly_set:
                continue
            if hasattr(organization, key):
                setattr(organization, key, value)

        organization.organization_type_id = self._primary_type_id(org_types)

        credit_market_after = credit_market_snapshot(organization)
        credit_market_action = credit_market_audit_action(
            credit_market_before, credit_market_after
        )

        if (
            not requires_bceid
            and organization_data.email is not None
            and not organization_data.email
        ):
            raise ValueError("Email is required for all organization types")

        if (
            requires_special_address
            and "address" in explicitly_set
            and (
                not organization_data.address
                or not any(
                    (getattr(organization_data.address, field, None) or "").strip()
                    for field in (
                        "street_address",
                        "address_other",
                        "city",
                        "postalCode_zipCode",
                    )
                )
            )
        ):
            organization.org_address = None
        elif organization_data.address:
            has_address_data = (
                hasattr(organization_data.address, "street_address")
                and organization_data.address.street_address
            )

            if has_address_data or (requires_bceid and not requires_special_address):
                if organization.organization_address_id:
                    org_address = await self.repo.get_organization_address(
                        organization.organization_address_id
                    )
                else:
                    org_address = OrganizationAddress(
                        organization=organization,
                    )
                    organization.org_address = org_address
                    self.repo.add(org_address)

                for key, value in organization_data.address.dict().items():
                    if hasattr(org_address, key):
                        setattr(org_address, key, value)

        if organization_data.attorney_address:
            if (
                requires_bceid
                and not requires_special_address
                and not hasattr(organization_data.attorney_address, "street_address")
            ):
                raise ValueError(
                    "Attorney address is required for BCeID organization types"
                )

            has_attorney_address_data = (
                hasattr(organization_data.attorney_address, "street_address")
                and organization_data.attorney_address.street_address
            )

            if has_attorney_address_data or requires_bceid:
                if organization.organization_attorney_address_id:
                    org_attorney_address = (
                        await self.repo.get_organization_attorney_address(
                            organization.organization_attorney_address_id
                        )
                    )
                else:
                    org_attorney_address = OrganizationAttorneyAddress(
                        organization=organization,
                    )
                    organization.org_attorney_address = org_attorney_address
                    self.repo.add(org_attorney_address)

                if not org_attorney_address:
                    raise DataNotFoundException(
                        "Organization attorney address not found"
                    )

                for key, value in organization_data.attorney_address.dict().items():
                    if hasattr(org_attorney_address, key):
                        setattr(org_attorney_address, key, value)

        updated_organization = await self.repo.update_organization(organization)

        if credit_market_action:
            await self.repo.create_credit_market_audit_log(
                organization=updated_organization,
                changed_by=getattr(user, "keycloak_username", None),
                action=credit_market_action,
                changes=diff_credit_market_snapshots(
                    credit_market_before, credit_market_after
                ),
            )

        await self.repo.set_organization_types(
            organization_id, organization_data.organization_type_ids
        )
        # None means the field was omitted: leave role availability untouched.
        # An explicit list (including []) replaces the set and auto-removes
        # withdrawn roles from the organization's users.
        if organization_data.available_roles is not None:
            await self._apply_available_role_changes(
                organization_id, organization_data.available_roles
            )
        # Re-serialize so the response carries the persisted types and roles
        updated_organization = await self.repo.get_organization_response(
            organization_id
        )

        await FastAPICache.clear()
        return updated_organization

    @service_handler
    async def update_early_issuance(
        self, organization_id: int, has_early_issuance: bool, user
    ):
        """
        Set the current compliance year's early issuance flag for an organization.
        Restricted to Compliance Manager and Director users; this is enforced here
        as well as on the route so no caller can bypass it.
        """
        user_roles = getattr(user, "role_names", None) or []
        if not any(role in user_roles for role in EARLY_ISSUANCE_EDITOR_ROLES):
            raise HTTPException(status_code=403, detail="Insufficient permissions")

        organization = await self.repo.get_organization(organization_id)
        if not organization:
            raise DataNotFoundException("Organization not found")

        current_setting = await self.repo.get_current_year_early_issuance(
            organization_id
        )
        if current_setting != has_early_issuance:
            await self.repo.update_early_issuance_by_year(
                organization_id,
                LCFS_Constants.get_current_compliance_year(),
                has_early_issuance,
                user,
            )
            await FastAPICache.clear()

        return await self.repo.get_organization_response(organization_id)

    @service_handler
    async def update_representative_agreement(
        self,
        organization_id: int,
        has_representative_agreement: bool,
        representative_organization_name: Optional[str],
        user,
    ):
        """
        Record whether the organization has a representative agreement and, if so,
        the name of the third party that reports on its behalf.

        The name is required when an agreement exists and is cleared when it does
        not, so a stale name can never be displayed. Role-checked here as well as
        on the route.
        """
        user_roles = getattr(user, "role_names", None) or []
        if not any(
            role in user_roles for role in REPRESENTATIVE_AGREEMENT_EDITOR_ROLES
        ):
            raise HTTPException(status_code=403, detail="Insufficient permissions")

        name = (representative_organization_name or "").strip()
        if has_representative_agreement:
            if not name:
                raise ValueError(
                    "Representative organization name is required when a "
                    "representative agreement is in place"
                )
            if len(name) > REPRESENTATIVE_NAME_MAX_LENGTH:
                raise ValueError(
                    "Representative organization name must be "
                    f"{REPRESENTATIVE_NAME_MAX_LENGTH} characters or fewer"
                )
        else:
            name = None

        organization = await self.repo.get_organization(organization_id)
        if not organization:
            raise DataNotFoundException("Organization not found")

        organization.has_representative_agreement = has_representative_agreement
        organization.representative_organization_name = name
        organization.update_user = getattr(user, "keycloak_username", None)
        await self.repo.update_organization(organization)
        await FastAPICache.clear()

        return await self.repo.get_organization_response(organization_id)

    @service_handler
    async def get_organization(self, organization_id: int):
        """handles fetching an organization"""
        organization = await self.repo.get_organization(organization_id)

        if organization is None:
            raise DataNotFoundException("org not found")

        organization.has_early_issuance = (
            await self.repo.get_current_year_early_issuance(organization_id)
        )

        organization.total_balance = await self.calculate_total_balance(organization_id)
        organization.reserved_balance = await self.calculate_reserved_balance(
            organization_id
        )

        return organization

    @service_handler
    async def get_early_issuance_for_year(
        self, organization_id: int, compliance_year: str
    ) -> bool:
        """
        Check if an organization has early issuance enabled for a specific compliance year.
        Used to determine if an organization can create compliance reports for future years.

        TEMPORARY SOLUTION - Issue #3730
        This method is part of a temporary approach to gate 2026 compliance year access.
        A more robust long-term solution should be implemented to support future years
        dynamically (e.g., database-driven configuration per compliance period).
        """
        early_issuance = await self.repo.get_early_issuance_by_year(
            organization_id, compliance_year
        )
        return early_issuance.has_early_issuance if early_issuance else False

    @service_handler
    async def get_organizations(
        self, pagination: PaginationRequestSchema = {}
    ) -> List[OrganizationSchema]:
        """handles fetching organizations and providing pagination data"""
        # TODO: Implement Redis cache wherever required
        # TODO: Implement Compliance Units and In Reserve fields once the transactions model is created
        conditions = []
        pagination = validate_pagination(pagination)
        if pagination.filters and len(pagination.filters) > 0:
            try:
                self.apply_organization_filters(pagination, conditions)
            except HTTPException:
                raise
            except Exception:
                raise ValueError(f"Invalid filter provided: {pagination.filters}.")

        offset = 0 if (pagination.page < 1) else (pagination.page - 1) * pagination.size
        limit = pagination.size

        organizations, total_count = await self.repo.get_organizations_paginated(
            offset, limit, conditions, pagination
        )

        return OrganizationListSchema(
            organizations=organizations,
            pagination=PaginationResponseSchema(
                total=total_count,
                page=pagination.page,
                size=pagination.size,
                total_pages=calculate_total_pages(total_count, pagination.size),
            ),
        )

    @service_handler
    async def get_organization_types(self) -> List[OrganizationTypeSchema]:
        """handles fetching all organization types"""
        result = await self.repo.get_organization_types()

        types = [OrganizationTypeSchema.model_validate(types) for types in result]

        if len(types) == 0:
            raise DataNotFoundException("No organization types found")

        return types

    @service_handler
    async def get_organization_names(
        self,
        order_by=("name", "asc"),
        statuses: List[str] = None,
        org_type_filter: str = "fuel_supplier",
        org_filters: Dict[str, List[str]] | None = None,
    ) -> List[OrganizationSummaryResponseSchema]:
        """
        Fetches all organization names and their detailed information, formatted as per OrganizationSummaryResponseSchema.

        Parameters:
            order_by (tuple): Tuple containing the field name to sort by and the direction ('asc' or 'desc').
            statuses (List[str]): List of statuses to filter by. If None, returns all organizations.

        Returns:
            List[OrganizationSummaryResponseSchema]: List of organizations with their summary information.
        """
        conditions = []

        if statuses:
            status_enums = [
                OrgStatusEnum(status)
                for status in statuses
                if status in [e.value for e in OrgStatusEnum]
            ]
            if status_enums:
                conditions.append(OrganizationStatus.status.in_(status_enums))

        organization_data = await self.repo.get_organization_names(
            conditions, order_by, org_type_filter, org_filters
        )

        return [
            OrganizationSummaryResponseSchema(
                organization_id=org["organization_id"],
                name=org["name"],
                operating_name=org["operating_name"],
                total_balance=org["total_balance"],
                reserved_balance=org["reserved_balance"],
                org_status=org["status"],
                org_type=org.get("org_type"),
                org_types=org.get("org_types"),
            )
            for org in organization_data
        ]

    @service_handler
    async def get_externally_registered_organizations(
        self, org_id: int
    ) -> List[OrganizationSummaryResponseSchema]:
        """handles getting a list of organizations excluding the current organization"""
        conditions = [
            Organization.org_status.has(status="Registered"),
            Organization.organization_id != org_id,
        ]
        results = await self.repo.get_externally_registered_organizations(conditions)

        organizations = [
            OrganizationSummaryResponseSchema.model_validate(organization)
            for organization in results
        ]

        if not organizations:
            raise DataNotFoundException("No externally registered organizations found")

        return organizations

    @service_handler
    async def get_organization_statuses(self):
        """handles fetching all organization statuses"""
        statuses = await self.repo.get_organization_statuses()

        if len(statuses) == 0:
            raise DataNotFoundException("No organization statuses found")

        return statuses

    @service_handler
    async def calculate_total_balance(self, organization_id: int) -> int:
        """
        Calculates the total balance for a given organization.
        """
        return await self.transaction_repo.calculate_total_balance(organization_id)

    @service_handler
    async def calculate_reserved_balance(self, organization_id: int) -> int:
        """
        Calculates the reserved balance for a given organization.
        """
        return await self.transaction_repo.calculate_reserved_balance(organization_id)

    @service_handler
    async def calculate_available_balance(self, organization_id: int) -> int:
        """
        Calculates the available balance for a given organization by subtracting the reserved balance from the total balance.
        """
        return await self.transaction_repo.calculate_available_balance(organization_id)

    @service_handler
    async def lock_balance(self, organization_id: int) -> None:
        """
        Serializes this organization's balance changes until the request's
        transaction ends. Take it before reading a balance that decides a write.
        """
        await self.transaction_repo.lock_organization_balance(organization_id)

    @service_handler
    async def adjust_balance(
        self,
        transaction_action: TransactionActionEnum,
        compliance_units: int,
        organization_id: int,
    ) -> Transaction:
        """
        Adjusts an organization's balance based on the transaction action.

        Validates the transaction against the organization's current balances before proceeding.
        It raises an error if the requested action violates balance constraints (e.g., attempting to reserve more than the available balance).
        The organization's balance lock is held from the check through the
        insert, so concurrent requests cannot overspend.
        """
        if compliance_units == 0:
            raise ValueError("Compliance units cannot be zero.")

        await self.transaction_repo.lock_organization_balance(organization_id)
        available_balance = await self.calculate_available_balance(organization_id)
        reserved_balance = await self.calculate_reserved_balance(organization_id)

        if transaction_action == TransactionActionEnum.Reserved:
            if compliance_units < 0 and abs(compliance_units) > available_balance:
                raise ValueError("Reserve amount cannot exceed available balance.")
        elif transaction_action == TransactionActionEnum.Released:
            if abs(compliance_units) > reserved_balance:
                raise ValueError("Release amount cannot exceed reserved balance.")
        elif (
            transaction_action == TransactionActionEnum.Adjustment
            and compliance_units < 0
        ):
            if abs(compliance_units) > available_balance:
                raise ValueError("Cannot decrement available balance below zero.")

        new_transaction = await self.transaction_repo.create_transaction(
            transaction_action, compliance_units, organization_id
        )

        return new_transaction

    @service_handler
    async def get_allocation_agreement_analytics(
        self, organization_id: int
    ) -> AllocationAgreementAnalyticsResponseSchema:
        data = await self.repo.get_allocation_agreement_analytics(organization_id)
        return AllocationAgreementAnalyticsResponseSchema.model_validate(data)

    @service_handler
    async def search_organization_details(
        self, search_query: str
    ) -> List[OrganizationDetailsSchema]:
        """
        Get organizations matching the transaction partner query.
        The organization details include name, full address, email, and phone.
        """
        organizations = await self.repo.search_organizations_by_name(search_query)

        return [
            {
                "name": org.name,
                "address": " ".join(
                    part
                    for part in [
                        org.org_address.street_address,
                        org.org_address.address_other,
                        org.org_address.city,
                        org.org_address.province_state,
                        org.org_address.country,
                        org.org_address.postalCode_zipCode,
                    ]
                    if part
                ),
                "email": org.email,
                "phone": org.phone,
            }
            for org in organizations
        ]
