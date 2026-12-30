import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from lcfs.db.models.comment.ComplianceReportInternalComment import (
    ComplianceReportInternalComment,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.base import NotificationTypeEnum
from lcfs.web.api.internal_comment.schema import (
    AudienceScopeEnum,
    CommentVisibilityEnum,
    EntityTypeEnum,
    InternalCommentCreateSchema,
    InternalCommentUpdateSchema,
)
from lcfs.web.api.internal_comment.services import InternalCommentService


@pytest.mark.anyio
async def test_copy_internal_comments_success():
    """
    Test successful copying of internal comments from source to target report.
    """
    # Setup mock repository
    mock_repo = MagicMock()
    mock_repo.get_internal_comment_ids_for_entity = AsyncMock(return_value=[1, 2, 3])

    # Setup mock database session
    mock_db = MagicMock()
    mock_db.add_all = MagicMock()
    mock_db.flush = AsyncMock()
    mock_repo.db = mock_db

    # Create service instance
    service = InternalCommentService()
    service.repo = mock_repo

    # Execute the function
    await service.copy_internal_comments(source_report_id=100, target_report_id=200)

    # Verify get_internal_comment_ids_for_entity was called correctly
    mock_repo.get_internal_comment_ids_for_entity.assert_called_once_with(
        EntityTypeEnum.COMPLIANCE_REPORT, 100
    )

    # Verify add_all was called with correct associations
    mock_db.add_all.assert_called_once()

    # Get the associations that were added
    added_associations = mock_db.add_all.call_args[0][0]
    assert len(added_associations) == 3

    # Verify each association has correct attributes
    for i, association in enumerate(added_associations):
        assert isinstance(association, ComplianceReportInternalComment)
        assert association.compliance_report_id == 200
        assert association.internal_comment_id == i + 1

    # Verify flush was called
    mock_db.flush.assert_called_once()


@pytest.mark.anyio
async def test_copy_internal_comments_no_comments():
    """
    Test copying when no comments exist for the source report.
    """
    # Setup mock repository that returns empty list
    mock_repo = MagicMock()
    mock_repo.get_internal_comment_ids_for_entity = AsyncMock(return_value=[])

    # Setup mock database session
    mock_db = MagicMock()
    mock_db.add_all = MagicMock()
    mock_db.flush = AsyncMock()
    mock_repo.db = mock_db

    # Create service instance
    service = InternalCommentService()
    service.repo = mock_repo

    # Execute the function
    await service.copy_internal_comments(source_report_id=100, target_report_id=200)

    # Verify get_internal_comment_ids_for_entity was called
    mock_repo.get_internal_comment_ids_for_entity.assert_called_once_with(
        EntityTypeEnum.COMPLIANCE_REPORT, 100
    )

    # Verify no database operations were performed since no comments exist
    mock_db.add_all.assert_not_called()
    mock_db.flush.assert_not_called()


@pytest.mark.anyio
async def test_copy_internal_comments_none_comment_ids():
    """
    Test copying when get_internal_comment_ids_for_entity returns None.
    """
    # Setup mock repository that returns None
    mock_repo = MagicMock()
    mock_repo.get_internal_comment_ids_for_entity = AsyncMock(return_value=None)

    # Setup mock database session
    mock_db = MagicMock()
    mock_db.add_all = MagicMock()
    mock_db.flush = AsyncMock()
    mock_repo.db = mock_db

    # Create service instance
    service = InternalCommentService()
    service.repo = mock_repo

    # Execute the function
    await service.copy_internal_comments(source_report_id=100, target_report_id=200)

    # Verify get_internal_comment_ids_for_entity was called
    mock_repo.get_internal_comment_ids_for_entity.assert_called_once_with(
        EntityTypeEnum.COMPLIANCE_REPORT, 100
    )

    # Verify no database operations were performed since no comments exist
    mock_db.add_all.assert_not_called()
    mock_db.flush.assert_not_called()


@pytest.mark.anyio
async def test_copy_internal_comments_single_comment():
    """
    Test copying a single internal comment.
    """
    # Setup mock repository with single comment
    mock_repo = MagicMock()
    mock_repo.get_internal_comment_ids_for_entity = AsyncMock(return_value=[42])

    # Setup mock database session
    mock_db = MagicMock()
    mock_db.add_all = MagicMock()
    mock_db.flush = AsyncMock()
    mock_repo.db = mock_db

    # Create service instance
    service = InternalCommentService()
    service.repo = mock_repo

    # Execute the function
    await service.copy_internal_comments(source_report_id=555, target_report_id=666)

    # Verify get_internal_comment_ids_for_entity was called correctly
    mock_repo.get_internal_comment_ids_for_entity.assert_called_once_with(
        EntityTypeEnum.COMPLIANCE_REPORT, 555
    )

    # Verify add_all was called with single association
    mock_db.add_all.assert_called_once()

    # Get the associations that were added
    added_associations = mock_db.add_all.call_args[0][0]
    assert len(added_associations) == 1

    # Verify the association has correct attributes
    association = added_associations[0]
    assert isinstance(association, ComplianceReportInternalComment)
    assert association.compliance_report_id == 666
    assert association.internal_comment_id == 42

    # Verify flush was called
    mock_db.flush.assert_called_once()


@pytest.mark.anyio
async def test_copy_internal_comments_large_number_of_comments():
    """
    Test copying a large number of internal comments to ensure performance.
    """
    # Setup mock repository with many comments
    comment_ids = list(range(1, 101))  # 100 comments
    mock_repo = MagicMock()
    mock_repo.get_internal_comment_ids_for_entity = AsyncMock(return_value=comment_ids)

    # Setup mock database session
    mock_db = MagicMock()
    mock_db.add_all = MagicMock()
    mock_db.flush = AsyncMock()
    mock_repo.db = mock_db

    # Create service instance
    service = InternalCommentService()
    service.repo = mock_repo

    # Execute the function
    await service.copy_internal_comments(source_report_id=100, target_report_id=200)

    # Verify get_internal_comment_ids_for_entity was called correctly
    mock_repo.get_internal_comment_ids_for_entity.assert_called_once_with(
        EntityTypeEnum.COMPLIANCE_REPORT, 100
    )

    # Verify add_all was called with correct number of associations
    mock_db.add_all.assert_called_once()

    # Get the associations that were added
    added_associations = mock_db.add_all.call_args[0][0]
    assert len(added_associations) == 100

    # Verify all associations have correct attributes
    for i, association in enumerate(added_associations):
        assert isinstance(association, ComplianceReportInternalComment)
        assert association.compliance_report_id == 200
        assert association.internal_comment_id == i + 1

    # Verify flush was called
    mock_db.flush.assert_called_once()


@pytest.mark.anyio
async def test_create_ci_application_public_comment_for_non_government_user():
    mock_repo = MagicMock()
    # The applicant's own organization — a non-government caller may only
    # comment on an entity belonging to their org.
    mock_repo.get_entity_org_and_year = AsyncMock(return_value=(7, None))
    mock_repo.get_category_id_by_name = AsyncMock(return_value=None)
    mock_repo.create_internal_comment = AsyncMock()
    mock_repo.create_internal_comment.return_value = SimpleNamespace(
        internal_comment_id=1,
        comment="Public applicant comment",
        audience_scope=None,
        visibility=CommentVisibilityEnum.PUBLIC,
        create_user="BCEIDUSER",
        create_date=None,
        update_date=None,
        update_user=None,
        update_full_name=None,
        full_name="BCeID User",
        documents=[],
    )
    mock_notification_service = MagicMock()
    mock_notification_service.send_notification = AsyncMock()

    service = InternalCommentService(
        request=SimpleNamespace(
            user=SimpleNamespace(
                role_names=[RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT],
                keycloak_username="BCEIDUSER",
                user_profile_id=12,
                organization_id=7,
            )
        ),
        repo=mock_repo,
        notification_service=mock_notification_service,
    )

    result = await service.create_internal_comment(
        InternalCommentCreateSchema(
            entity_type=EntityTypeEnum.CI_APPLICATION,
            entity_id=123,
            comment="Public applicant comment",
            visibility=CommentVisibilityEnum.PUBLIC,
            audience_scope=AudienceScopeEnum.ANALYST,
        )
    )

    created_comment = mock_repo.create_internal_comment.call_args.args[0]
    assert result.visibility == CommentVisibilityEnum.PUBLIC
    assert result.audience_scope is None
    assert created_comment.visibility == CommentVisibilityEnum.PUBLIC
    assert created_comment.audience_scope is None
    mock_repo.create_internal_comment.assert_called_once()
    mock_notification_service.send_notification.assert_awaited_once()


@pytest.mark.anyio
async def test_create_ci_application_public_comment_for_government_user_notifies_applicant():
    mock_repo = MagicMock()
    mock_repo.get_entity_org_and_year = AsyncMock(return_value=(7, None))
    mock_repo.get_category_id_by_name = AsyncMock(return_value=None)
    mock_repo.create_internal_comment = AsyncMock()
    mock_repo.create_internal_comment.return_value = SimpleNamespace(
        internal_comment_id=1,
        comment="Please review this public comment",
        organization_id=7,
        audience_scope=AudienceScopeEnum.ANALYST,
        visibility=CommentVisibilityEnum.PUBLIC,
        create_user="GOVUSER",
        create_date=None,
        update_date=None,
        update_user=None,
        update_full_name=None,
        full_name="Gov User",
        documents=[],
    )
    mock_notification_service = MagicMock()
    mock_notification_service.send_notification = AsyncMock()

    service = InternalCommentService(
        request=SimpleNamespace(
            user=SimpleNamespace(
                role_names=[RoleEnum.GOVERNMENT],
                keycloak_username="GOVUSER",
                user_profile_id=99,
            )
        ),
        repo=mock_repo,
        notification_service=mock_notification_service,
    )

    await service.create_internal_comment(
        InternalCommentCreateSchema(
            entity_type=EntityTypeEnum.CI_APPLICATION,
            entity_id=123,
            comment="Please review this public comment",
            visibility=CommentVisibilityEnum.PUBLIC,
            audience_scope=AudienceScopeEnum.ANALYST,
        )
    )

    mock_notification_service.send_notification.assert_awaited_once()
    request = mock_notification_service.send_notification.await_args.args[0]
    assert request.notification_types == [
        NotificationTypeEnum.BCEID__CI_APPLICATION__GOVERNMENT_ACTION
    ]
    assert request.notification_data.type == "CI Application Comment Received"
    assert request.notification_data.related_organization_id == 7
    assert request.notification_data.related_transaction_id == "123"


@pytest.mark.anyio
async def test_create_ci_application_internal_comment_for_non_government_user_forbidden():
    mock_repo = MagicMock()
    mock_repo.create_internal_comment = AsyncMock()
    mock_notification_service = MagicMock()
    mock_notification_service.send_notification = AsyncMock()

    service = InternalCommentService(
        request=SimpleNamespace(
            user=SimpleNamespace(
                role_names=[RoleEnum.SUPPLIER],
                keycloak_username="BCEIDUSER",
            )
        ),
        repo=mock_repo,
        notification_service=mock_notification_service,
    )

    with pytest.raises(HTTPException) as exc_info:
        await service.create_internal_comment(
            InternalCommentCreateSchema(
                entity_type=EntityTypeEnum.CI_APPLICATION,
                entity_id=123,
                comment="Internal applicant comment",
                visibility=CommentVisibilityEnum.INTERNAL,
            )
        )

    assert exc_info.value.status_code == 403
    mock_repo.create_internal_comment.assert_not_called()
    mock_notification_service.send_notification.assert_not_awaited()


def _build_service_with_user_roles(role_names):
    service = InternalCommentService()
    service.request = MagicMock()
    service.request.user = SimpleNamespace(
        role_names=role_names,
        keycloak_username="mockuser",
        # Matches the org that ``get_entity_org_and_year`` reports below, so a
        # non-government caller passes the entity-ownership check; tests for
        # that check use a different org.
        organization_id=7,
    )
    service.repo = MagicMock()
    service.repo.create_internal_comment = AsyncMock()
    service.repo.get_internal_comments = AsyncMock()
    service.repo.get_internal_comment_by_id = AsyncMock()
    service.repo.get_comment_entity = AsyncMock(
        return_value=(EntityTypeEnum.CI_APPLICATION, 123)
    )
    service.repo.update_internal_comment = AsyncMock()
    # Metadata helpers used by ``_populate_comment_metadata``. Tests that
    # care about specific values can override these on the returned service.
    service.repo.get_category_id_by_name = AsyncMock(return_value=99)
    service.repo.get_entity_org_and_year = AsyncMock(return_value=(7, 2025))
    service.repo.get_comments_for_organization = AsyncMock()
    service.repo.get_latest_organization_comment_id = AsyncMock(return_value=None)
    # Most comments are not Company Overview notes; tests that need the
    # organization-comment path override this.
    service.repo.is_organization_comment = AsyncMock(return_value=False)
    service.repo.is_penalty_log_comment = AsyncMock(return_value=False)
    return service


@pytest.mark.anyio
async def test_create_internal_comment_non_gov_rejects_non_compliance_report():
    service = _build_service_with_user_roles(
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING]
    )
    payload = InternalCommentCreateSchema(
        entity_type=EntityTypeEnum.TRANSFER,
        entity_id=1,
        comment="Supplier comment",
        audience_scope=AudienceScopeEnum.ANALYST,
        visibility=CommentVisibilityEnum.PUBLIC,
    )

    with pytest.raises(HTTPException) as exc:
        await service.create_internal_comment(payload)

    assert exc.value.status_code == 403
    service.repo.create_internal_comment.assert_not_called()


