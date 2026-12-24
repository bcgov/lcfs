from datetime import date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from lcfs.db.models import UserProfile
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.transfer.Transfer import Transfer, TransferRecommendationEnum
from lcfs.db.models.transfer.TransferComment import TransferCommentSourceEnum
from lcfs.db.models.transfer.TransferStatus import TransferStatus, TransferStatusEnum
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.transfer.schema import TransferCreateSchema, TransferSchema


def _make_mock_transfer(transfer_id=1, from_org_id=1, to_org_id=2):
    """Helper to build a minimal mock Transfer for get_all_transfers tests."""
    mock_transfer = MagicMock(spec=Transfer)
    mock_transfer.transfer_id = transfer_id
    mock_transfer.from_organization = MagicMock()
    mock_transfer.from_organization.organization_id = from_org_id
    mock_transfer.from_organization_id = from_org_id
    mock_transfer.from_organization.name = f"org{from_org_id}"
    mock_transfer.to_organization = MagicMock()
    mock_transfer.to_organization.organization_id = to_org_id
    mock_transfer.to_organization_id = to_org_id
    mock_transfer.to_organization.name = f"org{to_org_id}"
    mock_transfer.current_status = MagicMock(spec=TransferStatus)
    mock_transfer.current_status.transfer_status_id = 1
    mock_transfer.current_status.status = "Draft"
    mock_transfer.current_status.visible_to_transferor = True
    mock_transfer.current_status.visible_to_transferee = True
    mock_transfer.current_status.visible_to_government = True
    mock_category = MagicMock()
    mock_category.transfer_category_id = 123
    mock_category.category = "A"
    mock_transfer.transfer_category = mock_category
    mock_transfer.recommendation = None
    mock_transfer.agreement_date = date.today()
    mock_transfer.quantity = 1
    mock_transfer.price_per_unit = 1.0
    mock_transfer.transfer_comments = []
    return mock_transfer


def _make_govt_user():
    user = MagicMock(spec=UserProfile)
    user.role_names = [RoleEnum.GOVERNMENT]
    user.organization = MagicMock()
    user.organization.organization_id = 99
    return user


def _make_supplier_user(org_id=1):
    user = MagicMock(spec=UserProfile)
    user.role_names = [RoleEnum.SUPPLIER]
    user.organization = MagicMock()
    user.organization.organization_id = org_id
    return user


@pytest.fixture
def dummy_transfer():
    from types import SimpleNamespace

    transfer = SimpleNamespace(
        transfer_id="t1",
        from_organization_id="org1",
        from_transaction=object(),  # non-None so that check passes
        from_transaction_id="ft1",
        transfer_category=SimpleNamespace(),  # No 'category' attribute by default.
        agreement_date=datetime.now(),
        quantity=100,
        to_organization_id="org2",
        to_transaction=None,
        category="Existing",
        transaction_effective_date=None,
    )
    return transfer


@pytest.fixture
def mock_director():
    mock_user = MagicMock(spec=UserProfile)
    mock_user.role_names = [RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR]
    mock_user.first_name = "First Name"
    mock_user.last_name = "Last Name"
    return mock_user


def _make_signer(org_id):
    """A supplier signing authority, the role that sends and accepts."""
    user = MagicMock(spec=UserProfile)
    user.role_names = [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY]
    user.organization_id = org_id
    user.organization = SimpleNamespace(organization_id=org_id)
    user.first_name = "First Name"
    user.last_name = "Last Name"
    return user


@pytest.mark.anyio
async def test_get_all_transfers_government_user_sees_all(
    transfer_service, mock_transfer_repo
):
    """Government user receives all transfers; repo is called with no org filter."""
    mock_transfer = _make_mock_transfer()
    mock_transfer_repo.get_all_transfers.return_value = [mock_transfer]

    govt_user = _make_govt_user()
    result = await transfer_service.get_all_transfers(govt_user)

    mock_transfer_repo.get_all_transfers.assert_called_once_with(None)
    assert len(result) == 1
    assert isinstance(result[0], TransferSchema)
    assert result[0].transfer_id == 1
    assert result[0].from_organization.name == "org1"


