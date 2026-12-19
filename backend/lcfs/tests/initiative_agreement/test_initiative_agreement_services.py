from datetime import date, datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from lcfs.db.models import Organization
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    RECORD_KIND_AGREEMENT,
    RECORD_KIND_LEGACY_AWARD,
    InitiativeAgreement,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreementStatus import (
    InitiativeAgreementStatusEnum,
    InitiativeAgreementStatus,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.initiative_agreement.schema import (
    InitiativeAgreementCreateSchema,
    InitiativeAgreementSchema,
    InitiativeAgreementUpdateSchema,
)
from lcfs.web.api.initiative_agreement.services import (
    InitiativeAgreementServices,
)
from lcfs.web.api.internal_comment.services import InternalCommentService
from lcfs.web.exception.exceptions import DataNotFoundException


@pytest.fixture
def mock_repo():
    repo = MagicMock()
    repo.get_initiative_agreement_by_id = AsyncMock()
    repo.get_initiative_agreement_status_by_name = AsyncMock()
    repo.create_initiative_agreement = AsyncMock()
    repo.update_initiative_agreement = AsyncMock()
    repo.add_initiative_agreement_history = AsyncMock()
    repo.update_initiative_agreement_history = AsyncMock()
    repo.refresh_initiative_agreement = AsyncMock()
    return repo


@pytest.fixture
def mock_org_service():
    service = MagicMock()
    service.adjust_balance = AsyncMock()
    return service


@pytest.fixture
def mock_internal_comment_service():
    service = MagicMock(spec=InternalCommentService)
    service.create_internal_comment = AsyncMock()
    return service


@pytest.fixture
def mock_request(mock_user_profile):
    mock_user_profile.role_names = [RoleEnum.DIRECTOR]
    request = MagicMock()
    request.user = mock_user_profile
    return request


@pytest.fixture
def service(mock_repo, mock_org_service, mock_internal_comment_service, mock_request):
    return InitiativeAgreementServices(
        repo=mock_repo,
        org_service=mock_org_service,
        internal_comment_service=mock_internal_comment_service,
        request=mock_request,
    )


@pytest.mark.anyio
async def test_get_initiative_agreement(service, mock_repo):
    mock_agreement = InitiativeAgreement(
        initiative_agreement_id=1,
        record_kind=RECORD_KIND_LEGACY_AWARD,
        compliance_units=150,
        to_organization_id=3,
        to_organization=Organization(name="name", organization_id=3),
        current_status=InitiativeAgreementStatus(
            status="Status", initiative_agreement_status_id=1
        ),
        create_date=datetime.now(),
    )
    mock_repo.get_initiative_agreement_by_id.return_value = mock_agreement

    result = await service.get_initiative_agreement(1)

    assert isinstance(result, InitiativeAgreementSchema)
    mock_repo.get_initiative_agreement_by_id.assert_called_once_with(1)


@pytest.mark.anyio
@pytest.mark.anyio
async def test_create_initiative_agreement(service, mock_repo, mock_request):
    # Mock status for the initiative agreement
    mock_status = MagicMock(status=InitiativeAgreementStatusEnum.Recommended)
    mock_repo.get_initiative_agreement_status_by_name.return_value = mock_status

    # Create a mock initiative agreement with serializable fields
    mock_initiative_agreement = MagicMock(spec=InitiativeAgreement)
    mock_initiative_agreement.initiative_agreement_id = 1
    mock_initiative_agreement.current_status.status = "Recommended"
    mock_initiative_agreement.to_organization_id = 3

    # Mock return value of create_initiative_agreement
    mock_repo.create_initiative_agreement.return_value = mock_initiative_agreement

    # Create input data
    create_data = InitiativeAgreementCreateSchema(
        compliance_units=150,
        current_status="Recommended",
        transaction_effective_date=datetime.now().date(),
        to_organization_id=3,
        gov_comment="Initial setup of the initiative agreement.",
        internal_comment=None,
    )

    # Mock _perform_notification_call to isolate it
    service._perform_notification_call = AsyncMock()

    # Call the service method
    result = await service.create_initiative_agreement(create_data)

    # Assertions
    assert result == mock_initiative_agreement
    mock_repo.create_initiative_agreement.assert_called_once()
    service._perform_notification_call.assert_called_once_with(
        mock_initiative_agreement
    )


@pytest.mark.anyio
async def test_update_initiative_agreement(service, mock_repo, mock_request):
    mock_agreement = InitiativeAgreement(
        initiative_agreement_id=1,
        record_kind=RECORD_KIND_LEGACY_AWARD,
        compliance_units=150,
        to_organization_id=3,
        to_organization=Organization(name="name", organization_id=3),
        current_status=InitiativeAgreementStatus(
            status="Status", initiative_agreement_status_id=1
        ),
        create_date=datetime.now(),
    )
    mock_status = MagicMock(status=InitiativeAgreementStatusEnum.Approved)
    mock_repo.get_initiative_agreement_by_id.return_value = mock_agreement
    mock_repo.get_initiative_agreement_status_by_name.return_value = mock_status
    mock_repo.update_initiative_agreement.return_value = mock_agreement
    service.notfn_service = AsyncMock()

    update_data = InitiativeAgreementUpdateSchema(
        initiative_agreement_id=1,
        compliance_units=150,
        current_status="Approved",
        transaction_effective_date=datetime.now().date(),
        to_organization_id=3,
        gov_comment="Updated initiative agreement.",
    )

    result = await service.update_initiative_agreement(update_data)

    assert isinstance(result, InitiativeAgreementSchema)
    mock_repo.update_initiative_agreement.assert_called_once()


@pytest.mark.anyio
async def test_update_initiative_agreement_rejects_management_records(
    service, mock_repo
):
    mock_repo.get_initiative_agreement_by_id.return_value = MagicMock(
        record_kind=RECORD_KIND_AGREEMENT
    )
    update_data = InitiativeAgreementUpdateSchema(
        initiative_agreement_id=1,
        compliance_units=150,
        current_status="Draft",
        to_organization_id=3,
    )

    with pytest.raises(DataNotFoundException):
        await service.update_initiative_agreement(update_data)
    mock_repo.update_initiative_agreement.assert_not_called()


@pytest.mark.anyio
async def test_director_approve_initiative_agreement(
    service, mock_repo, mock_org_service, mock_request
):
    mock_agreement = InitiativeAgreement(
        initiative_agreement_id=1,
        compliance_units=150,
        to_organization_id=3,
        to_organization=Organization(name="name", organization_id=3),
        current_status=InitiativeAgreementStatus(
            status="Status", initiative_agreement_status_id=1
        ),
        create_date=datetime.now(),
    )

    await service.director_approve_initiative_agreement(mock_agreement)

    mock_org_service.adjust_balance.assert_called_once()
    mock_repo.refresh_initiative_agreement.assert_called_once_with(mock_agreement)


@pytest.mark.anyio
async def test_non_director_approve_initiative_agreement(
    service, mock_repo, mock_org_service, mock_request
):
    service.request.user.role_names = [RoleEnum.SUPPLIER]

    mock_agreement = InitiativeAgreement(
        initiative_agreement_id=1,
        compliance_units=150,
        to_organization_id=3,
        to_organization=Organization(name="name", organization_id=3),
        current_status=InitiativeAgreementStatus(
            status="Status", initiative_agreement_status_id=1
        ),
        create_date=datetime.now(),
    )

    mock_request.user.user_roles = []

    with pytest.raises(HTTPException):
        await service.director_approve_initiative_agreement(mock_agreement)


class _EveningInVancouver(datetime):
    """datetime whose now() is March 31, 2026 at 5:30 PM PDT."""

    @classmethod
    def now(cls, tz=None):
        moment = datetime(2026, 4, 1, 0, 30, tzinfo=timezone.utc)
        return moment.astimezone(tz) if tz else moment.replace(tzinfo=None)


@pytest.mark.anyio
async def test_director_approve_stamps_pacific_date_when_blank(service, monkeypatch):
    """
    A blank effective date takes the approval's Pacific date. At 5:30 PM PDT
    on March 31 it is already April 1 in UTC, which would put the agreement
    in the next compliance period.
    """
    monkeypatch.setattr(
        "lcfs.web.api.initiative_agreement.services.datetime", _EveningInVancouver
    )
    agreement = InitiativeAgreement(
        initiative_agreement_id=1,
        compliance_units=150,
        to_organization_id=3,
        to_organization=Organization(name="name", organization_id=3),
    )

    await service.director_approve_initiative_agreement(agreement)

    assert agreement.transaction_effective_date == date(2026, 3, 31)