@pytest.mark.anyio
async def test_create_internal_comment_non_gov_rejects_internal_visibility():
    service = _build_service_with_user_roles(
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING]
    )
    payload = InternalCommentCreateSchema(
        entity_type=EntityTypeEnum.COMPLIANCE_REPORT,
        entity_id=1,
        comment="Supplier internal comment",
        audience_scope=None,
        visibility=CommentVisibilityEnum.INTERNAL,
    )

    with pytest.raises(HTTPException) as exc:
        await service.create_internal_comment(payload)

    assert exc.value.status_code == 403
    service.repo.create_internal_comment.assert_not_called()


@pytest.mark.anyio
async def test_create_internal_comment_non_gov_public_forces_audience_scope_none():
    service = _build_service_with_user_roles(
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING]
    )
    service.repo.create_internal_comment.return_value = SimpleNamespace(
        internal_comment_id=99,
        comment="Public supplier comment",
        audience_scope=None,
        visibility="Public",
        create_user="mockuser",
        create_date=None,
        update_date=None,
        full_name="Mock User",
    )
    payload = InternalCommentCreateSchema(
        entity_type=EntityTypeEnum.COMPLIANCE_REPORT,
        entity_id=42,
        comment="Public supplier comment",
        audience_scope=AudienceScopeEnum.ANALYST,
        visibility=CommentVisibilityEnum.PUBLIC,
    )

    await service.create_internal_comment(payload)

    service.repo.create_internal_comment.assert_awaited_once()
    created_comment_arg = service.repo.create_internal_comment.await_args.args[0]
    assert created_comment_arg.visibility == "Public"
    assert created_comment_arg.audience_scope is None


