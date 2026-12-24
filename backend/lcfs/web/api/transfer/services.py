import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional
from zoneinfo import ZoneInfo

import structlog
from fastapi import Depends, HTTPException, status

from lcfs.db.models import UserProfile
from lcfs.db.models.transaction.Transaction import TransactionActionEnum
from lcfs.db.models.transfer.Transfer import Transfer, TransferRecommendationEnum
from lcfs.db.models.transfer.TransferCategory import TransferCategoryEnum
from lcfs.db.models.transfer.TransferComment import TransferCommentSourceEnum
from lcfs.db.models.transfer.TransferStatus import TransferStatusEnum
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.notification.schema import (
    TRANSFER_STATUS_NOTIFICATION_MAPPER,
    NotificationMessageSchema,
    NotificationRequestSchema,
)
from lcfs.web.api.notification.services import NotificationService
from lcfs.web.api.organizations.repo import OrganizationsRepository
from lcfs.web.api.organizations.services import OrganizationsService
from lcfs.web.api.role.schema import user_has_roles
from lcfs.web.api.transaction.repo import TransactionRepository
from lcfs.web.api.transfer.repo import TransferRepository
from lcfs.web.api.transfer.schema import (
    CreateTransferHistorySchema,
    TransferCommentSchema,
    TransferCreateSchema,
    TransferSchema,
)
from lcfs.web.api.transfer.validation import TransferValidation
from lcfs.web.api.transfer.workflow import (
    PARTY_FROM,
    PARTY_GOVERNMENT,
    PARTY_TO,
    ensure_transfer_transition,
)
from lcfs.web.core.decorators import service_handler
from lcfs.web.core.ownership import ensure_matches
from lcfs.web.exception.exceptions import DataNotFoundException, ServiceException

logger = structlog.get_logger(__name__)

# The fields a sending organization chooses for a new transfer. Status,
# category, recommendation, ledger links and IDs are set by the server.
TRANSFER_CREATE_FIELDS = {
    "from_organization_id",
    "to_organization_id",
    "agreement_date",
    "quantity",
    "price_per_unit",
}

# Each side of a transfer writes only its own comment.
PARTY_COMMENTS = {
    PARTY_FROM: ("from_org_comment", TransferCommentSourceEnum.FROM_ORG),
    PARTY_TO: ("to_org_comment", TransferCommentSourceEnum.TO_ORG),
    PARTY_GOVERNMENT: ("gov_comment", TransferCommentSourceEnum.GOVERNMENT),
}

# The moves that set the analyst's recommendation. The workflow table
# decides who may make them.
RECOMMENDATION_MOVES = {
    (TransferStatusEnum.Submitted, TransferStatusEnum.Recommended),
    (TransferStatusEnum.Recommended, TransferStatusEnum.Recommended),
}


def _enum_value(value):
    return getattr(value, "value", value)


GOVERNMENT_ROLES = {
    RoleEnum.GOVERNMENT,
    RoleEnum.ADMINISTRATOR,
    RoleEnum.ANALYST,
    RoleEnum.COMPLIANCE_MANAGER,
    RoleEnum.DIRECTOR,
}


def _is_government_user(user: UserProfile) -> bool:
    return bool(GOVERNMENT_ROLES.intersection(getattr(user, "role_names", []) or []))