@pytest.mark.anyio
async def test_get_all_transfers_supplier_scoped_to_own_org(
    transfer_service, mock_transfer_repo
):
    """Supplier user receives only transfers involving their organization."""
    mock_transfer = _make_mock_transfer(from_org_id=5, to_org_id=6)
    mock_transfer_repo.get_all_transfers.return_value = [mock_transfer]

    supplier_user = _make_supplier_user(org_id=5)
    result = await transfer_service.get_all_transfers(supplier_user)

    mock_transfer_repo.get_all_transfers.assert_called_once_with(5)
    assert len(result) == 1


@pytest.mark.anyio
async def test_get_all_transfers_supplier_without_organization_is_denied(
    transfer_service, mock_transfer_repo
):
    """Supplier user with no organization attribute falls back to no filter."""
    mock_transfer_repo.get_all_transfers.return_value = []

    user = MagicMock(spec=UserProfile)
    user.role_names = [RoleEnum.SUPPLIER]
    user.organization = None

    with pytest.raises(HTTPException) as exc:
        await transfer_service.get_all_transfers(user)

    assert exc.value.status_code == 403
    mock_transfer_repo.get_all_transfers.assert_not_called()


@pytest.mark.anyio
async def test_get_all_transfers_success(transfer_service, mock_transfer_repo):
    """Legacy smoke test: government user gets transfers (no org filter)."""
    mock_transfer = _make_mock_transfer()
    mock_transfer_repo.get_all_transfers.return_value = [mock_transfer]

    govt_user = _make_govt_user()
    result = await transfer_service.get_all_transfers(govt_user)

    assert len(result) == 1
    assert isinstance(result[0], TransferSchema)
    assert result[0].transfer_id == 1
    assert result[0].from_organization.name == "org1"


@pytest.mark.anyio
async def test_transfer_recommendation_is_supplier_masked_and_government_visible(
    transfer_service, mock_transfer_repo
):
    transfer = _make_mock_transfer()
    transfer.recommendation = TransferRecommendationEnum.Record
    mock_transfer_repo.get_all_transfers.return_value = [transfer]

    [supplier_snapshot] = await transfer_service.get_all_transfers(
        _make_supplier_user()
    )
    [government_snapshot] = await transfer_service.get_all_transfers(_make_govt_user())

    assert supplier_snapshot.recommendation is None
    assert government_snapshot.recommendation.value == "Record"


@pytest.mark.anyio
async def test_get_transfer_success(transfer_service, mock_transfer_repo):
    transfer_id = 1

    from_org = Organization(organization_id=1, name="org1")
    to_org = Organization(organization_id=2, name="org2")
    current_status = TransferStatus(
        transfer_status_id=1,
        status=TransferStatusEnum.Submitted,
        visible_to_government=True,
    )

    transfer_obj = Transfer(
        transfer_id=transfer_id,
        from_organization=from_org,
        to_organization=to_org,
        agreement_date=date.today(),
        quantity=1,
        price_per_unit=5.75,
        current_status=current_status,
    )
    # relationship list
    transfer_obj.transfer_comments = []

    mock_transfer_repo.get_transfer_by_id.return_value = transfer_obj

    user = SimpleNamespace(role_names=[RoleEnum.GOVERNMENT], organization=None)
    result = await transfer_service.get_transfer(user, transfer_id)
    assert result.transfer_id == transfer_id
    assert isinstance(result, TransferSchema)
    mock_transfer_repo.get_transfer_by_id.assert_called_once_with(transfer_id)


@pytest.mark.anyio
async def test_create_transfer_success(transfer_service, mock_transfer_repo):
    """
    Ensure we supply a valid status from TransferStatusEnum. E.g. 'Sent', 'Draft', etc.
    """
    sender = _make_signer(org_id=1)
    sender.role_names.append(RoleEnum.TRANSFER)
    mock_transfer_repo.get_transfer_status_by_name.return_value = TransferStatus(
        transfer_status_id=1, status="Sent"
    )
    mock_transfer_repo.add_transfer_history.return_value = True

    transfer_id = 1
    transfer_data = TransferCreateSchema(
        transfer_id=transfer_id,
        from_organization_id=1,
        to_organization_id=2,
        price_per_unit=5.75,
        quantity=10,
        current_status="Sent",  # valid TransferStatusEnum string
    )

    # The repo returns a TransferSchema on create
    mock_transfer_repo.create_transfer.return_value = transfer_data

    with patch.object(transfer_service, "_perform_notification_call", AsyncMock()):
        result = await transfer_service.create_transfer(transfer_data, sender)

        assert result.transfer_id == transfer_id
        assert isinstance(result, TransferCreateSchema)
        transfer_service._perform_notification_call.assert_called_once()


