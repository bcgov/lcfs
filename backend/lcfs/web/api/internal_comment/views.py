import structlog
from typing import List, Optional
from datetime import date
from botocore.client import BaseClient
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Body,
    Depends,
    Query,
    status,
    Request,
    HTTPException,
)

from lcfs.db import dependencies
from lcfs.web.core.decorators import view_handler
from .services import InternalCommentService

from .schema import (
    CommentSortFieldEnum,
    CommentSortOrderEnum,
    CommentVisibilityEnum,
    InternalCommentCreateSchema,
    InternalCommentUpdateSchema,
    InternalCommentResponseSchema,
    MentionableUserSchema,
    OrganizationCommentsFilterSchema,
    OrganizationCommentsResponseSchema,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.services.s3.dependency import get_s3_client

logger = structlog.get_logger(__name__)
router = APIRouter()
org_comments_router = APIRouter()
get_async_db = dependencies.get_async_db_session


@router.delete("/{internal_comment_id}", status_code=status.HTTP_204_NO_CONTENT)
@view_handler([RoleEnum.GOVERNMENT])
async def delete_comment(
    request: Request,
    internal_comment_id: int,
    background_tasks: BackgroundTasks,
    service: InternalCommentService = Depends(),
    db: AsyncSession = Depends(get_async_db, scope="function"),
    s3_client: BaseClient = Depends(get_s3_client),
) -> None:
    # Import lazily because DocumentService's parent services import this router.
    from lcfs.services.s3.client import DocumentService

    document_service = DocumentService(db=db, s3_client=s3_client)
    file_keys = await service.delete_internal_comment(
        internal_comment_id, document_service
    )
    # Runs after the response, so after the database transaction has committed.
    background_tasks.add_task(document_service.delete_storage_objects, file_keys)


@org_comments_router.get(
    "/{organization_id}/comments",
    response_model=OrganizationCommentsResponseSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.GOVERNMENT, RoleEnum.SUPPLIER])
async def get_organization_comments(
    request: Request,
    organization_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(25, ge=1, le=100),
    category: Optional[str] = Query(None, description="Exact category display name."),
    compliance_year: Optional[int] = Query(None, description="Compliance year."),
    date_from: Optional[date] = Query(
        None, description="Inclusive create_date lower bound."
    ),
    date_to: Optional[date] = Query(
        None, description="Inclusive create_date upper bound."
    ),
    visibility: Optional[CommentVisibilityEnum] = Query(
        None,
        description="IDIR only; ignored for BCeID (always Public).",
    ),
    search: Optional[str] = Query(
        None,
        max_length=500,
        description=(
            "Full-text keyword search. Expanded to organization "
            "name/operating_name when category='Organization details', or "
            "to the author's name/email when category='Person'."
        ),
    ),
    sort_by: CommentSortFieldEnum = Query(
        CommentSortFieldEnum.CREATE_DATE, description="create_date | update_date"
    ),
    sort_order: CommentSortOrderEnum = Query(
        CommentSortOrderEnum.DESC, description="asc | desc"
    ),
    service: InternalCommentService = Depends(),
):
    """
    Organization-scoped Comment Log feed. IDIR sees Internal + Public and may
    filter via ``visibility``; BCeID sees Public only and only for their own
    organization (otherwise ``403``).
    """
    filters = OrganizationCommentsFilterSchema(
        category=category,
        compliance_year=compliance_year,
        date_from=date_from,
        date_to=date_to,
        visibility=visibility,
        search=(search.strip() if isinstance(search, str) else search) or None,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return await service.get_organization_comments(
        organization_id=organization_id,
        page=page,
        size=size,
        filters=filters,
    )


@router.get(
    "/categories",
    response_model=List[str],
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.GOVERNMENT, RoleEnum.SUPPLIER])
async def get_comment_categories(
    request: Request,
    service: InternalCommentService = Depends(),
):
    """Return all comment category display names ordered by display_order."""
    return await service.get_all_categories()


@router.get(
    "/mentionable-users",
    response_model=List[MentionableUserSchema],
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.GOVERNMENT])
async def get_mentionable_users(
    request: Request,
    q: Optional[str] = Query(None, max_length=100),
    service: InternalCommentService = Depends(),
):
    """Active IDIR users matching ``q``, for the comment @mention lookup."""
    return await service.get_mentionable_users(q)


