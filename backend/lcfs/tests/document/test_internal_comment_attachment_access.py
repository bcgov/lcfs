"""Unit tests for DocumentService.verify_internal_comment_access.

Attachment access "matches comment permissions" (issue #4514):
  * write (add/remove attachment): comment author only
  * read (list/download): government staff see all; everyone else only Public
    comments, on a compliance report or CI application belonging to their own
    organization
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    RECORD_KIND_AGREEMENT,
)
from lcfs.services.s3.client import DocumentService
from lcfs.web.api.internal_comment.schema import EntityTypeEnum
from lcfs.web.api.initiative_agreement.workflow import (
    LIFECYCLE_STATUS_DRAFT,
    LIFECYCLE_STATUS_UNDERWAY,
)


def _service_with_comment(
    comment,
    owner_organization_ids=(),
    agreement=None,
    on_draft_lcjfip=False,
    entity_type=None,
):
    """Build a DocumentService with a mocked db.

    ``get()`` returns the comment; ``execute()`` stands in for the live
    lookups of the organizations owning the comment's readable entities and
    of the initiative agreement the comment belongs to, if any. Whether the
    comment is on a Draft LCJFIP application is stubbed separately; the API
    tests in tests/lcjfip run that query for real.
    """
    rows = [(organization_id,) for organization_id in owner_organization_ids]
    result = SimpleNamespace(
        all=lambda: rows,
        scalars=lambda: SimpleNamespace(first=lambda: agreement),
        scalar_one_or_none=lambda: None,
    )
    service = DocumentService.__new__(DocumentService)
    service.db = SimpleNamespace(
        get=AsyncMock(return_value=comment),
        execute=AsyncMock(return_value=result),
    )
    service._is_comment_on_draft_lcjfip_application = AsyncMock(
        return_value=on_draft_lcjfip
    )
    if entity_type is None:
        entity_type = (
            EntityTypeEnum.INITIATIVE_AGREEMENT
            if agreement is not None
            else (
                EntityTypeEnum.LCJFIP_APPLICATION
                if on_draft_lcjfip
                else EntityTypeEnum.CI_APPLICATION
            )
        )
    service._get_internal_comment_entity = AsyncMock(return_value=(entity_type, 1))
    return service


def _agreement(lifecycle_status):
    return SimpleNamespace(
        record_kind=RECORD_KIND_AGREEMENT,
        current_status=SimpleNamespace(status="Approved"),
        lifecycle_status=SimpleNamespace(status=lifecycle_status),
    )


def _comment(create_user="author", visibility="Internal"):
    return SimpleNamespace(create_user=create_user, visibility=visibility)


def _user(username="author", roles=None, organization_id=None):
    return SimpleNamespace(
        keycloak_username=username,
        role_names=roles if roles is not None else [],
        organization_id=organization_id,
    )


@pytest.mark.anyio
async def test_author_can_write():
    service = _service_with_comment(_comment(create_user="author"))
    result = await service.verify_internal_comment_access(
        1, _user(username="author", roles=[RoleEnum.GOVERNMENT]), write=True
    )
    assert result is not None


@pytest.mark.anyio
async def test_non_author_cannot_write():
    service = _service_with_comment(_comment(create_user="someone_else"))
    with pytest.raises(HTTPException) as exc:
        await service.verify_internal_comment_access(
            1, _user(username="author", roles=[RoleEnum.GOVERNMENT]), write=True
        )
    assert exc.value.status_code == 403


@pytest.mark.anyio
async def test_missing_comment_raises_404():
    service = _service_with_comment(None)
    with pytest.raises(HTTPException) as exc:
        await service.verify_internal_comment_access(
            999, _user(roles=[RoleEnum.GOVERNMENT]), write=False
        )
    assert exc.value.status_code == 404


@pytest.mark.anyio
async def test_government_can_read_internal():
    service = _service_with_comment(_comment(visibility="Internal"))
    result = await service.verify_internal_comment_access(
        1, _user(username="reader", roles=[RoleEnum.GOVERNMENT]), write=False
    )
    assert result is not None


@pytest.mark.anyio
async def test_non_government_can_read_public_on_own_organization():
    service = _service_with_comment(
        _comment(visibility="Public"), owner_organization_ids=(5,)
    )
    result = await service.verify_internal_comment_access(
        1,
        _user(
            username="bceid",
            roles=[RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT],
            organization_id=5,
        ),
        write=False,
    )
    assert result is not None


@pytest.mark.anyio
async def test_non_government_cannot_read_public_on_another_organization():
    """Public visibility is not an organization scope."""
    service = _service_with_comment(
        _comment(visibility="Public"), owner_organization_ids=(5,)
    )
    with pytest.raises(HTTPException) as exc:
        await service.verify_internal_comment_access(
            1,
            _user(
                username="bceid",
                roles=[RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT],
                organization_id=6,
            ),
            write=False,
        )
    assert exc.value.status_code == 403


@pytest.mark.anyio
async def test_non_government_cannot_read_comment_with_no_readable_entity():
    """A comment on a Transfer, an agreement, or nothing at all resolves to no
    readable organization and is refused."""
    service = _service_with_comment(
        _comment(visibility="Public"), owner_organization_ids=()
    )
    with pytest.raises(HTTPException) as exc:
        await service.verify_internal_comment_access(
            1,
            _user(
                username="bceid",
                roles=[RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT],
                organization_id=5,
            ),
            write=False,
        )
    assert exc.value.status_code == 403


@pytest.mark.anyio
async def test_non_government_without_an_organization_cannot_read():
    service = _service_with_comment(
        _comment(visibility="Public"), owner_organization_ids=(5,)
    )
    with pytest.raises(HTTPException) as exc:
        await service.verify_internal_comment_access(
            1,
            _user(
                username="bceid",
                roles=[RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT],
                organization_id=None,
            ),
            write=False,
        )
    assert exc.value.status_code == 403


@pytest.mark.anyio
async def test_non_government_cannot_read_internal():
    service = _service_with_comment(
        _comment(visibility="Internal"), owner_organization_ids=(5,)
    )
    with pytest.raises(HTTPException) as exc:
        await service.verify_internal_comment_access(
            1,
            _user(
                username="bceid",
                roles=[RoleEnum.SUPPLIER, RoleEnum.CI_APPLICANT],
                organization_id=5,
            ),
            write=False,
        )
    assert exc.value.status_code == 403


@pytest.mark.anyio
@pytest.mark.parametrize(
    "username,roles,allowed",
    [
        ("author", [RoleEnum.GOVERNMENT], True),
        ("other", [RoleEnum.GOVERNMENT], False),
        ("admin", [RoleEnum.GOVERNMENT, RoleEnum.ADMINISTRATOR], True),
        ("author", [RoleEnum.SUPPLIER], False),
        ("author", [RoleEnum.ADMINISTRATOR], False),
    ],
)
async def test_penalty_log_attachment_modification_matches_comment_permissions(
    username, roles, allowed
):
    service = _service_with_comment(_comment())
    service.db.execute.return_value.scalar_one_or_none = lambda: 1
    if allowed:
        await service.verify_internal_comment_access(
            1, _user(username, roles), write=True
        )
    else:
        with pytest.raises(HTTPException) as exc:
            await service.verify_internal_comment_access(
                1, _user(username, roles), write=True
            )
        assert exc.value.status_code == 403


@pytest.mark.anyio
@pytest.mark.parametrize("write", [False, True], ids=["read", "write"])
async def test_a_comment_on_a_draft_agreement_reads_as_missing_outside_government(
    write,
):
    """A draft agreement is hidden from the organization (#5553), its comment
    threads included, so the attachments on those comments are too: not
    listed, downloaded, added or removed, even by the comment's author."""
    service = _service_with_comment(
        _comment(create_user="author", visibility="Public"),
        owner_organization_ids=(7,),
        agreement=_agreement(LIFECYCLE_STATUS_DRAFT),
    )
    with pytest.raises(HTTPException) as exc:
        await service.verify_internal_comment_access(
            1,
            _user(
                username="author",
                roles=[RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT],
                organization_id=7,
            ),
            write=write,
        )
    assert exc.value.status_code == 404


@pytest.mark.anyio
async def test_government_reads_attachments_on_a_draft_agreements_comment():
    """Government prepares the draft (#5553), so its comments' files are
    government's to read."""
    service = _service_with_comment(
        _comment(), agreement=_agreement(LIFECYCLE_STATUS_DRAFT)
    )
    result = await service.verify_internal_comment_access(
        1,
        _user(
            username="reader",
            roles=[RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST],
        ),
        write=False,
    )
    assert result is not None


@pytest.mark.anyio
@pytest.mark.parametrize("write", [False, True], ids=["read", "write"])
async def test_a_comment_on_a_draft_lcjfip_application_reads_as_missing_to_government(
    write,
):
    """A Draft LCJFIP application is still the applicant's own (#5532), so
    government can't list, download, add or remove its comments' files."""
    service = _service_with_comment(
        _comment(create_user="author"), on_draft_lcjfip=True
    )
    with pytest.raises(HTTPException) as exc:
        await service.verify_internal_comment_access(
            1,
            _user(username="author", roles=[RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST]),
            write=write,
        )
    assert exc.value.status_code == 404


@pytest.mark.anyio
async def test_the_applicant_reads_attachments_on_its_draft_lcjfip_application():
    service = _service_with_comment(
        _comment(visibility="Public"),
        owner_organization_ids=[7],
        on_draft_lcjfip=True,
    )
    result = await service.verify_internal_comment_access(
        1,
        _user(
            username="reader",
            roles=[RoleEnum.LCJFIP_APPLICANT],
            organization_id=7,
        ),
        write=False,
    )
    assert result is not None
    service._is_comment_on_draft_lcjfip_application.assert_not_awaited()


@pytest.mark.anyio
async def test_government_reads_attachments_on_an_underway_agreements_comment():
    service = _service_with_comment(
        _comment(), agreement=_agreement(LIFECYCLE_STATUS_UNDERWAY)
    )
    result = await service.verify_internal_comment_access(
        1,
        _user(
            username="reader",
            roles=[RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST],
        ),
        write=False,
    )
    assert result is not None


@pytest.mark.anyio
@pytest.mark.parametrize("role", [RoleEnum.ADMINISTRATOR, RoleEnum.SYSTEM_ADMIN])
async def test_administrative_agreement_attachment_access_is_read_only(role):
    service = _service_with_comment(
        _comment(), agreement=_agreement(LIFECYCLE_STATUS_UNDERWAY)
    )
    user = _user(roles=[RoleEnum.GOVERNMENT, role])

    assert await service.verify_internal_comment_access(1, user) is not None
    with pytest.raises(HTTPException) as exc:
        await service.verify_internal_comment_access(1, user, write=True)
    assert exc.value.status_code == 403


@pytest.mark.anyio
async def test_general_analyst_cannot_read_modern_ia_comment_attachments():
    service = _service_with_comment(
        _comment(visibility="Public"),
        owner_organization_ids=(7,),
        agreement=_agreement(LIFECYCLE_STATUS_UNDERWAY),
    )
    with pytest.raises(HTTPException) as exc:
        await service.verify_internal_comment_access(
            1,
            _user(
                username="analyst",
                roles=[RoleEnum.GOVERNMENT, RoleEnum.ANALYST],
            ),
            write=False,
        )
    assert exc.value.status_code == 403