@pytest.mark.anyio
async def test_update_transfer_success(transfer_service, mock_transfer_repo):
    """
    DB object is 'Sent'. The receiving organization accepts it: 'Submitted'.
    The page sends the stored recommendation back unchanged, which is not a
    write and so is allowed.
    """
    receiver = _make_signer(org_id=2)
    # DB current status is "Sent"
    old_status = TransferStatus(transfer_status_id=1, status=TransferStatusEnum.Sent)
    transfer_id = 1

    from_org = Organization(organization_id=1, name="org1")
    to_org = Organization(organization_id=2, name="org2")

    transfer_obj = Transfer(
        transfer_id=transfer_id,
        from_organization=from_org,
        from_organization_id=1,
        to_organization=to_org,
        to_organization_id=2,
        agreement_date=date.today(),
        quantity=1,
        price_per_unit=7.99,
        current_status=old_status,
        recommendation=TransferRecommendationEnum.Record,
    )
    transfer_obj.transfer_comments = []

    # We'll switch to "Submitted"
    new_status = TransferStatus(transfer_status_id=2, status="Submitted")

    mock_transfer_repo.get_transfer_status_by_name.return_value = new_status
    mock_transfer_repo.get_transfer_by_id.return_value = transfer_obj
    mock_transfer_repo.update_transfer.return_value = transfer_obj

    transfer_service._perform_notification_call = AsyncMock()

    # TransferCreateSchema requires a valid current_status + recommendation
    update_data = TransferCreateSchema(
        transfer_id=transfer_id,
        current_status="Submitted",  # valid
        from_organization_id=1,
        to_organization_id=2,
        agreement_date=date.today(),
        quantity=1,
        price_per_unit=7.99,
        from_org_comment="forged sender comment",
        to_org_comment="receiver comment",
        gov_comment="forged government comment",
        recommendation="Record",
    )

    result = await transfer_service.update_transfer(update_data, receiver)
    assert result.transfer_id == transfer_id
    assert isinstance(result, Transfer)
    assert transfer_obj.recommendation == TransferRecommendationEnum.Record

    mock_transfer_repo.get_transfer_by_id.assert_called_once_with(
        transfer_id, for_update=True
    )
    mock_transfer_repo.update_transfer.assert_called_once_with(transfer_obj)
    assert transfer_obj.recommendation == TransferRecommendationEnum.Record
    assert mock_transfer_repo.upsert_transfer_comment.await_count == 1
    mock_transfer_repo.upsert_transfer_comment.assert_awaited_once_with(
        transfer_id=transfer_id,
        comment="receiver comment",
        comment_source=TransferCommentSourceEnum.TO_ORG,
        author=receiver.keycloak_username,
    )
    transfer_service._perform_notification_call.assert_awaited_once_with(
        transfer_obj, status="Submitted", user=receiver
    )


@pytest.mark.anyio
async def test_update_draft_transfer_persists_agreement_date(
    transfer_service, mock_transfer_repo
):
    sender = _make_signer(org_id=1)
    sender.role_names.append(RoleEnum.TRANSFER)
    draft_status = TransferStatus(transfer_status_id=1, status=TransferStatusEnum.Draft)
    original_date = date(2026, 10, 1)
    updated_date = date(2026, 10, 2)
    transfer = Transfer(
        transfer_id=1,
        from_organization_id=1,
        to_organization_id=2,
        agreement_date=original_date,
        quantity=10,
        price_per_unit=5.75,
        current_status=draft_status,
    )
    transfer.transfer_history = []
    transfer.transfer_comments = []

    mock_transfer_repo.get_transfer_by_id.return_value = transfer
    mock_transfer_repo.get_transfer_status_by_name.return_value = draft_status
    mock_transfer_repo.update_transfer.return_value = transfer
    transfer_service._perform_notification_call = AsyncMock()
    update_data = TransferCreateSchema(
        transfer_id=1,
        from_organization_id=1,
        to_organization_id=2,
        agreement_date=updated_date,
        quantity=10,
        price_per_unit=5.75,
        current_status="Draft",
    )

    await transfer_service.update_transfer(update_data, sender)

    assert update_data.current_status is TransferStatusEnum.Draft
    assert transfer.agreement_date == updated_date
    mock_transfer_repo.update_transfer.assert_awaited_once_with(transfer)