@router.post(
    "/",
    response_model=InternalCommentResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
@view_handler(
    [
        RoleEnum.GOVERNMENT,
        RoleEnum.CI_APPLICANT,
        RoleEnum.SUPPLIER,
        RoleEnum.IA_PROPONENT,
        RoleEnum.IA_SIGNER,
        RoleEnum.LCJFIP_APPLICANT,
        RoleEnum.LCJFIP_ADMINISTRATOR,
    ]
)
async def create_comment(
    request: Request,
    comment_data: InternalCommentCreateSchema,
    service: InternalCommentService = Depends(),
):
    """
    API endpoint to create a new internal comment. Requires the user to have the 'Government' role.

    Args:
        request (Request): The request object.
        comment_data (InternalCommentCreateSchema): The schema containing the data for the new comment.
        service (InternalCommentService, optional): The service handling the internal comment logic.

    Returns:
        InternalCommentResponseSchema: The created internal comment.
    """
    return await service.create_internal_comment(comment_data)


@router.get(
    "/{entity_type}/{entity_id}",
    response_model=List[InternalCommentResponseSchema],
    status_code=status.HTTP_200_OK,
)
@view_handler(
    [
        RoleEnum.GOVERNMENT,
        RoleEnum.CI_APPLICANT,
        RoleEnum.SUPPLIER,
        RoleEnum.IA_PROPONENT,
        RoleEnum.IA_SIGNER,
        RoleEnum.LCJFIP_APPLICANT,
        RoleEnum.LCJFIP_ADMINISTRATOR,
    ]
)
async def get_comments(
    request: Request,
    entity_type: str,
    entity_id: int,
    service: InternalCommentService = Depends(),
):
    """
    Retrieves all internal comments associated with a specified entity type and ID. Requires 'Government' role.

    Args:
        request (Request): The request object.
        entity_type (str): The type of the entity.
        entity_id (int): The ID of the entity.
        service (InternalCommentService, optional): The service handling the internal comment logic.

    Returns:
        List[InternalCommentResponseSchema]: A list of internal comments associated with the entity.
    """
    return await service.get_internal_comments(entity_type, entity_id)


@router.put("/{internal_comment_id}", response_model=InternalCommentResponseSchema)
@view_handler(
    [
        RoleEnum.GOVERNMENT,
        RoleEnum.CI_APPLICANT,
        RoleEnum.SUPPLIER,
        RoleEnum.IA_PROPONENT,
        RoleEnum.IA_SIGNER,
        RoleEnum.LCJFIP_APPLICANT,
        RoleEnum.LCJFIP_ADMINISTRATOR,
    ]
)
async def update_comment(
    request: Request,
    internal_comment_id: int,
    comment_data: InternalCommentUpdateSchema = Body(...),
    service: InternalCommentService = Depends(),
):
    """
    Updates the text of an existing internal comment. Requires the user to have the 'Government' role.

    Args:
        request (Request): The request object.
        internal_comment_id (int): The ID of the internal comment to be updated.
        comment_data (InternalCommentUpdateSchema): The schema with the new comment text.
        service (InternalCommentService, optional): The service handling the internal comment logic.

    Returns:
        InternalCommentResponseSchema: The updated internal comment.
    """
    # Fetch the existing comment to check the creator
    existing_comment = await service.get_internal_comment_by_id(internal_comment_id)

    if not existing_comment:
        raise HTTPException(status_code=404, detail="Internal comment not found.")
    await service.require_visible_comment(internal_comment_id, write=True)

    current_username = request.user.keycloak_username
    # Administrators may edit any comment; Company Overview is a shared
    # organization statement editable by government analysts; everyone else
    # only edits their own comments.
    user_role_names = request.user.role_names
    is_admin = RoleEnum.ADMINISTRATOR in user_role_names
    if RoleEnum.GOVERNMENT not in user_role_names:
        entity = await service.repo.get_comment_entity(internal_comment_id)
        if entity and entity[0].value == "designatedAction":
            # Portal roles edit only their own DA comments, including users
            # who also administer their organization's account.
            is_admin = False
    is_shared_company_overview = (
        RoleEnum.GOVERNMENT in user_role_names
        and await service.repo.is_organization_comment(internal_comment_id)
    )
    if (
        existing_comment.create_user != current_username
        and not is_admin
        and not is_shared_company_overview
    ):
        raise HTTPException(
            status_code=403, detail="User is not the creator of the comment."
        )

    return await service.update_internal_comment(internal_comment_id, comment_data)