@pytest.mark.anyio
async def test_create_internal_comment_government_defaults_audience_scope_to_analyst():
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.create_internal_comment.return_value = SimpleNamespace(
        internal_comment_id=100,
        comment="Internal gov comment",
        audience_scope="Analyst",
        visibility="Internal",
        create_user="mockuser",
        create_date=None,
        update_date=None,
        full_name="Mock User",
    )
    payload = InternalCommentCreateSchema(
        entity_type=EntityTypeEnum.COMPLIANCE_REPORT,
        entity_id=42,
        comment="Internal gov comment",
        audience_scope=None,
        visibility=CommentVisibilityEnum.INTERNAL,
    )

    await service.create_internal_comment(payload)

    service.repo.create_internal_comment.assert_awaited_once()
    created_comment_arg = service.repo.create_internal_comment.await_args.args[0]
    assert created_comment_arg.audience_scope == "Analyst"
    assert created_comment_arg.visibility == "Internal"


@pytest.mark.anyio
async def test_get_internal_comments_non_gov_enforces_public_visibility_filter():
    service = _build_service_with_user_roles(
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING]
    )
    service.repo.get_internal_comments.return_value = []

    await service.get_internal_comments(
        EntityTypeEnum.COMPLIANCE_REPORT.value,
        555,
    )

    service.repo.get_internal_comments.assert_awaited_once_with(
        EntityTypeEnum.COMPLIANCE_REPORT.value,
        555,
        "Public",
    )