@pytest.mark.anyio
async def test_signing_authority_rechecks_registration_when_sending_saved_draft(
    transfer_service, mock_transfer_repo, mock_orgs_repo
):
    signer = _make_signer(org_id=1)
    draft_status = TransferStatus(transfer_status_id=1, status=TransferStatusEnum.Draft)
    sent_status = TransferStatus(transfer_status_id=2, status=TransferStatusEnum.Sent)
    transfer = Transfer(
        transfer_id=1,
        from_organization_id=1,
        to_organization_id=2,
        agreement_date=datetime(2026, 10, 1),
        quantity=10,
        price_per_unit=Decimal("5.75"),
        current_status=draft_status,
    )
    transfer.transfer_history = []
    transfer.transfer_comments = []
    mock_transfer_repo.get_transfer_by_id.return_value = transfer
    mock_transfer_repo.get_transfer_status_by_name.return_value = sent_status
    mock_orgs_repo.is_registered_for_transfer = AsyncMock(side_effect=[True, False])
    transfer_service.sign_and_send_from_supplier = AsyncMock()

    update_data = TransferCreateSchema(
        transfer_id=1,
        from_organization_id=1,
        to_organization_id=2,
        agreement_date=date(2026, 10, 1),
        quantity=10,
        price_per_unit=5.75,
        current_status="Sent",
    )

    with pytest.raises(HTTPException) as exc_info:
        await transfer_service.update_transfer(update_data, signer)

    assert exc_info.value.status_code == 403
    assert mock_orgs_repo.is_registered_for_transfer.await_args_list[0].args == (1,)
    assert mock_orgs_repo.is_registered_for_transfer.await_args_list[1].args == (2,)
    transfer_service.sign_and_send_from_supplier.assert_not_awaited()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "changed_field, changed_value",
    [
        ("agreement_date", datetime(2026, 10, 2)),
        ("quantity", 11),
        ("price_per_unit", Decimal("6.25")),
    ],
)
async def test_signing_authority_cannot_send_stale_draft_terms(
    transfer_service,
    mock_transfer_repo,
    mock_orgs_repo,
    changed_field,
    changed_value,
):
    signer = _make_signer(org_id=1)
    draft_status = TransferStatus(transfer_status_id=1, status=TransferStatusEnum.Draft)
    sent_status = TransferStatus(transfer_status_id=2, status=TransferStatusEnum.Sent)
    reviewed_terms = {
        "agreement_date": date(2026, 10, 1),
        "quantity": 10,
        "price_per_unit": 5.75,
    }
    stored_terms = {
        **reviewed_terms,
        "agreement_date": datetime(2026, 10, 1),
        "price_per_unit": Decimal("5.75"),
        changed_field: changed_value,
    }
    transfer = Transfer(
        transfer_id=1,
        from_organization_id=1,
        to_organization_id=2,
        current_status=draft_status,
        **stored_terms,
    )
    transfer.transfer_history = []
    transfer.transfer_comments = []
    mock_transfer_repo.get_transfer_by_id.return_value = transfer
    mock_transfer_repo.get_transfer_status_by_name.return_value = sent_status
    transfer_service.sign_and_send_from_supplier = AsyncMock()

    update_data = TransferCreateSchema(
        transfer_id=1,
        from_organization_id=1,
        to_organization_id=2,
        current_status=TransferStatusEnum.Sent,
        **reviewed_terms,
    )

    with pytest.raises(HTTPException) as exc_info:
        await transfer_service.update_transfer(update_data, signer)

    assert exc_info.value.status_code == 409
    assert "changed after review" in exc_info.value.detail
    mock_transfer_repo.update_transfer.assert_not_awaited()
    mock_transfer_repo.add_transfer_history.assert_not_awaited()
    mock_orgs_repo.is_registered_for_transfer.assert_not_called()
    transfer_service.sign_and_send_from_supplier.assert_not_awaited()


@pytest.mark.anyio
async def test_update_category_success(transfer_service, mock_transfer_repo):
    old_status = TransferStatus(transfer_status_id=1, status="Draft")
    transfer_id = 1

    transfer_obj = Transfer(
        transfer_id=transfer_id,
        from_organization_id=1,
        to_organization_id=2,
        agreement_date=date.today(),
        quantity=1,
        price_per_unit=1.0,
        current_status=old_status,
        recommendation=None,
    )
    transfer_obj.transfer_comments = []

    mock_transfer_repo.get_transfer_by_id.return_value = transfer_obj

    result = await transfer_service.update_category(transfer_id, None)
    assert result.transfer_id == transfer_id
    assert isinstance(result, Transfer)
    mock_transfer_repo.get_transfer_by_id.assert_called_once_with(transfer_id)


