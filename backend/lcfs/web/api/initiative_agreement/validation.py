from fastapi import Depends, HTTPException, Request
from starlette import status

from lcfs.db.models.initiative_agreement.InitiativeAgreementStatus import (
    InitiativeAgreementStatusEnum,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.initiative_agreement.schema import (
    InitiativeAgreementSchema,
    InitiativeAgreementCreateSchema,
)
from lcfs.web.api.initiative_agreement.repo import InitiativeAgreementRepository
from lcfs.web.api.initiative_agreement.services import InitiativeAgreementServices
from lcfs.web.api.initiative_agreement.workflow import is_hidden_from
from lcfs.web.api.role.schema import user_has_roles


class InitiativeAgreementValidation:
    def __init__(
        self,
        request: Request = None,
        service: InitiativeAgreementServices = Depends(InitiativeAgreementServices),
        repo: InitiativeAgreementRepository = Depends(InitiativeAgreementRepository),
    ) -> None:
        self.request = request
        self.service = service
        self.repo = repo

    async def validate_initiative_agreement_create(
        self, request, initiative_agreement: InitiativeAgreementCreateSchema
    ):
        try:
            status = InitiativeAgreementStatusEnum(initiative_agreement.current_status)
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail="Initiative agreements can only be created as Draft or Recommended.",
            ) from exc

        if status not in {
            InitiativeAgreementStatusEnum.Draft,
            InitiativeAgreementStatusEnum.Recommended,
        }:
            raise HTTPException(
                status_code=400,
                detail="Initiative agreements can only be created as Draft or Recommended.",
            )

        if status == InitiativeAgreementStatusEnum.Recommended and not user_has_roles(
            request.user, [RoleEnum.ANALYST]
        ):
            raise HTTPException(
                status_code=403,
                detail="Only an analyst can create a recommended initiative agreement.",
            )

    async def validate_initiative_agreement_update(
        self, request, updated_data: InitiativeAgreementSchema
    ):
        # Retrieve the current initiative agreement from the database
        initiative_agreement = await self.service.get_initiative_agreement(
            updated_data.initiative_agreement_id
        )

        # Check if the current status is "Approved"
        current_status = initiative_agreement.current_status.status
        current_status = getattr(current_status, "value", current_status)
        if current_status == InitiativeAgreementStatusEnum.Approved.value:
            raise HTTPException(
                status_code=403,
                detail="Editing an approved initiative agreement is not allowed.",
            )

    async def validate_organization_access(self, initiative_agreement_id: int):
        # Fetch via the repository (not the legacy response schema): agreement
        # management records may have no award-era compliance_units, which the
        # legacy schema rejects.
        initiative_agreement = await self.repo.get_initiative_agreement_by_id(
            initiative_agreement_id
        )
        # Outside government, a draft that government is still preparing
        # (#5553) reads as no agreement at all.
        if not initiative_agreement or is_hidden_from(
            initiative_agreement, self.request.user
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Initiative agreement not found.",
            )

        if user_has_roles(self.request.user, [RoleEnum.GOVERNMENT]):
            return

        # Anyone else must belong to the agreement's organization. An
        # agreement saved before its organization was known (#5186) belongs
        # to no one outside government.
        organization_id = initiative_agreement.to_organization_id
        user_organization_id = (
            self.request.user.organization.organization_id
            if self.request.user.organization
            else None
        )
        if organization_id is None or organization_id != user_organization_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User does not have access to this initiative agreement.",
            )