@pytest.mark.anyio
async def test_get_internal_comments_non_gov_rejects_non_compliance_report():
    service = _build_service_with_user_roles([RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT])

    with pytest.raises(HTTPException) as exc:
        await service.get_internal_comments(EntityTypeEnum.TRANSFER.value, 555)

    assert exc.value.status_code == 403
    service.repo.get_internal_comments.assert_not_called()


@pytest.mark.anyio
async def test_update_internal_comment_non_gov_clamps_to_public():
    """
    Non-government users (BCeID) may edit the text of their own comment,
    but the service force-clamps visibility to Public and audience_scope
    to None regardless of what the payload contains. Creator-ownership is
    enforced upstream in the view.
    """
    service = _build_service_with_user_roles(
        [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING]
    )
    service.repo.get_internal_comment_by_id.return_value = SimpleNamespace(
        internal_comment_id=1,
        comment="existing",
        audience_scope="Analyst",
        visibility="Internal",
    )
    service.repo.get_comment_entity = AsyncMock(
        return_value=(EntityTypeEnum.COMPLIANCE_REPORT, 123)
    )
    service.repo.update_internal_comment.return_value = SimpleNamespace(
        internal_comment_id=1,
        comment="updated text",
        audience_scope=None,
        visibility="Public",
        create_user="mockuser",
        create_date=None,
        update_date=None,
        full_name="Mock User",
    )
    payload = InternalCommentUpdateSchema(
        comment="updated text",
        visibility="Internal",  # smuggled — service should ignore
        audience_scope="Analyst",  # smuggled — service should ignore
    )

    await service.update_internal_comment(1, payload)

    service.repo.update_internal_comment.assert_awaited_once()
    call_kwargs = service.repo.update_internal_comment.await_args.kwargs
    assert call_kwargs["visibility"] == CommentVisibilityEnum.PUBLIC.value
    assert call_kwargs["audience_scope"] is None
    assert call_kwargs["new_comment_text"] == "updated text"


@pytest.mark.anyio
async def test_create_organization_comment_is_forced_internal():
    """
    Company Overview notes have no public option in the UI; the service pins
    the visibility so a client cannot file one as Public (#4608).
    """
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_comment_entity = AsyncMock(
        return_value=(EntityTypeEnum.ORGANIZATION, 5)
    )
    service.repo.create_internal_comment.return_value = SimpleNamespace(
        internal_comment_id=101,
        comment="Overview note",
        audience_scope="Analyst",
        visibility="Internal",
        create_user="mockuser",
        create_date=None,
        update_date=None,
        full_name="Mock User",
    )
    payload = InternalCommentCreateSchema(
        entity_type=EntityTypeEnum.ORGANIZATION,
        entity_id=7,
        comment="Overview note",
        visibility=CommentVisibilityEnum.PUBLIC,
    )

    await service.create_internal_comment(payload)

    service.repo.create_internal_comment.assert_awaited_once()
    created_comment_arg = service.repo.create_internal_comment.await_args.args[0]
    assert created_comment_arg.visibility == CommentVisibilityEnum.INTERNAL
    # Internal comments still need an audience scope, resolved from the role.
    assert created_comment_arg.audience_scope == AudienceScopeEnum.ANALYST


@pytest.mark.anyio
async def test_create_organization_comment_updates_existing_shared_statement():
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_latest_organization_comment_id.return_value = 101
    service.repo.update_internal_comment.return_value = SimpleNamespace(
        internal_comment_id=101,
        comment="Updated overview",
        audience_scope="Analyst",
        visibility="Internal",
        create_user="firstuser",
        create_date=None,
        update_date=None,
        update_user="mockuser",
        update_full_name="Mock User",
        full_name="First User",
        documents=[],
    )
    payload = InternalCommentCreateSchema(
        entity_type=EntityTypeEnum.ORGANIZATION,
        entity_id=7,
        comment="Updated overview",
        visibility=CommentVisibilityEnum.INTERNAL,
    )

    result = await service.create_internal_comment(payload)

    service.repo.create_internal_comment.assert_not_called()
    service.repo.update_internal_comment.assert_awaited_once()
    assert result.internal_comment_id == 101
    assert result.comment == "Updated overview"


@pytest.mark.anyio
async def test_update_organization_comment_cannot_be_flipped_to_public():
    """An edit cannot turn a Company Overview note public (#4608)."""
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.is_organization_comment = AsyncMock(return_value=True)
    service.repo.get_internal_comment_by_id.return_value = SimpleNamespace(
        internal_comment_id=11,
        comment="existing",
        audience_scope="Analyst",
        visibility="Internal",
    )
    service.repo.update_internal_comment.return_value = SimpleNamespace(
        internal_comment_id=11,
        comment="updated",
        audience_scope="Analyst",
        visibility="Internal",
        create_user="mockuser",
        create_date=None,
        update_date=None,
        full_name="Mock User",
    )
    payload = InternalCommentUpdateSchema(
        comment="updated",
        visibility=CommentVisibilityEnum.PUBLIC,  # smuggled — service ignores
    )

    await service.update_internal_comment(11, payload)

    call_kwargs = service.repo.update_internal_comment.await_args.kwargs
    assert call_kwargs["visibility"] == CommentVisibilityEnum.INTERNAL.value
    assert call_kwargs["audience_scope"] == AudienceScopeEnum.ANALYST.value