def _category_update_transfer(status):
    transfer = Transfer(
        transfer_id=1,
        from_organization_id=1,
        to_organization_id=2,
        agreement_date=date.today(),
        quantity=1,
        price_per_unit=1.0,
        current_status=TransferStatus(transfer_status_id=1, status=status),
    )
    transfer.transfer_comments = []
    return transfer


def _category_update_user(role):
    user = MagicMock(spec=UserProfile)
    user.role_names = [role]
    return user


@pytest.mark.anyio
async def test_analyst_can_update_category_on_submitted_transfer(
    transfer_service, mock_transfer_repo
):
    transfer = _category_update_transfer(TransferStatusEnum.Submitted)
    new_category = MagicMock()
    new_category.category = "B"
    mock_transfer_repo.get_transfer_by_id.return_value = transfer
    mock_transfer_repo.get_transfer_category_by_name.return_value = new_category

    result = await transfer_service.update_category(
        transfer.transfer_id,
        "B",
        user=_category_update_user(RoleEnum.ANALYST),
        enforce_category_permissions=True,
    )

    assert result.transfer_category is new_category
    mock_transfer_repo.update_transfer.assert_awaited_once_with(transfer)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "status",
    [TransferStatusEnum.Recommended, TransferStatusEnum.Recorded],
)
async def test_analyst_cannot_update_category_after_recommendation(
    transfer_service, mock_transfer_repo, status
):
    transfer = _category_update_transfer(status)
    mock_transfer_repo.get_transfer_by_id.return_value = transfer
    mock_transfer_repo.get_transfer_category_by_name.return_value = MagicMock()

    with pytest.raises(HTTPException) as exc_info:
        await transfer_service.update_category(
            transfer.transfer_id,
            "B",
            user=_category_update_user(RoleEnum.ANALYST),
            enforce_category_permissions=True,
        )

    assert exc_info.value.status_code == 400
    mock_transfer_repo.update_transfer.assert_not_awaited()


@pytest.mark.anyio
async def test_director_recorded_category_permission_is_unchanged(
    transfer_service, mock_transfer_repo, mock_director
):
    transfer = _category_update_transfer(TransferStatusEnum.Recorded)
    new_category = MagicMock()
    new_category.category = "B"
    mock_transfer_repo.get_transfer_by_id.return_value = transfer
    mock_transfer_repo.get_transfer_category_by_name.return_value = new_category

    result = await transfer_service.update_category(
        transfer.transfer_id,
        "B",
        user=mock_director,
        enforce_category_permissions=True,
    )

    assert result.transfer_category is new_category
    mock_transfer_repo.update_transfer.assert_awaited_once_with(transfer)


@pytest.mark.anyio
async def test_director_still_cannot_update_category_before_recording(
    transfer_service, mock_transfer_repo, mock_director
):
    transfer = _category_update_transfer(TransferStatusEnum.Submitted)
    mock_transfer_repo.get_transfer_by_id.return_value = transfer
    mock_transfer_repo.get_transfer_category_by_name.return_value = MagicMock()

    with pytest.raises(HTTPException) as exc_info:
        await transfer_service.update_category(
            transfer.transfer_id,
            "B",
            user=mock_director,
            enforce_category_permissions=True,
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Credit category overrides are only allowed for recorded transfers."
    )
    mock_transfer_repo.update_transfer.assert_not_awaited()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "days_diff, expected_category",
    [
        (1, "A"),  # Less than six months → Category "A"
        (200, "B"),  # Between six months and one year → Category "B"
        (400, "C"),  # More than one year → Category "C"
    ],
)
async def test_update_category_flow(
    transfer_service, dummy_transfer, days_diff, expected_category, mock_director
):
    dummy_transfer.agreement_date = datetime.now() - timedelta(days=days_diff)
    transfer_service.dummy_transfer = dummy_transfer

    async def dummy_update_category_fn(transfer_id, category):
        dummy_transfer.called_category = category
        return dummy_transfer

    transfer_service.update_category = dummy_update_category_fn

    async def confirm_success(tx_id, *, organization_id):
        return True

    transfer_service.transaction_repo.confirm_transaction = confirm_success

    async def dummy_adjust_balance_fn(
        *, transaction_action, compliance_units, organization_id
    ):
        return SimpleNamespace(transaction_id=123)

    transfer_service.org_service.adjust_balance = dummy_adjust_balance_fn

    await transfer_service.director_record_transfer(dummy_transfer, mock_director)

    assert getattr(dummy_transfer, "called_category", None) == expected_category
    assert dummy_transfer.to_transaction.transaction_id == 123


