from typing import List, Optional
from enum import Enum
from datetime import date, datetime
from lcfs.web.api.base import BaseSchema
from lcfs.services.s3.schema import FileResponseSchema
from pydantic import Field, computed_field


# --------------------------------------
# Base Configuration
# --------------------------------------
class BaseConfig:
    from_attributes = True


# --------------------------------------
# Internal Comment
# --------------------------------------
class EntityTypeEnum(str, Enum):
    TRANSFER = "Transfer"
    INITIATIVE_AGREEMENT = "initiativeAgreement"
    DESIGNATED_ACTION = "designatedAction"
    ADMIN_ADJUSTMENT = "administrativeAdjustment"
    ASSESSMENT = "Assessment"
    COMPLIANCE_REPORT = "complianceReport"
    CI_APPLICATION = "ciApplication"
    LCJFIP_APPLICATION = "lcjfipApplication"
    ORGANIZATION = "Organization"
    PENALTY_LOG = "penaltyLog"


class AudienceScopeEnum(str, Enum):
    COMPLIANCE_MANAGER = "Compliance Manager"
    DIRECTOR = "Director"
    ANALYST = "Analyst"


class CommentVisibilityEnum(str, Enum):
    INTERNAL = "Internal"
    PUBLIC = "Public"


class InternalCommentCreateSchema(BaseSchema):
    entity_type: EntityTypeEnum
    entity_id: int
    comment: str
    audience_scope: Optional[AudienceScopeEnum] = None
    visibility: CommentVisibilityEnum = CommentVisibilityEnum.INTERNAL
    comment_category: Optional[str] = None


class InternalCommentUpdateSchema(BaseSchema):
    comment: Optional[str] = None
    audience_scope: Optional[AudienceScopeEnum] = None
    visibility: Optional[CommentVisibilityEnum] = None
    comment_category: Optional[str] = None


class InternalCommentResponseSchema(BaseSchema):
    internal_comment_id: int
    comment: str
    audience_scope: Optional[AudienceScopeEnum] = None
    visibility: CommentVisibilityEnum = CommentVisibilityEnum.INTERNAL
    create_user: Optional[str] = None
    create_date: Optional[datetime] = None
    update_date: Optional[datetime] = None
    update_user: Optional[str] = None
    update_full_name: Optional[str] = None
    full_name: Optional[str] = None
    documents: List[FileResponseSchema] = Field(default_factory=list)


class OrganizationCommentRecordSchema(BaseSchema):
    internal_comment_id: int
    comment: Optional[str] = None
    plain_text_comment: Optional[str] = None
    entity_type: Optional[str] = None
    entity_id: Optional[int] = None
    entity_record_kind: Optional[str] = None
    category: Optional[str] = None
    compliance_year: Optional[int] = None
    organization_id: Optional[int] = None
    organization_name: Optional[str] = None
    visibility: Optional[CommentVisibilityEnum] = None
    audience_scope: Optional[AudienceScopeEnum] = None
    create_user: Optional[str] = None
    full_name: Optional[str] = None
    create_date: Optional[datetime] = None
    update_date: Optional[datetime] = None
    update_user: Optional[str] = None
    update_full_name: Optional[str] = None
    can_edit: bool = False
    documents: List[FileResponseSchema] = Field(default_factory=list)


class OrganizationCommentsPaginationSchema(BaseSchema):
    page: int
    size: int
    total: int
    total_pages: int


class OrganizationCommentsResponseSchema(BaseSchema):
    comments: list[OrganizationCommentRecordSchema]
    pagination: OrganizationCommentsPaginationSchema


class CommentSortFieldEnum(str, Enum):
    CREATE_DATE = "create_date"
    UPDATE_DATE = "update_date"


class CommentSortOrderEnum(str, Enum):
    ASC = "asc"
    DESC = "desc"


class OrganizationCommentsFilterSchema(BaseSchema):
    """Server-side filters for ``GET /organizations/{id}/comments``."""

    category: Optional[str] = None
    compliance_year: Optional[int] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    visibility: Optional[CommentVisibilityEnum] = None
    search: Optional[str] = None
    sort_by: CommentSortFieldEnum = CommentSortFieldEnum.CREATE_DATE
    sort_order: CommentSortOrderEnum = CommentSortOrderEnum.DESC


class MentionableUserSchema(BaseSchema):
    """An IDIR user eligible to be @mentioned in an internal comment."""

    user_profile_id: int
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None

    @computed_field
    @property
    def display_name(self) -> str:
        name = f"{self.first_name or ''} {self.last_name or ''}".strip()
        return name or self.email or str(self.user_profile_id)