@pytest.mark.anyio
async def test_update_internal_comment_public_sets_audience_scope_to_none():
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_internal_comment_by_id.return_value = SimpleNamespace(
        internal_comment_id=8,
        comment="existing",
        audience_scope="Analyst",
        visibility="Internal",
    )
    service.repo.update_internal_comment.return_value = SimpleNamespace(
        internal_comment_id=8,
        comment="updated",
        audience_scope=None,
        visibility="Public",
        create_user="mockuser",
        create_date=None,
        update_date=None,
        full_name="Mock User",
    )
    payload = InternalCommentUpdateSchema(
        comment="updated",
        visibility=CommentVisibilityEnum.PUBLIC,
    )

    await service.update_internal_comment(8, payload)

    service.repo.update_internal_comment.assert_awaited_once()
    call_kwargs = service.repo.update_internal_comment.await_args.kwargs
    assert call_kwargs["internal_comment_id"] == 8
    assert call_kwargs["new_comment_text"] == "updated"
    assert call_kwargs["visibility"] == "Public"
    assert call_kwargs["audience_scope"] is None


@pytest.mark.anyio
async def test_update_internal_comment_internal_without_scope_defaults_to_analyst():
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_internal_comment_by_id.return_value = SimpleNamespace(
        internal_comment_id=9,
        comment="existing",
        audience_scope=None,
        visibility="Internal",
    )
    service.repo.update_internal_comment.return_value = SimpleNamespace(
        internal_comment_id=9,
        comment="updated",
        audience_scope="Analyst",
        visibility="Internal",
        create_user="mockuser",
        create_date=None,
        update_date=None,
        full_name="Mock User",
    )
    payload = InternalCommentUpdateSchema(
        comment="updated",
        visibility=CommentVisibilityEnum.INTERNAL,
    )

    await service.update_internal_comment(9, payload)

    service.repo.update_internal_comment.assert_awaited_once()
    call_kwargs = service.repo.update_internal_comment.await_args.kwargs
    assert call_kwargs["internal_comment_id"] == 9
    assert call_kwargs["new_comment_text"] == "updated"
    assert call_kwargs["visibility"] == "Internal"
    assert call_kwargs["audience_scope"] == "Analyst"


from lcfs.db.models.comment.InternalComment import InternalComment

# ======================================================================
# Comment Log metadata helper (`_populate_comment_metadata`)
# ======================================================================
from lcfs.web.api.internal_comment.services import (
    DEFAULT_CATEGORY_BY_ENTITY,
    sanitize_comment_text,
)


def test_sanitize_comment_text_strips_html_and_collapses_whitespace():
    assert sanitize_comment_text(None) == ""
    assert sanitize_comment_text("") == ""
    assert sanitize_comment_text("<p>Hello <b>world</b></p>") == "Hello world"
    assert sanitize_comment_text("<p>a</p>\n<p>b   c</p>") == "a b c"


def test_sanitize_comment_text_is_linear_on_unclosed_angle_brackets():
    # "<[^>]*>" retried from every "<" and took quadratic time on this input.
    started = time.perf_counter()
    assert sanitize_comment_text("<" * 200_000) == "<" * 200_000
    assert time.perf_counter() - started < 1
    assert sanitize_comment_text("1 < 2 <b>bold</b>") == "1 < 2 bold"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "entity_type,expected_category",
    [
        (EntityTypeEnum.COMPLIANCE_REPORT, "Compliance notes"),
        (EntityTypeEnum.TRANSFER, "Transfer notes"),
        (EntityTypeEnum.INITIATIVE_AGREEMENT, "IA notes"),
        (EntityTypeEnum.ADMIN_ADJUSTMENT, "Penalty notes"),
        (EntityTypeEnum.CI_APPLICATION, "CI application notes"),
    ],
)
async def test_populate_comment_metadata_default_category_per_entity_type(
    entity_type, expected_category
):
    """
    The helper must apply the agreed default category for every supported
    entity type when the caller does not pass an explicit override.
    """
    assert DEFAULT_CATEGORY_BY_ENTITY[entity_type] == expected_category

    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_entity_org_and_year.return_value = (42, 2025)
    service.repo.get_category_id_by_name.return_value = 11

    comment = InternalComment(comment="<p>hello</p>")
    await service._populate_comment_metadata(
        comment,
        entity_type=entity_type,
        entity_id=123,
        category_display_name=None,
    )

    service.repo.get_category_id_by_name.assert_awaited_once_with(expected_category)
    service.repo.get_entity_org_and_year.assert_awaited_once_with(entity_type, 123)
    assert comment.organization_id == 42
    # compliance_year is only meaningful for compliance reports; the fake
    # returns 2025 for all but the assertion is on the helper wiring.
    assert comment.compliance_year == 2025
    assert comment.comment_category_id == 11
    assert comment.comment_search_text == "hello"
    assert comment.comment_search_vector is not None  # SQL expression


@pytest.mark.anyio
async def test_populate_comment_metadata_explicit_category_wins():
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_category_id_by_name.return_value = 77

    comment = InternalComment(comment="<p>x</p>")
    await service._populate_comment_metadata(
        comment,
        entity_type=EntityTypeEnum.TRANSFER,
        entity_id=1,
        category_display_name="Organization details",
    )

    service.repo.get_category_id_by_name.assert_awaited_once_with(
        "Organization details"
    )
    assert comment.comment_category_id == 77


@pytest.mark.anyio
async def test_create_internal_comment_populates_all_metadata():
    """AC: All five metadata columns are populated on create."""
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_entity_org_and_year.return_value = (3, 2024)
    service.repo.get_category_id_by_name.return_value = 5
    service.repo.create_internal_comment.return_value = SimpleNamespace(
        internal_comment_id=1,
        comment="<p>hi</p>",
        audience_scope="Analyst",
        visibility="Internal",
        create_user="mockuser",
        create_date=None,
        update_date=None,
        full_name="Mock User",
    )

    payload = InternalCommentCreateSchema(
        entity_type=EntityTypeEnum.COMPLIANCE_REPORT,
        entity_id=10,
        comment="<p>hi</p>",
        visibility=CommentVisibilityEnum.INTERNAL,
    )
    await service.create_internal_comment(payload)

    created = service.repo.create_internal_comment.await_args.args[0]
    assert created.organization_id == 3
    assert created.compliance_year == 2024
    assert created.comment_category_id == 5
    assert created.comment_search_text == "hi"
    assert created.comment_search_vector is not None