@pytest.mark.anyio
async def test_no_category_update_when_category_exists(
    transfer_service, dummy_transfer, mock_director
):
    # Pre-set a category on the transfer_category attribute.
    dummy_transfer.transfer_category.category = "Existing"

    async def confirm_success(tx_id, *, organization_id):
        return True

    transfer_service.transaction_repo.confirm_transaction = confirm_success

    async def dummy_adjust_balance_fn(
        *, transaction_action, compliance_units, organization_id
    ):
        return SimpleNamespace(transaction_id=123)

    transfer_service.org_service.adjust_balance = dummy_adjust_balance_fn

    async def should_not_be_called(*args, **kwargs):
        raise Exception("update_category should not be called")

    transfer_service.update_category = should_not_be_called

    await transfer_service.director_record_transfer(dummy_transfer, mock_director)

    assert dummy_transfer.to_transaction.transaction_id == 123
    assert dummy_transfer.category == "Existing"
    # Even without auto-categorization the recorded date must be stamped,
    # otherwise Lines 12/13 of the compliance report summary miss the transfer.
    assert dummy_transfer.transaction_effective_date is not None


@pytest.mark.anyio
async def test_effective_date_stamped_when_category_preassigned(
    transfer_service, dummy_transfer, mock_director
):
    """
    Zero-dollar Category D transfers get their category assigned before the
    director records them, which skips auto-categorization. The recorded date
    must still be stamped so summary Lines 12/13 include the transfer.
    """
    from zoneinfo import ZoneInfo

    dummy_transfer.transfer_category.category = "D"
    dummy_transfer.price_per_unit = 0.0

    transfer_service.transaction_repo.confirm_transaction = AsyncMock(return_value=True)
    transfer_service.org_service.adjust_balance = AsyncMock(
        return_value=SimpleNamespace(transaction_id=123)
    )

    await transfer_service.director_record_transfer(dummy_transfer, mock_director)

    expected_date = datetime.now(ZoneInfo("America/Vancouver")).date()
    assert dummy_transfer.transaction_effective_date == expected_date


@pytest.mark.anyio
async def test_effective_date_not_overwritten_when_already_set(
    transfer_service, dummy_transfer, mock_director
):
    """A pre-existing effective date must survive the director recording."""
    existing_date = date(2024, 6, 15)
    dummy_transfer.transfer_category.category = "D"
    dummy_transfer.transaction_effective_date = existing_date

    transfer_service.transaction_repo.confirm_transaction = AsyncMock(return_value=True)
    transfer_service.org_service.adjust_balance = AsyncMock(
        return_value=SimpleNamespace(transaction_id=123)
    )

    await transfer_service.director_record_transfer(dummy_transfer, mock_director)

    assert dummy_transfer.transaction_effective_date == existing_date


@pytest.mark.anyio
async def test_director_record_transfer_with_none_category(
    transfer_service, dummy_transfer, mock_director
):
    """
    Test that director_record_transfer correctly assigns a category
    when transfer_category is None. This tests the bug fix for the
    case where hasattr(None, 'category') would raise an AttributeError.
    """
    # Set transfer_category to None to simulate the bug scenario
    dummy_transfer.transfer_category = None
    dummy_transfer.agreement_date = datetime.now() - timedelta(
        days=10
    )  # Recent agreement date for category A

    # Track if update_category was called
    category_updated = False

    async def dummy_update_category_fn(transfer_id, category):
        nonlocal category_updated
        category_updated = True
        dummy_transfer.called_category = category
        dummy_transfer.transfer_category = SimpleNamespace(category=category)
        return dummy_transfer

    transfer_service.update_category = dummy_update_category_fn

    async def confirm_success(tx_id, *, organization_id):
        return True

    transfer_service.transaction_repo.confirm_transaction = confirm_success

    async def dummy_adjust_balance_fn(
        *, transaction_action, compliance_units, organization_id
    ):
        return SimpleNamespace(transaction_id=123)

    transfer_service.org_service.adjust_balance = dummy_adjust_balance_fn

    # Mock repo.refresh_transfer to do nothing
    async def mock_refresh(transfer):
        return

    transfer_service.repo.refresh_transfer = mock_refresh
    transfer_service.repo.update_transfer = AsyncMock(return_value=dummy_transfer)

    await transfer_service.director_record_transfer(dummy_transfer, mock_director)

    # Verify that update_category was called and with the correct category
    assert category_updated is True
    assert getattr(dummy_transfer, "called_category", None) == "A"
    assert dummy_transfer.to_transaction.transaction_id == 123