class TransferServices:
    def __init__(
        self,
        validate: TransferValidation = Depends(TransferValidation),
        repo: TransferRepository = Depends(TransferRepository),
        org_repo: OrganizationsRepository = Depends(OrganizationsRepository),
        org_service: OrganizationsService = Depends(OrganizationsService),
        transaction_repo: TransactionRepository = Depends(TransactionRepository),
        notfn_service: NotificationService = Depends(NotificationService),
    ) -> None:
        self.validate = validate
        self.repo = repo
        self.org_repo = org_repo
        self.org_service = org_service
        self.transaction_repo = transaction_repo
        self.notfn_service = notfn_service

    @service_handler
    async def get_all_transfers(self, user: UserProfile) -> List[TransferSchema]:
        """Fetches transfer records visible to the requesting user.

        Government users receive all transfers. Supplier users receive only
        transfers involving their own organization.
        """
        organization_id = None
        if not user_has_roles(user, [RoleEnum.GOVERNMENT]):
            if not user.organization:
                raise HTTPException(status_code=403, detail="Forbidden resource")
            organization_id = user.organization.organization_id

        transfers = await self.repo.get_all_transfers(organization_id)
        result_list = []
        for t in transfers:
            # Convert to schema
            transfer_schema = TransferSchema.model_validate(t)
            if not _is_government_user(user):
                transfer_schema.recommendation = None
            # Sort the existing comments by create_date
            sorted_comments = sorted(
                t.transfer_comments, key=lambda c: c.create_date or datetime.min
            )
            transfer_schema.comments = [
                TransferCommentSchema.model_validate(c) for c in sorted_comments
            ]
            result_list.append(transfer_schema)
        return result_list

    @staticmethod
    def _status_hidden_from(transfer, user, is_government_viewer: bool) -> bool:
        """
        Whether the transfer's status is one this viewer's lists leave out,
        by the visibility flags on transfer_status (#5231). Government sees
        a transfer only once it has been submitted to it, so never a Draft,
        Sent, Declined or Deleted one; the receiving organization never sees
        the sender's Draft.
        """
        status = transfer.current_status
        if is_government_viewer:
            return not status.visible_to_government
        # The organization as TransferValidation.get_transfer reads it.
        organization = getattr(user, "organization", None)
        organization_id = organization.organization_id if organization else None
        if (
            organization_id is not None
            and transfer.to_organization_id == organization_id
        ):
            return not status.visible_to_transferee
        return False

    @service_handler
    async def get_transfer(self, user: UserProfile, transfer_id: int) -> TransferSchema:
        """Fetches a single transfer by its ID and converts it to a Pydantic model."""
        transfer = await self.repo.get_transfer_by_id(transfer_id)
        # Check if the current viewer is a gov user
        is_government_viewer = user_has_roles(user, [RoleEnum.GOVERNMENT])
        is_internal_viewer = _is_government_user(user)
        if not transfer or (
            self._status_hidden_from(transfer, user, is_government_viewer)
            or (
                transfer.current_status.status == TransferStatusEnum.Rescinded
                and not any(
                    history.transfer_status.status == TransferStatusEnum.Submitted
                    and history.create_date < transfer.update_date
                    for history in transfer.transfer_history
                )
            )
        ):
            raise DataNotFoundException(f"Transfer with ID {transfer_id} not found")

        transfer_view = TransferSchema.model_validate(transfer)
        if not is_internal_viewer:
            transfer_view.recommendation = None

        # Gather the comments from the new transfer_comment table
        sorted_comments = sorted(
            transfer.transfer_comments, key=lambda c: c.create_date
        )

        # Build the final list of comment schemas
        final_comments = []
        for c in sorted_comments:
            comment_schema = TransferCommentSchema.model_validate(c)

            # 1) If created_by is null/empty, fallback to org name or Government
            if not comment_schema.created_by:
                if c.comment_source == TransferCommentSourceEnum.FROM_ORG:
                    comment_schema.created_by_org = transfer.from_organization.name
                elif c.comment_source == TransferCommentSourceEnum.TO_ORG:
                    comment_schema.created_by_org = transfer.to_organization.name
                else:
                    # c.comment_source == TransferCommentSourceEnum.GOVERNMENT
                    comment_schema.created_by_org = "Government of British Columbia"

            # 2) If the comment source is GOV, and the viewer is not gov,
            #    we hide the actual name.
            if (
                c.comment_source == TransferCommentSourceEnum.GOVERNMENT
                and not is_government_viewer
            ):
                comment_schema.created_by = None

            final_comments.append(comment_schema)

        transfer_view.comments = final_comments

        # Hide Recommended status to organizations or if the transfer is returned to analyst by the director and it is in Submitted status
        if (
            user.organization is not None
            or transfer_view.current_status.status == TransferStatusEnum.Submitted.value
        ):
            if (
                transfer_view.current_status.status
                == TransferStatusEnum.Recommended.value
            ):
                transfer_view.current_status = (
                    await self.repo.get_transfer_status_by_name(
                        TransferStatusEnum.Submitted.value
                    )
                )
            transfer_view.transfer_history = list(
                filter(
                    lambda history: history.transfer_status.status
                    != TransferStatusEnum.Recommended.value,
                    transfer_view.transfer_history,
                )
            )

        return transfer_view

    @service_handler
    async def create_transfer(
        self, transfer_data: TransferCreateSchema, user: UserProfile
    ) -> TransferSchema:
        """
        Handles creating a transfer, including creating a comment and any necessary
        preprocessing. This method fetches organization instances and creates a new
        transfer record along with a comment (if provided). If any part of the process
        fails due to missing data or database issues, appropriate exceptions are raised
        and handled by the @service_handler decorator.
        """
        party = ensure_transfer_transition(user, None, transfer_data.current_status)

        transfer = Transfer(**transfer_data.model_dump(include=TRANSFER_CREATE_FIELDS))
        current_status = await self.repo.get_transfer_status_by_name(
            transfer_data.current_status
        )

        transfer.current_status = current_status
        if current_status.status == TransferStatusEnum.Sent:
            await self.sign_and_send_from_supplier(transfer, user)

        transfer = await self.repo.create_transfer(transfer)
        await self._save_party_comment(transfer.transfer_id, party, transfer_data, user)

        # Add a new transfer history record if the status has changed
        await self.repo.add_transfer_history(
            CreateTransferHistorySchema(
                transfer_history_id=None,
                transfer_id=transfer.transfer_id,
                transfer_status_id=current_status.transfer_status_id,
                user_profile_id=user.user_profile_id,
                display_name=(f"{user.first_name} {user.last_name}"),
            )
        )
        await self._perform_notification_call(transfer, current_status.status, user)
        return transfer

    @service_handler
    async def update_transfer(
        self, transfer_data: TransferCreateSchema, user: UserProfile
    ) -> Transfer:
        """Updates an existing transfer record with new data."""
        new_status = await self.repo.get_transfer_status_by_name(
            transfer_data.current_status
        )
        # Lock the row first: two concurrent moves (a double-clicked Sign and
        # send, say) must not both act on the same starting status.
        transfer = await self.repo.get_transfer_by_id(
            transfer_data.transfer_id, for_update=True
        )

        if not transfer:
            raise DataNotFoundException(
                f"Transfer with id {transfer_data.transfer_id} not found"
            )

        # Authorize against the stored transfer: the caller's side comes from
        # its counterparties, and the move from its current status. The body's
        # organizations must be the stored ones; only a draft's recipient can
        # still change.
        party = ensure_transfer_transition(user, transfer, transfer_data.current_status)
        current_status = transfer.current_status.status
        ensure_matches(
            transfer.from_organization_id,
            transfer_data.from_organization_id,
            field="fromOrganizationId",
        )
        is_transfer_user = user_has_roles(user, [RoleEnum.TRANSFER])
        if (
            current_status == TransferStatusEnum.Draft
            and transfer_data.current_status == TransferStatusEnum.Sent
            and not is_transfer_user
        ):
            stored_agreement_date = (
                transfer.agreement_date.date()
                if isinstance(transfer.agreement_date, datetime)
                else transfer.agreement_date
            )
            stored_price = (
                Decimal(str(transfer.price_per_unit))
                if transfer.price_per_unit is not None
                else None
            )
            reviewed_price = (
                Decimal(str(transfer_data.price_per_unit))
                if transfer_data.price_per_unit is not None
                else None
            )
            if (
                transfer_data.agreement_date,
                transfer_data.quantity,
                reviewed_price,
            ) != (stored_agreement_date, transfer.quantity, stored_price):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "The transfer draft changed after review. Reload it and "
                        "confirm the current terms before sending."
                    ),
                )
        if (
            transfer.current_status.status == TransferStatusEnum.Draft
            and not is_transfer_user
        ):
            ensure_matches(
                transfer.to_organization_id,
                transfer_data.to_organization_id,
                field="toOrganizationId",
            )
        if transfer.current_status.status != TransferStatusEnum.Draft:
            ensure_matches(
                transfer.to_organization_id,
                transfer_data.to_organization_id,
                field="toOrganizationId",
            )

        # Check if the new status is different from the current status of the transfer
        status_has_changed = transfer.current_status != new_status
        re_recommended = (
            any(
                history.transfer_status.status == TransferStatusEnum.Recommended
                for history in transfer.transfer_history
            )
            and new_status.status == TransferStatusEnum.Recommended
        )
        # if the transfer status is Draft or Sent then update all the fields within the transfer
        if is_transfer_user and transfer_data.current_status in [
            TransferStatusEnum.Draft,
            TransferStatusEnum.Sent,
        ]:
            # Only update certain fields if the status is Draft or changing to Sent
            if (
                status_has_changed
                or transfer_data.current_status == TransferStatusEnum.Draft
            ):
                transfer.to_organization_id = transfer_data.to_organization_id
                transfer.agreement_date = transfer_data.agreement_date
                transfer.quantity = transfer_data.quantity
                transfer.price_per_unit = transfer_data.price_per_unit
                if transfer_data.current_status == TransferStatusEnum.Draft:
                    await self._ensure_registered_for_transfer(transfer)

        await self._save_party_comment(transfer.transfer_id, party, transfer_data, user)

        # if the transfer is returned back to analyst by the director then don't store the history.
        if (
            new_status.status == TransferStatusEnum.Submitted
            and transfer.current_status.status == TransferStatusEnum.Recommended
        ) or re_recommended:
            status_has_changed = False
        self._apply_recommendation(transfer, party, current_status, transfer_data)
        # Update existing history record
        if re_recommended:
            transfer.current_status = await self.repo.update_transfer_history(
                transfer_id=transfer.transfer_id,
                transfer_status_id=new_status.transfer_status_id,
                user_profile_id=user.user_profile_id,
            )
        # Update transfer history and handle status-specific actions if the status has changed
        if status_has_changed:
            logger.info(f"Status change: \
                  {transfer.current_status.status} -> {new_status.status}")

            # Matching the current status with enums directly is safer if they are comparable
            if new_status.status == TransferStatusEnum.Sent:
                # Revalidate registration when a saved draft is signed. A signer
                # without the Transfer role does not enter the field-update block.
                await self._ensure_registered_for_transfer(transfer)
                await self.sign_and_send_from_supplier(transfer, user)
            elif new_status.status == TransferStatusEnum.Recorded:
                await self.director_record_transfer(transfer, user)
            elif new_status.status in [
                TransferStatusEnum.Declined,
                TransferStatusEnum.Rescinded,
                TransferStatusEnum.Refused,
            ]:
                await self.cancel_transfer(transfer)

            new_status = await self.repo.get_transfer_status_by_name(
                transfer_data.current_status
            )
            # Add a new transfer history record to reflect the status change
            await self.repo.add_transfer_history(
                CreateTransferHistorySchema(
                    transfer_history_id=None,
                    transfer_id=transfer_data.transfer_id,
                    transfer_status_id=new_status.transfer_status_id,
                    user_profile_id=user.user_profile_id,
                    display_name=user.first_name + " " + user.last_name,
                )
            )

        # Finally, update the transfer's status and save the changes
        transfer.current_status = new_status
        transfer_result = await self.repo.update_transfer(transfer)
        await self._perform_notification_call(
            transfer,
            status=(
                new_status.status
                if status_has_changed or re_recommended
                else "Return to analyst"
            ),
            user=user,
        )
        return transfer_result

    async def _save_party_comment(
        self,
        transfer_id: int,
        party: str,
        transfer_data: TransferCreateSchema,
        user: UserProfile,
    ) -> None:
        """Save the caller's own comment; other sides' comment fields are ignored.

        The transfer page sends every comment field back, so the other
        sides' fields arrive holding their stored text and are not errors.
        """
        field, comment_source = PARTY_COMMENTS[party]
        comment = getattr(transfer_data, field)
        if comment is None:
            return
        await self.repo.upsert_transfer_comment(
            transfer_id=transfer_id,
            comment=comment,
            comment_source=comment_source,
            author=getattr(user, "keycloak_username", None),
        )

    @staticmethod
    def _apply_recommendation(
        transfer: Transfer,
        party: str,
        current_status: TransferStatusEnum,
        transfer_data: TransferCreateSchema,
    ) -> None:
        """Set the recommendation only on the moves that recommend.

        The page sends the stored recommendation back on every move, so an
        unchanged value is not a write. A change from an organization is
        refused; on any other government move the stored value is kept.
        """
        requested = _enum_value(transfer_data.recommendation)
        if not requested or requested == _enum_value(transfer.recommendation):
            return
        if (current_status, transfer_data.current_status) in RECOMMENDATION_MOVES:
            transfer.recommendation = TransferRecommendationEnum(requested)
            return
        if party != PARTY_GOVERNMENT:
            raise HTTPException(
                status_code=403,
                detail="Only the government analyst can set the recommendation.",
            )

    async def _ensure_registered_for_transfer(self, transfer: Transfer) -> None:
        for organization_id in (
            transfer.from_organization_id,
            transfer.to_organization_id,
        ):
            if not await self.org_repo.is_registered_for_transfer(organization_id):
                raise HTTPException(
                    status_code=403,
                    detail="Both organizations must be registered for transfers.",
                )

    async def _perform_notification_call(
        self,
        transfer: TransferSchema,
        status: TransferStatusEnum,
        user: UserProfile,
    ):
        """Send notifications based on the current status of the transfer."""
        notifications = TRANSFER_STATUS_NOTIFICATION_MAPPER.get(status)
        status_val = (
            status.value if isinstance(status, TransferStatusEnum) else status
        ).lower()
        organization_ids = []
        if status in [
            TransferStatusEnum.Submitted,
            TransferStatusEnum.Recommended,
            TransferStatusEnum.Declined,
        ]:
            organization_ids = [transfer.from_organization.organization_id]
        elif status in [
            TransferStatusEnum.Sent,
            TransferStatusEnum.Rescinded,
        ]:
            organization_ids = [transfer.to_organization.organization_id]
        elif status in [
            TransferStatusEnum.Recorded,
            TransferStatusEnum.Refused,
        ]:
            organization_ids = [
                transfer.to_organization.organization_id,
                transfer.from_organization.organization_id,
            ]
        message_data = {
            "service": "Transfer",
            "id": transfer.transfer_id,
            "transactionId": (
                transfer.from_transaction.transaction_id
                if getattr(transfer, "from_transaction", None)
                else None
            ),
            "status": status_val,
            "fromOrganizationId": transfer.from_organization.organization_id,
            "fromOrganization": transfer.from_organization.name,
            "toOrganizationId": transfer.to_organization.organization_id,
            "toOrganization": transfer.to_organization.name,
        }
        type = f"Transfer {status_val}"
        if status_val == "sent":
            type = "Transfer received"
        elif status_val == "return to analyst":
            type = "Transfer returned"
        for org_id in organization_ids:
            notification_data = NotificationMessageSchema(
                type=type,
                related_transaction_id=f"CT{transfer.transfer_id}",
                message=json.dumps(message_data),
                related_organization_id=org_id,
                origin_user_profile_id=user.user_profile_id,
            )
            if notifications and isinstance(notifications, list):
                await self.notfn_service.send_notification(
                    NotificationRequestSchema(
                        notification_types=notifications,
                        notification_data=notification_data,
                    )
                )

    async def sign_and_send_from_supplier(self, transfer: Transfer, user: UserProfile):
        """Create reserved transaction to reserve compliance units for sending organization."""
        has_signing_role = user_has_roles(
            user, [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY]
        )
        if not has_signing_role:
            raise HTTPException(status_code=403, detail="Forbidden.")

        from_transaction = await self.org_service.adjust_balance(
            transaction_action=TransactionActionEnum.Reserved,
            compliance_units=-transfer.quantity,  # Negative quantity for sending org
            organization_id=transfer.from_organization_id,
        )
        transfer.from_transaction = from_transaction

    async def director_record_transfer(self, transfer: Transfer, user: UserProfile):
        """Confirm transaction for sending organization and create new transaction for receiving org."""
        has_director_role = user_has_roles(
            user, [RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR]
        )

        if not has_director_role:
            raise HTTPException(status_code=403, detail="Forbidden.")

        if transfer.from_transaction is None:
            raise ServiceException(f"From transaction not found for transfer \
                                   {transfer.transfer_id}. Contact support.")

        # Confirm transaction of sending organization
        confirm_result = await self.transaction_repo.confirm_transaction(
            transfer.from_transaction_id,
            organization_id=transfer.from_organization_id,
        )

        if not confirm_result:
            raise ServiceException(
                f"Failed to confirm transaction \
                                   {transfer.from_transaction_id} for transfer {transfer.transfer_id}. Update cancelled."
            )

        await self.repo.refresh_transfer(transfer)

        if transfer.transfer_category is None or not hasattr(
            transfer.transfer_category, "category"
        ):
            today = datetime.now(timezone.utc)
            agreement_dt = datetime.combine(
                transfer.agreement_date, datetime.min.time(), tzinfo=timezone.utc
            )
            diff_seconds = today.timestamp() - agreement_dt.timestamp()
            # Define approximate thresholds in seconds
            ONE_DAY = 24 * 60 * 60
            SIX_MONTHS = 6 * 30 * ONE_DAY
            ONE_YEAR = 365 * ONE_DAY

            category = "A"
            if (diff_seconds >= SIX_MONTHS) and (diff_seconds < ONE_YEAR):
                category = "B"
            elif diff_seconds >= ONE_YEAR:
                category = "C"

            updated_transfer = await self.update_category(
                transfer.transfer_id, category
            )
            updated_transfer.is_a1_category = category == "A" and self.is_a1_transfer(
                transfer
            )
            # Store the Pacific calendar date the director clicked "Record"
            # (matches IA/admin_adjustment convention and avoids UTC→PT date shifts
            # on late-evening records near compliance period boundaries).
            updated_transfer.transaction_effective_date = datetime.now(
                ZoneInfo("America/Vancouver")
            ).date()
        else:
            transfer.is_a1_category = (
                transfer.transfer_category.category == TransferCategoryEnum.A
                or transfer.transfer_category.category == TransferCategoryEnum.A.value
            ) and self.is_a1_transfer(transfer)
            # A pre-assigned category (e.g. zero-dollar Category D) skips the
            # auto-categorization above, so stamp the recorded date here too —
            # summary Lines 12/13 filter transfers by this date.
            if transfer.transaction_effective_date is None:
                transfer.transaction_effective_date = datetime.now(
                    ZoneInfo("America/Vancouver")
                ).date()

        # Create new transaction for receiving organization
        to_transaction = await self.org_service.adjust_balance(
            transaction_action=TransactionActionEnum.Adjustment,
            compliance_units=transfer.quantity,  # Positive quantity for receiving org
            organization_id=transfer.to_organization_id,
        )
        transfer.to_transaction = to_transaction
        transfer.to_transaction_id = to_transaction.transaction_id

        await self.repo.update_transfer(transfer)
        await self.repo.refresh_transfer(transfer)

    async def cancel_transfer(self, transfer):
        """ "
        Handle the cancellation of a transfer by releasing reserved transactions.
        This method is invoked when a transfer is declined, rescinded, or refused.
        """
        release_result = await self.transaction_repo.release_transaction(
            transfer.from_transaction_id,
            organization_id=transfer.from_organization_id,
        )
        if not release_result:
            raise ServiceException(
                f"Failed to release transaction \
                                   {transfer.from_transaction_id} for transfer {transfer.transfer_id}. Update cancelled."
            )

    def is_valid_category(self, category: str) -> bool:
        return category in (item.value for item in TransferCategoryEnum)

    def is_a1_transfer(self, transfer: Transfer) -> bool:
        if not transfer.agreement_date:
            return False

        agreement_date = (
            transfer.agreement_date.date()
            if isinstance(transfer.agreement_date, datetime)
            else transfer.agreement_date
        )
        record_date = datetime.now(ZoneInfo("America/Vancouver")).date()
        days_to_record = (record_date - agreement_date).days
        return 0 <= days_to_record < 30

    @service_handler
    async def update_category(
        self,
        transfer_id: int,
        category: Optional[str] = None,
        is_a1_category: Optional[bool] = None,
        user: Optional[UserProfile] = None,
        enforce_category_permissions: bool = False,
    ):
        new_category = None

        if category != None:
            valid_category = self.is_valid_category(category)

            if not valid_category:
                raise ServiceException(f"Not a valid category")

            new_category = await self.repo.get_transfer_category_by_name(category)

        transfer = await self.repo.get_transfer_by_id(transfer_id)

        if enforce_category_permissions:
            if user is None:
                raise HTTPException(status_code=403, detail="Forbidden.")

            is_director = user_has_roles(user, [RoleEnum.DIRECTOR])
            is_analyst = user_has_roles(user, [RoleEnum.ANALYST])
            transfer_status = transfer.current_status.status

            if is_director and transfer_status not in (
                TransferStatusEnum.Recorded,
                TransferStatusEnum.Recorded.value,
            ):
                raise HTTPException(
                    status_code=400,
                    detail="Credit category overrides are only allowed for recorded transfers.",
                )
            elif is_analyst and transfer_status not in (
                TransferStatusEnum.Submitted,
                TransferStatusEnum.Submitted.value,
            ):
                raise HTTPException(
                    status_code=400,
                    detail="Analysts can only change credit categories on submitted transfers before recommendation.",
                )
            elif not is_director and not is_analyst:
                raise HTTPException(status_code=403, detail="Forbidden.")
            if is_a1_category and category != TransferCategoryEnum.A.value:
                raise HTTPException(
                    status_code=400,
                    detail="A1 can only be selected with category A.",
                )

        transfer.transfer_category = new_category
        if is_a1_category is not None:
            transfer.is_a1_category = is_a1_category

        await self.repo.update_transfer(transfer)

        return transfer