@pytest.mark.anyio
async def test_update_internal_comment_refreshes_search_text_and_vector():
    """AC: search_text and search_vector are refreshed on edit."""
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_internal_comment_by_id.return_value = SimpleNamespace(
        internal_comment_id=5,
        comment="<p>old</p>",
        audience_scope="Analyst",
        visibility="Internal",
    )
    service.repo.update_internal_comment.return_value = SimpleNamespace(
        internal_comment_id=5,
        comment="<p>new</p>",
        audience_scope="Analyst",
        visibility="Internal",
        create_user="mockuser",
        create_date=None,
        update_date=None,
        full_name="Mock User",
    )

    await service.update_internal_comment(
        5,
        InternalCommentUpdateSchema(comment="<p>new <b>edited</b></p>"),
    )

    call_kwargs = service.repo.update_internal_comment.await_args.kwargs
    assert call_kwargs["comment_search_text"] == "new edited"
    assert call_kwargs["comment_search_vector"] is not None


# ======================================================================
# Organization Comment Log read view
# ======================================================================
@pytest.mark.anyio
async def test_get_organization_comments_bcid_other_org_forbidden():
    """AC: BCeID requesting another org's log gets 403."""
    service = _build_service_with_user_roles([RoleEnum.SUPPLIER])
    service.request.user = SimpleNamespace(
        role_names=[RoleEnum.SUPPLIER],
        keycloak_username="bceid-user",
        organization=SimpleNamespace(organization_id=10),
    )

    with pytest.raises(HTTPException) as exc:
        await service.get_organization_comments(organization_id=99)
    assert exc.value.status_code == 403
    service.repo.get_comments_for_organization.assert_not_called()


@pytest.mark.anyio
async def test_get_organization_comments_bcid_own_org_public_only():
    """AC: BCeID for own org only sees Public comments."""
    service = _build_service_with_user_roles([RoleEnum.SUPPLIER])
    service.request.user = SimpleNamespace(
        role_names=[RoleEnum.SUPPLIER],
        keycloak_username="bceid-user",
        organization=SimpleNamespace(organization_id=10),
    )
    service.repo.get_comments_for_organization.return_value = ([], 0)

    await service.get_organization_comments(organization_id=10)

    service.repo.get_comments_for_organization.assert_awaited_once()
    call_kwargs = service.repo.get_comments_for_organization.await_args.kwargs
    assert call_kwargs["organization_id"] == 10
    assert call_kwargs["page"] == 1
    assert call_kwargs["size"] == 25
    assert call_kwargs["visibility_filter"] == "Public"


@pytest.mark.anyio
async def test_get_organization_comments_ia_staff_only_sees_ia_entities():
    roles = [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST]
    service = _build_service_with_user_roles(roles)
    service.request.user = SimpleNamespace(
        role_names=roles,
        keycloak_username="ia-analyst",
        organization=None,
    )
    service.repo.get_comments_for_organization.return_value = ([], 0)

    await service.get_organization_comments(organization_id=10)

    call_kwargs = service.repo.get_comments_for_organization.await_args.kwargs
    accessible_entity_types = set(call_kwargs["accessible_entity_types"])
    assert call_kwargs["visibility_filter"] is None
    assert call_kwargs["can_view_modern_ia_comments"] is True
    assert EntityTypeEnum.INITIATIVE_AGREEMENT.value in accessible_entity_types
    assert EntityTypeEnum.DESIGNATED_ACTION.value in accessible_entity_types
    assert EntityTypeEnum.TRANSFER.value not in accessible_entity_types
    assert EntityTypeEnum.COMPLIANCE_REPORT.value not in accessible_entity_types


@pytest.mark.anyio
async def test_comment_log_hides_ci_comment_without_ci_role():
    service = _build_service_with_user_roles([RoleEnum.SUPPLIER, RoleEnum.TRANSFER])
    service.request.user = SimpleNamespace(
        role_names=[RoleEnum.SUPPLIER, RoleEnum.TRANSFER],
        keycloak_username="mockuser",
        organization=SimpleNamespace(organization_id=7),
    )
    service.repo.get_comments_for_organization.return_value = (
        [
            {
                "internal_comment_id": 99,
                "comment": "Public CI comment",
                "plain_text_comment": "Public CI comment",
                "organization_id": 7,
                "organization_name": "Org",
                "compliance_year": 2025,
                "visibility": "Public",
                "audience_scope": None,
                "create_user": "mockuser",
                "create_date": None,
                "update_date": None,
                "category": "CI Application",
                "full_name": "Mock User",
                "entity_type": EntityTypeEnum.CI_APPLICATION.value,
                "entity_id": 123,
                "documents": [
                    {
                        "document_id": 1,
                        "file_name": "evidence.pdf",
                        "file_size": 100,
                    }
                ],
            }
        ],
        1,
    )

    result = await service.get_organization_comments(organization_id=7)

    assert result.comments == []