@pytest.mark.anyio
async def test_director_record_transfer_persists_to_transaction_id(
    transfer_service, mock_director
):
    """
    This test simulates the bug where `to_transaction_id` is not persisted.
    It mocks `refresh_transfer` to simulate reloading the state from the
    database, which would be missing the un-persisted `to_transaction_id`.
    This test should fail on the current codebase.
    """
    # Create a transfer object that looks like it's ready to be recorded.
    from_transaction = SimpleNamespace(transaction_id=101)
    transfer = SimpleNamespace(
        transfer_id=1,
        from_organization_id=1,
        from_transaction=from_transaction,
        from_transaction_id=from_transaction.transaction_id,
        transfer_category=SimpleNamespace(category="A"),
        agreement_date=datetime.now(),
        quantity=100,
        to_organization_id=2,
        to_transaction=None,
        to_transaction_id=None,  # It starts as None
        from_organization=SimpleNamespace(organization_id=1, name="From Org"),
        to_organization=SimpleNamespace(organization_id=2, name="To Org"),
        transaction_effective_date=None,
    )

    # Mock the creation of the receiving transaction
    to_transaction = SimpleNamespace(transaction_id=102)
    transfer_service.org_service.adjust_balance = AsyncMock(return_value=to_transaction)

    # Mock other repo calls that are part of the flow
    transfer_service.transaction_repo.confirm_transaction = AsyncMock(return_value=True)
    transfer_service.repo.update_transfer = AsyncMock()

    # Mock refresh_transfer to do nothing, simulating a successful persistence
    # where the in-memory object state is not lost.
    transfer_service.repo.refresh_transfer = AsyncMock()

    # We also need to mock the update_transfer call, as it's called in the flow
    transfer_service.repo.update_transfer = AsyncMock()

    # Execute the service method
    await transfer_service.director_record_transfer(transfer, mock_director)

    # Check if the to_transaction_id survived the refresh
    # With the bug, this assertion will fail because buggy_refresh sets it to None.
    assert (
        transfer.to_transaction_id is not None
    ), "to_transaction_id was not persisted and was lost on refresh"
    assert transfer.to_transaction_id == to_transaction.transaction_id


# =============================================================================
# DIRECTOR DELEGATED AUTHORITY TESTS
# =============================================================================


@pytest.mark.anyio
async def test_director_can_recommend_transfer(
    transfer_service, mock_transfer_repo, mock_director
):
    """Test that Director can recommend a transfer (Analyst action)."""
    from lcfs.db.models.transfer.TransferStatus import TransferStatusEnum

    mock_transfer = MagicMock(spec=Transfer)
    mock_transfer.transfer_id = 1
    mock_transfer.from_organization_id = 1
    mock_transfer.to_organization_id = 2
    mock_transfer.current_status = MagicMock(spec=TransferStatus)
    mock_transfer.current_status.status = TransferStatusEnum.Submitted
    mock_transfer.transfer_history = []

    recommended_status = MagicMock(spec=TransferStatus)
    recommended_status.status = TransferStatusEnum.Recommended

    transfer_create_schema = TransferCreateSchema(
        transfer_id=1,
        from_organization_id=1,
        to_organization_id=2,
        quantity=100,
        price_per_unit=10.0,
        agreement_date="2024-01-01",
        current_status=TransferStatusEnum.Recommended.value,
        recommendation="Record",
    )

    mock_transfer_repo.get_transfer_status_by_name.return_value = recommended_status
    mock_transfer_repo.get_transfer_by_id.return_value = mock_transfer
    mock_transfer_repo.update_transfer.return_value = mock_transfer
    mock_transfer_repo.add_transfer_history.return_value = None

    transfer_service._handle_transfer_comments = AsyncMock()
    transfer_service._perform_notification_call = AsyncMock()

    with patch("lcfs.web.api.transfer.services.user_has_roles") as mock_user_has_roles:
        mock_user_has_roles.return_value = True

        # Should not raise an exception
        result = await transfer_service.update_transfer(
            transfer_create_schema, mock_director
        )

        # Verify the transfer was updated
        assert result == mock_transfer
        mock_transfer_repo.update_transfer.assert_called_once()


# ---------------------------------------------------------------------------
# A transfer opens only for viewers whose lists show its status (#5231)
# ---------------------------------------------------------------------------

# status: (transferor, transferee, government), as seeded in transfer_status.
_TRANSFER_STATUS_FLAGS = {
    "Draft": (True, False, False),
    "Deleted": (False, False, False),
    "Sent": (True, True, False),
    "Submitted": (True, True, True),
    "Recommended": (True, True, True),
    "Recorded": (True, True, True),
    "Refused": (True, True, True),
    "Declined": (True, True, False),
    "Rescinded": (True, True, True),
}


def _transfer_in(status_name):
    transferor, transferee, government = _TRANSFER_STATUS_FLAGS[status_name]
    transfer = Transfer(
        transfer_id=7,
        from_organization_id=1,
        to_organization_id=2,
        from_organization=Organization(organization_id=1, name="org1"),
        to_organization=Organization(organization_id=2, name="org2"),
        agreement_date=date.today(),
        quantity=1,
        price_per_unit=5.75,
        current_status=TransferStatus(
            transfer_status_id=1,
            status=status_name,
            visible_to_transferor=transferor,
            visible_to_transferee=transferee,
            visible_to_government=government,
        ),
    )
    transfer.transfer_comments = []
    transfer.transfer_history = []
    return transfer


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", ["Draft", "Sent", "Declined", "Deleted"])
async def test_government_cannot_open_a_transfer_not_yet_submitted_to_it(
    transfer_service, mock_transfer_repo, status_name
):
    from lcfs.web.exception.exceptions import DataNotFoundException

    mock_transfer_repo.get_transfer_by_id.return_value = _transfer_in(status_name)

    with pytest.raises(DataNotFoundException):
        await transfer_service.get_transfer(_make_govt_user(), 7)


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", ["Submitted", "Recommended", "Recorded"])
async def test_government_opens_a_submitted_transfer(
    transfer_service, mock_transfer_repo, status_name
):
    mock_transfer_repo.get_transfer_by_id.return_value = _transfer_in(status_name)

    result = await transfer_service.get_transfer(_make_govt_user(), 7)

    assert result.transfer_id == 7


@pytest.mark.anyio
async def test_rescinded_before_submission_remains_hidden_from_all_viewers(
    transfer_service, mock_transfer_repo
):
    from lcfs.web.exception.exceptions import DataNotFoundException

    transfer = _transfer_in("Rescinded")
    transfer.current_status.status = TransferStatusEnum.Rescinded
    mock_transfer_repo.get_transfer_by_id.return_value = transfer

    with pytest.raises(DataNotFoundException):
        await transfer_service.get_transfer(_make_signer(org_id=1), 7)
    with pytest.raises(DataNotFoundException):
        await transfer_service.get_transfer(_make_govt_user(), 7)


@pytest.mark.anyio
@pytest.mark.parametrize("status_name", ["Draft", "Deleted"])
async def test_the_receiving_organization_cannot_open_the_senders_draft(
    transfer_service, mock_transfer_repo, status_name
):
    from lcfs.web.exception.exceptions import DataNotFoundException

    mock_transfer_repo.get_transfer_by_id.return_value = _transfer_in(status_name)

    with pytest.raises(DataNotFoundException):
        await transfer_service.get_transfer(_make_supplier_user(org_id=2), 7)


@pytest.mark.anyio
async def test_the_receiving_organization_opens_a_sent_transfer(
    transfer_service, mock_transfer_repo
):
    mock_transfer_repo.get_transfer_by_id.return_value = _transfer_in("Sent")

    result = await transfer_service.get_transfer(_make_supplier_user(org_id=2), 7)

    assert result.transfer_id == 7


@pytest.mark.anyio
async def test_the_sender_still_opens_its_own_draft(
    transfer_service, mock_transfer_repo
):
    mock_transfer_repo.get_transfer_by_id.return_value = _transfer_in("Draft")

    result = await transfer_service.get_transfer(_make_supplier_user(org_id=1), 7)

    assert result.transfer_id == 7