@pytest.mark.anyio
async def test_comment_log_hides_agreement_attachments_from_portal_users():
    service = _build_service_with_user_roles([RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT])
    service.request.user = SimpleNamespace(
        role_names=[RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT],
        keycloak_username="proponent",
        organization=SimpleNamespace(organization_id=7),
    )
    service.repo.get_comments_for_organization.return_value = (
        [
            {
                "internal_comment_id": 100,
                "comment": "Public agreement comment",
                "plain_text_comment": "Public agreement comment",
                "organization_id": 7,
                "organization_name": "Org",
                "compliance_year": 2025,
                "visibility": "Public",
                "audience_scope": None,
                "create_user": "staff",
                "create_date": None,
                "update_date": None,
                "category": "Agreement",
                "full_name": "Staff User",
                "entity_type": EntityTypeEnum.INITIATIVE_AGREEMENT.value,
                "entity_id": 42,
                "record_kind": "agreement",
                "documents": [{"document_id": 2, "file_name": "internal.pdf"}],
            }
        ],
        1,
    )

    result = await service.get_organization_comments(organization_id=7)

    assert result.comments[0].comment == "Public agreement comment"
    assert result.comments[0].documents == []


@pytest.mark.anyio
@pytest.mark.parametrize(
    "role,can_read",
    [
        (RoleEnum.ANALYST, False),
        (RoleEnum.ADMINISTRATOR, True),
        (RoleEnum.SYSTEM_ADMIN, True),
    ],
)
async def test_idir_comment_log_applies_modern_agreement_roles(role, can_read):
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT, role])
    service.request.user = SimpleNamespace(
        role_names=[RoleEnum.GOVERNMENT, role],
        keycloak_username="reader",
        organization=None,
    )
    row = {
        "internal_comment_id": 101,
        "comment": "Feature scoped public comment",
        "plain_text_comment": "Feature scoped public comment",
        "organization_id": 7,
        "organization_name": "Org",
        "compliance_year": 2025,
        "visibility": "Public",
        "audience_scope": None,
        "create_user": "staff",
        "create_date": None,
        "update_date": None,
        "category": "Feature comment",
        "full_name": "Staff User",
        "entity_type": EntityTypeEnum.INITIATIVE_AGREEMENT.value,
        "entity_id": 42,
        "record_kind": "agreement",
        "documents": [],
    }
    row["create_user"] = "reader"
    service.repo.get_comments_for_organization.return_value = ([row], 1)

    result = await service.get_organization_comments(organization_id=7)

    assert [comment.internal_comment_id for comment in result.comments] == (
        [101] if can_read else []
    )
    assert all(not comment.can_edit for comment in result.comments)
    call_kwargs = service.repo.get_comments_for_organization.await_args.kwargs
    assert call_kwargs["can_view_modern_ia_comments"] is can_read
    assert call_kwargs["can_view_legacy_ia_comments"] is True
    assert call_kwargs["can_view_unapproved_legacy_awards"] is True


@pytest.mark.parametrize(
    "entity_type",
    [EntityTypeEnum.DESIGNATED_ACTION, EntityTypeEnum.LCJFIP_APPLICATION],
)
def test_general_idir_roles_do_not_bypass_feature_comment_roles(entity_type):
    service = _build_service_with_user_roles([RoleEnum.ANALYST])
    service.request.user = SimpleNamespace(role_names=[RoleEnum.ANALYST])

    with pytest.raises(HTTPException):
        service._require_comment_entity_role(
            entity_type,
            agreement=(
                SimpleNamespace(record_kind="agreement")
                if entity_type == EntityTypeEnum.DESIGNATED_ACTION
                else None
            ),
        )


@pytest.mark.anyio
async def test_get_organization_comments_idir_sees_internal_and_public():
    """AC: IDIR sees Internal + Public (no visibility filter)."""
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_comments_for_organization.return_value = ([], 0)

    await service.get_organization_comments(organization_id=10, page=2, size=25)

    service.repo.get_comments_for_organization.assert_awaited_once()
    call_kwargs = service.repo.get_comments_for_organization.await_args.kwargs
    assert call_kwargs["organization_id"] == 10
    assert call_kwargs["page"] == 2
    assert call_kwargs["size"] == 25
    assert call_kwargs["visibility_filter"] is None


@pytest.mark.anyio
async def test_get_organization_comments_pagination_metadata():
    """AC: page/size/total/totalPages reflect the request and result count."""
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    sample_row = {
        "internal_comment_id": 1,
        "comment": "<p>x</p>",
        "plain_text_comment": "x",
        "organization_id": 5,
        "organization_name": "Org",
        "compliance_year": 2025,
        "visibility": "Internal",
        "audience_scope": "Analyst",
        "create_user": "mockuser",
        "create_date": None,
        "update_date": None,
        "category": "Compliance notes",
        "full_name": "Mock User",
        "entity_type": "complianceReport",
        "entity_id": 42,
    }
    service.repo.get_comments_for_organization.return_value = ([sample_row], 51)

    result = await service.get_organization_comments(organization_id=5, page=2, size=25)
    assert result.pagination.page == 2
    assert result.pagination.size == 25
    assert result.pagination.total == 51
    assert result.pagination.total_pages == 3
    assert len(result.comments) == 1
    # canEdit true when the requesting user created the comment.
    assert result.comments[0].can_edit is True


@pytest.mark.anyio
async def test_get_organization_comments_can_edit_false_for_other_user():
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    row = {
        "internal_comment_id": 2,
        "comment": "x",
        "plain_text_comment": "x",
        "organization_id": 5,
        "organization_name": "Org",
        "compliance_year": 2025,
        "visibility": "Internal",
        "audience_scope": "Analyst",
        "create_user": "someone-else",
        "create_date": None,
        "update_date": None,
        "category": "Compliance notes",
        "full_name": "Other User",
        "entity_type": "complianceReport",
        "entity_id": 1,
    }
    service.repo.get_comments_for_organization.return_value = ([row], 1)

    result = await service.get_organization_comments(organization_id=5)
    assert result.comments[0].can_edit is False


@pytest.mark.anyio
async def test_get_organization_comments_can_edit_true_for_shared_company_overview():
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT, RoleEnum.ANALYST])
    row = {
        "internal_comment_id": 3,
        "comment": "x",
        "plain_text_comment": "x",
        "organization_id": 5,
        "organization_name": "Org",
        "compliance_year": None,
        "visibility": "Internal",
        "audience_scope": "Analyst",
        "create_user": "someone-else",
        "create_date": None,
        "update_date": None,
        "update_user": None,
        "update_full_name": None,
        "category": "Company Overview",
        "full_name": "Other User",
        "entity_type": "Organization",
        "entity_id": 5,
    }
    service.repo.get_comments_for_organization.return_value = ([row], 1)

    result = await service.get_organization_comments(organization_id=5)
    assert result.comments[0].can_edit is True


@pytest.mark.anyio
async def test_org_comment_feed_omits_public_comments_for_unassigned_feature_roles():
    service = _build_service_with_user_roles([RoleEnum.SUPPLIER, RoleEnum.TRANSFER])
    row = {
        "internal_comment_id": 90,
        "comment": "Restricted report comment",
        "plain_text_comment": "Restricted report comment",
        "organization_id": 7,
        "organization_name": "Org",
        "compliance_year": 2025,
        "visibility": "Public",
        "audience_scope": None,
        "create_user": "compliance.user",
        "create_date": None,
        "update_date": None,
        "update_user": None,
        "update_full_name": None,
        "category": "Compliance notes",
        "full_name": "Compliance User",
        "entity_type": "complianceReport",
        "entity_id": 12,
    }
    service.repo.get_comments_for_organization.return_value = ([row], 1)

    result = await service.get_organization_comments(organization_id=7)

    assert result.comments == []


# ======================================================================
# Comment Log filters & search (tickets #4452 / #4453)
# ======================================================================
from datetime import date

from lcfs.web.api.internal_comment.schema import (
    CommentSortFieldEnum,
    CommentSortOrderEnum,
    OrganizationCommentsFilterSchema,
)


@pytest.mark.anyio
async def test_get_organization_comments_passes_all_filters_to_repo():
    """AC: every filter param is forwarded to the repository in SQL."""
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_comments_for_organization.return_value = ([], 0)

    filters = OrganizationCommentsFilterSchema(
        category="Transfer notes",
        compliance_year=2024,
        date_from=date(2024, 1, 1),
        date_to=date(2024, 12, 31),
        visibility=CommentVisibilityEnum.INTERNAL,
        search="transfer",
        sort_by=CommentSortFieldEnum.UPDATE_DATE,
        sort_order=CommentSortOrderEnum.ASC,
    )
    await service.get_organization_comments(organization_id=5, filters=filters)

    call_kwargs = service.repo.get_comments_for_organization.await_args.kwargs
    assert call_kwargs["category"] == "Transfer notes"
    assert call_kwargs["compliance_year"] == 2024
    assert call_kwargs["date_from"] == date(2024, 1, 1)
    assert call_kwargs["date_to"] == date(2024, 12, 31)
    assert call_kwargs["visibility_filter"] == "Internal"
    assert call_kwargs["search"] == "transfer"
    assert call_kwargs["sort_by"] == "update_date"
    assert call_kwargs["sort_order"] == "asc"


@pytest.mark.anyio
async def test_get_organization_comments_bceid_visibility_param_ignored():
    """AC: BCeID callers cannot escape the Public clamp via the visibility filter."""
    service = _build_service_with_user_roles([RoleEnum.SUPPLIER])
    service.request.user = SimpleNamespace(
        role_names=[RoleEnum.SUPPLIER],
        keycloak_username="bceid-user",
        organization=SimpleNamespace(organization_id=10),
    )
    service.repo.get_comments_for_organization.return_value = ([], 0)

    filters = OrganizationCommentsFilterSchema(
        visibility=CommentVisibilityEnum.INTERNAL,  # smuggled
    )
    await service.get_organization_comments(organization_id=10, filters=filters)

    call_kwargs = service.repo.get_comments_for_organization.await_args.kwargs
    # Visibility forced to Public regardless of input.
    assert call_kwargs["visibility_filter"] == "Public"


@pytest.mark.anyio
async def test_get_organization_comments_idir_visibility_filter_honored():
    """AC: IDIR callers may narrow visibility via the param."""
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_comments_for_organization.return_value = ([], 0)

    filters = OrganizationCommentsFilterSchema(
        visibility=CommentVisibilityEnum.INTERNAL,
    )
    await service.get_organization_comments(organization_id=10, filters=filters)
    call_kwargs = service.repo.get_comments_for_organization.await_args.kwargs
    assert call_kwargs["visibility_filter"] == "Internal"


@pytest.mark.anyio
async def test_get_organization_comments_size_capped_at_100():
    """Service must cap page size to 100."""
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_comments_for_organization.return_value = ([], 0)

    await service.get_organization_comments(organization_id=1, size=10_000)
    call_kwargs = service.repo.get_comments_for_organization.await_args.kwargs
    assert call_kwargs["size"] == 100


@pytest.mark.anyio
async def test_get_organization_comments_defaults_when_no_filters_passed():
    """No filters → all optional params default to None / create_date desc."""
    service = _build_service_with_user_roles([RoleEnum.GOVERNMENT])
    service.repo.get_comments_for_organization.return_value = ([], 0)

    await service.get_organization_comments(organization_id=1)
    call_kwargs = service.repo.get_comments_for_organization.await_args.kwargs
    assert call_kwargs["category"] is None
    assert call_kwargs["compliance_year"] is None
    assert call_kwargs["date_from"] is None
    assert call_kwargs["date_to"] is None
    assert call_kwargs["search"] is None
    assert call_kwargs["sort_by"] == "create_date"
    assert call_kwargs["sort_order"] == "desc"
