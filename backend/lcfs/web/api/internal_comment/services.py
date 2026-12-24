import json
import re
from html import escape, unescape
from math import ceil
from typing import TYPE_CHECKING, List, Optional

import structlog
from fastapi import Depends, HTTPException, Request
from sqlalchemy import func

from lcfs.db.models.comment.ComplianceReportInternalComment import (
    ComplianceReportInternalComment,
)
from lcfs.db.models.comment.InternalComment import InternalComment
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    RECORD_KIND_LEGACY_AWARD,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.db.models.user.role_domains import (
    IDIR_GENERAL_ACCESS_ROLES,
    INITIATIVE_AGREEMENT_ACCESS_ROLES,
    INITIATIVE_AGREEMENT_COMMENT_READ_ACCESS_ROLES,
    LCJFIP_ACCESS_ROLES,
    LEGACY_AWARD_READ_ACCESS_ROLES,
    LEGACY_AWARD_STAFF_READ_ACCESS_ROLES,
    TRANSACTION_ACCESS_ROLES,
)
from lcfs.services.comment_permissions import can_manage_penalty_comment
from lcfs.web.api.notification.schema import (
    CI_APPLICATION_NOTIFICATION_MAPPER,
    NotificationMessageSchema,
    NotificationRequestSchema,
)
from lcfs.web.api.notification.services import NotificationService
from lcfs.web.core.decorators import service_handler

from .repo import InternalCommentRepository
from .schema import (
    AudienceScopeEnum,
    CommentVisibilityEnum,
    EntityTypeEnum,
    InternalCommentCreateSchema,
    InternalCommentResponseSchema,
    InternalCommentUpdateSchema,
    MentionableUserSchema,
    OrganizationCommentRecordSchema,
    OrganizationCommentsFilterSchema,
    OrganizationCommentsPaginationSchema,
    OrganizationCommentsResponseSchema,
)

logger = structlog.get_logger(__name__)


if TYPE_CHECKING:
    from lcfs.services.s3.client import DocumentService


DEFAULT_CATEGORY_BY_ENTITY: dict[EntityTypeEnum, str] = {
    EntityTypeEnum.COMPLIANCE_REPORT: "Compliance notes",
    EntityTypeEnum.TRANSFER: "Transfer notes",
    EntityTypeEnum.INITIATIVE_AGREEMENT: "IA notes",
    EntityTypeEnum.DESIGNATED_ACTION: "IA notes",
    EntityTypeEnum.ADMIN_ADJUSTMENT: "Penalty notes",
    EntityTypeEnum.CI_APPLICATION: "CI application notes",
    EntityTypeEnum.LCJFIP_APPLICATION: "LCJFIP application notes",
    EntityTypeEnum.ORGANIZATION: "Company Overview",
    EntityTypeEnum.PENALTY_LOG: "Penalty notes",
}


# A tag never contains a raw "<" (editor HTML escapes it as &lt;), and leaving
# it out of the class keeps the match linear on input like "<<<<...".
_HTML_TAG_RE = re.compile(r"<[^<>]*>")
_WHITESPACE_RE = re.compile(r"\s+")
_MENTION_ID_RE = re.compile(r'data-mention-id="(\d+)"')

_ENTITY_LABEL_BY_TYPE: dict[EntityTypeEnum, str] = {
    EntityTypeEnum.COMPLIANCE_REPORT: "a compliance report",
    EntityTypeEnum.TRANSFER: "a transfer",
    EntityTypeEnum.INITIATIVE_AGREEMENT: "an initiative agreement",
    EntityTypeEnum.DESIGNATED_ACTION: "an initiative agreement",
    EntityTypeEnum.ADMIN_ADJUSTMENT: "an administrative adjustment",
    EntityTypeEnum.CI_APPLICATION: "a CI application",
    EntityTypeEnum.LCJFIP_APPLICATION: "an LCJFIP application",
    EntityTypeEnum.ORGANIZATION: "an organization's Company Overview",
    EntityTypeEnum.PENALTY_LOG: "an organization's penalty log",
}


def _extract_mentioned_user_ids(html: Optional[str]) -> List[int]:
    """Mentioned user ids from the raw comment HTML, de-duplicated, in order."""
    if not html:
        return []
    seen: dict[int, None] = {}
    for match in _MENTION_ID_RE.finditer(html):
        seen.setdefault(int(match.group(1)), None)
    return list(seen.keys())


# A mention span as Quill serializes it: an inner span plus zero-width guard
# characters around the visible "@Name". The alternatives and quantifiers are
# written so no two parts can match the same characters (avoids ReDoS). Tag
# bodies exclude "<" as well as ">", so an opener that is never closed stops at
# the next tag instead of scanning to the end of the comment.
_MENTION_SPAN_RE = re.compile(
    r'(<span class="mention" data-mention-id="(\d+)"[^<>]*>)'
    r"(?:[\ufeff\u200b]*<span[^<>]*>[^<]*</span>[\ufeff\u200b]*|[^<]*)"
    r"(</span>)"
)


def _mention_display_name(user) -> str:
    name = f"{user.first_name or ''} {user.last_name or ''}".strip()
    return name or user.keycloak_username


def _rewrite_mention_names(
    html: Optional[str], name_by_id: dict[int, str]
) -> Optional[str]:
    """
    Set each mention's visible text to the user's current name. Mentions of
    users not in `name_by_id` are left as-is.
    """
    if not html or not name_by_id:
        return html

    def _replace(match: re.Match) -> str:
        open_tag, id_str, close_tag = match.groups()
        current_name = name_by_id.get(int(id_str))
        if not current_name:
            return match.group(0)
        current_name = escape(current_name)
        if 'data-mention-name="' in open_tag:
            new_open_tag = re.sub(
                r'data-mention-name="[^"]*"',
                f'data-mention-name="{current_name}"',
                open_tag,
            )
        else:
            new_open_tag = open_tag.replace(
                ">", f' data-mention-name="{current_name}">', 1
            )
        return f"{new_open_tag}@{current_name}{close_tag}"

    return _MENTION_SPAN_RE.sub(_replace, html)


_MENTION_NAME_ATTR_RE = re.compile(r'\s*data-mention-name="[^"]*"')


def _strip_mention_names_for_storage(html: Optional[str]) -> Optional[str]:
    """
    Store mentions by user id only. The name is looked up again on read
    (`_refresh_mention_names`), so it never goes stale.
    """
    if not html or "data-mention-id" not in html:
        return html

    def _replace(match: re.Match) -> str:
        open_tag, _id_str, close_tag = match.groups()
        new_open_tag = _MENTION_NAME_ATTR_RE.sub("", open_tag)
        return f"{new_open_tag}@{close_tag}"

    return _MENTION_SPAN_RE.sub(_replace, html)


def _remove_mention_markup(
    html: Optional[str], name_by_id: dict[int, str]
) -> Optional[str]:
    """Replace mention spans with plain "@Name" text (used for Public comments)."""
    if not html or "data-mention-id" not in html:
        return html

    def _replace(match: re.Match) -> str:
        _open_tag, id_str, _close_tag = match.groups()
        name = name_by_id.get(int(id_str), "user")
        return f"@{escape(name)}"

    return _MENTION_SPAN_RE.sub(_replace, html)


def _build_entity_link_path(
    entity_type: EntityTypeEnum,
    entity_id: int,
    compliance_year: Optional[int],
    initiative_agreement_id: Optional[int] = None,
) -> str:
    """IDIR-facing front-end route for the entity a comment thread hangs off."""
    if entity_type == EntityTypeEnum.COMPLIANCE_REPORT and compliance_year:
        return f"/compliance-reporting/{compliance_year}/{entity_id}"
    if entity_type == EntityTypeEnum.TRANSFER:
        return f"/transfers/{entity_id}"
    if entity_type == EntityTypeEnum.INITIATIVE_AGREEMENT:
        return f"/initiative-agreements/{entity_id}"
    if entity_type == EntityTypeEnum.DESIGNATED_ACTION:
        # The action page lives under its parent agreement; fall back to the
        # actions list if the parent can't be resolved.
        if initiative_agreement_id is None:
            return "/initiative-agreements/designated-actions"
        return (
            f"/initiative-agreements/{initiative_agreement_id}"
            f"/designated-actions/{entity_id}"
        )
    if entity_type == EntityTypeEnum.ADMIN_ADJUSTMENT:
        return f"/admin-adjustment/{entity_id}"
    if entity_type == EntityTypeEnum.CI_APPLICATION:
        return f"/ci-applications/{entity_id}"
    if entity_type == EntityTypeEnum.LCJFIP_APPLICATION:
        return f"/jet-fuel/lcjfip/applications/{entity_id}"
    if entity_type == EntityTypeEnum.ORGANIZATION:
        return f"/organizations/{entity_id}/comment-log"
    if entity_type == EntityTypeEnum.PENALTY_LOG:
        return f"/organizations/{entity_id}/penalty-log"
    return "/notifications"


def sanitize_comment_text(html: Optional[str]) -> str:
    """Strip HTML tags and collapse whitespace. Matches the SQL backfill."""
    if not html:
        return ""
    text = _HTML_TAG_RE.sub(" ", html)
    text = _WHITESPACE_RE.sub(" ", text)
    return text.strip()


class InternalCommentService:
    """
    Service class for handling internal comment-related operations.
    """

    def __init__(
        self,
        request: Request = None,
        repo: InternalCommentRepository = Depends(InternalCommentRepository),
        notification_service: NotificationService = Depends(NotificationService),
    ) -> None:
        """
        Initializes the InternalCommentService with a request object and an
        instance of InternalCommentRepository.

        Args:
            request (Request, optional): The current HTTP request. Defaults to None.
            repo (InternalCommentRepository): The repository instance for internal comment operations.
            notification_service: Notification service for sending notifications.
        """
        self.request = request
        self.repo = repo
        self.notification_service = notification_service

    def _is_government_user(self, entity_type: Optional[EntityTypeEnum] = None) -> bool:
        role_names = self.request.user.role_names
        if any(role in role_names for role in IDIR_GENERAL_ACCESS_ROLES):
            return True

        ia_staff = any(
            role in role_names for role in (RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER)
        )
        ia_feature_entity = entity_type in (
            EntityTypeEnum.INITIATIVE_AGREEMENT,
            EntityTypeEnum.DESIGNATED_ACTION,
            EntityTypeEnum.LCJFIP_APPLICATION,
        )
        if ia_staff and ia_feature_entity:
            return True

        # Preserve the base Government behavior for legacy profiles without a
        # feature-specific IDIR role. IA-only staff are scoped above.
        return RoleEnum.GOVERNMENT in role_names and not ia_staff

    def _user_organization_id(self) -> Optional[int]:
        """The caller's organization id, however the user object carries it."""
        current_user = self.request.user
        user_org = getattr(current_user, "organization", None)
        if user_org is not None:
            return getattr(user_org, "organization_id", None)
        return getattr(current_user, "organization_id", None)

    @staticmethod
    def _can_user_access_comment_entity(
        role_names: List[RoleEnum],
        entity_type: EntityTypeEnum,
        agreement=None,
        record_kind=None,
        *,
        write: bool = False,
    ) -> bool:
        """Check entity access, preserving administrative reads without writes."""
        if entity_type in (
            EntityTypeEnum.INITIATIVE_AGREEMENT,
            EntityTypeEnum.DESIGNATED_ACTION,
        ):
            required_roles = (
                INITIATIVE_AGREEMENT_ACCESS_ROLES
                if write
                else INITIATIVE_AGREEMENT_COMMENT_READ_ACCESS_ROLES
            )
            if (
                record_kind or getattr(agreement, "record_kind", None)
            ) == RECORD_KIND_LEGACY_AWARD:
                required_roles = LEGACY_AWARD_READ_ACCESS_ROLES
            return any(role in role_names for role in required_roles)
        if entity_type == EntityTypeEnum.LCJFIP_APPLICATION:
            return any(role in role_names for role in LCJFIP_ACCESS_ROLES)
        if any(role in role_names for role in IDIR_GENERAL_ACCESS_ROLES):
            return True
        ia_staff = any(
            role in role_names for role in (RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER)
        )
        if RoleEnum.GOVERNMENT in role_names and not ia_staff:
            return True
        roles_by_entity = {
            EntityTypeEnum.TRANSFER: TRANSACTION_ACCESS_ROLES
            + (RoleEnum.SIGNING_AUTHORITY,),
            EntityTypeEnum.ADMIN_ADJUSTMENT: TRANSACTION_ACCESS_ROLES,
            EntityTypeEnum.COMPLIANCE_REPORT: (
                RoleEnum.COMPLIANCE_REPORTING,
                RoleEnum.SIGNING_AUTHORITY,
            ),
            EntityTypeEnum.CI_APPLICATION: (RoleEnum.CI_APPLICANT,),
        }
        required_roles = roles_by_entity.get(entity_type, ())
        return any(role in role_names for role in required_roles)

    def _can_access_comment_entity(
        self,
        entity_type: EntityTypeEnum,
        agreement=None,
        record_kind=None,
        *,
        write: bool = False,
    ) -> bool:
        return self._can_user_access_comment_entity(
            self.request.user.role_names,
            entity_type,
            agreement,
            record_kind,
            write=write,
        )

    async def _filter_mention_recipients(
        self,
        recipients: List[UserProfile],
        entity_type: EntityTypeEnum,
        entity_id: int,
    ) -> List[UserProfile]:
        agreement = None
        if entity_type in (
            EntityTypeEnum.INITIATIVE_AGREEMENT,
            EntityTypeEnum.DESIGNATED_ACTION,
        ):
            agreement = await self.repo.get_parent_initiative_agreement(
                entity_type, entity_id
            )
            if agreement is None:
                return []

        from lcfs.web.api.initiative_agreement.workflow import (
            is_hidden_from,
            is_legacy_award_hidden_from_portal,
        )

        filtered_recipients = []
        is_draft_lcjfip = (
            entity_type == EntityTypeEnum.LCJFIP_APPLICATION
            and await self.repo.is_draft_lcjfip_application(entity_id)
        )
        for recipient in recipients:
            if not self._can_user_access_comment_entity(
                recipient.role_names,
                entity_type,
                agreement,
                getattr(agreement, "record_kind", None),
            ):
                continue
            if agreement and (
                is_hidden_from(agreement, recipient)
                or is_legacy_award_hidden_from_portal(agreement, recipient)
            ):
                continue
            if is_draft_lcjfip:
                continue
            filtered_recipients.append(recipient)
        return filtered_recipients

    def _require_comment_entity_role(
        self,
        entity_type: EntityTypeEnum,
        agreement=None,
        record_kind=None,
        *,
        write: bool = False,
    ) -> None:
        """Keep portal comment roles scoped to the entity types they serve."""
        if not self._can_access_comment_entity(
            entity_type, agreement, record_kind, write=write
        ):
            raise HTTPException(status_code=403, detail="Forbidden resource")

    async def _require_own_organization(
        self, entity_type: EntityTypeEnum, entity_id: int, agreement=None
    ) -> None:
        """
        Assert a non-government caller owns the entity a comment thread hangs
        off.

        Entity type and visibility do not bound which organization a caller
        reaches, so ownership is resolved here as well. An entity that
        resolves to no organization fails closed rather than revealing
        whether it exists.
        """
        self._require_comment_entity_role(entity_type, agreement)
        org_id, _ = await self.repo.get_entity_org_and_year(entity_type, entity_id)
        user_org_id = self._user_organization_id()
        if org_id is None or user_org_id is None or org_id != user_org_id:
            raise HTTPException(status_code=403, detail="Forbidden resource")

    async def _require_visible_initiative_agreement(
        self, entity_type: EntityTypeEnum, entity_id: int
    ):
        """
        A draft agreement that government is still preparing is hidden from
        the organization (#5553). Its comment thread, and those of its
        designated actions, read as missing, like the agreement itself.
        """
        # Imported here: the initiative agreement package imports this
        # service, so a module-level import would be circular.
        from lcfs.web.api.initiative_agreement.workflow import (
            is_hidden_from,
            is_legacy_award_hidden_from_portal,
        )

        if entity_type not in (
            EntityTypeEnum.INITIATIVE_AGREEMENT,
            EntityTypeEnum.DESIGNATED_ACTION,
        ):
            return None
        agreement = await self.repo.get_parent_initiative_agreement(
            entity_type, entity_id
        )
        if agreement is None or is_hidden_from(agreement, self.request.user):
            raise HTTPException(status_code=404, detail="Not found")
        if is_legacy_award_hidden_from_portal(agreement, self.request.user):
            raise HTTPException(status_code=404, detail="Not found")
        return agreement

    async def _require_visible_lcjfip_application(
        self, entity_type: EntityTypeEnum, entity_id: int
    ) -> None:
        """
        A Draft LCJFIP application is the applicant's own, so government
        reads its comment thread as missing, like the application (#5532).
        """
        if (
            entity_type != EntityTypeEnum.LCJFIP_APPLICATION
            or not self._is_government_user(entity_type)
        ):
            return
        if await self.repo.is_draft_lcjfip_application(entity_id):
            raise HTTPException(status_code=404, detail="Not found")

    async def require_visible_comment(self, internal_comment_id: int) -> None:
        """
        A comment on a draft agreement, or on one of its designated actions,
        reads as missing outside government (#5553), like its thread.
        """
        from lcfs.web.api.initiative_agreement.workflow import is_hidden_from

        agreement = await self.repo.get_parent_initiative_agreement_of_comment(
            internal_comment_id
        )
        entity = await self.repo.get_comment_entity(internal_comment_id)
        entity_type = None
        if entity is not None:
            try:
                entity_type = EntityTypeEnum(entity[0])
            except ValueError:
                raise HTTPException(status_code=403, detail="Forbidden resource")
        if entity_type == EntityTypeEnum.INITIATIVE_AGREEMENT and agreement is None:
            raise HTTPException(status_code=404, detail="Not found")
        if entity_type == EntityTypeEnum.INITIATIVE_AGREEMENT:
            self._require_comment_entity_role(entity_type, agreement)
        is_government_user = self._is_government_user(entity_type)

        if not is_government_user:
            if entity is None:
                raise HTTPException(status_code=403, detail="Forbidden resource")
            await self._require_own_organization(entity_type, entity[1], agreement)
            if entity[0] in (
                EntityTypeEnum.COMPLIANCE_REPORT,
                EntityTypeEnum.CI_APPLICATION,
                EntityTypeEnum.DESIGNATED_ACTION,
            ):
                comment = await self.repo.get_internal_comment_by_id(
                    internal_comment_id
                )
                visibility = getattr(comment.visibility, "value", comment.visibility)
                if visibility != CommentVisibilityEnum.PUBLIC.value:
                    raise HTTPException(status_code=403, detail="Forbidden resource")
        if agreement is not None and is_hidden_from(agreement, self.request.user):
            raise HTTPException(status_code=404, detail="Internal comment not found.")
        if is_government_user and entity is not None:
            await self._require_visible_lcjfip_application(entity_type, entity[1])

    async def _send_ci_comment_notification(
        self,
        ci_application_id: int,
        event_key: str,
        notification_type: str,
        origin_user_profile_id: Optional[int],
        related_organization_id: Optional[int] = None,
    ) -> None:
        """Send CI application notifications for public comments."""
        notification_types = CI_APPLICATION_NOTIFICATION_MAPPER.get(event_key, [])
        if not notification_types:
            return
        message_data = {
            "id": ci_application_id,
            "service": "ciApplication",
            "type": notification_type,
        }
        notification_data = NotificationMessageSchema(
            type=notification_type,
            message=json.dumps(message_data),
            related_organization_id=related_organization_id,
            origin_user_profile_id=origin_user_profile_id,
            related_transaction_id=str(ci_application_id),
        )
        try:
            await self.notification_service.send_notification(
                NotificationRequestSchema(
                    notification_types=notification_types,
                    notification_data=notification_data,
                )
            )
        except Exception:
            logger.exception(
                "Failed to send CI application comment notification",
                ci_application_id=ci_application_id,
            )

    async def _refresh_mention_names(
        self, htmls: List[Optional[str]]
    ) -> List[Optional[str]]:
        """Show every mention in `htmls` with the user's current name."""
        ids: set[int] = set()
        for html in htmls:
            ids.update(_extract_mentioned_user_ids(html))
        if not ids:
            return htmls

        try:
            users = await self.repo.get_users_by_ids(list(ids))
            name_by_id = {u.user_profile_id: _mention_display_name(u) for u in users}
        except Exception:
            logger.exception("Failed to refresh @mention display names")
            return htmls

        return [_rewrite_mention_names(html, name_by_id) for html in htmls]

    async def _sanitize_comment_for_visibility(
        self, html: Optional[str], visibility: CommentVisibilityEnum
    ) -> Optional[str]:
        """
        Public comments can't hold mentions of internal staff, so they become
        plain "@Name" text. Internal comments keep id-only mentions.
        """
        if visibility != CommentVisibilityEnum.PUBLIC:
            return _strip_mention_names_for_storage(html)

        ids = _extract_mentioned_user_ids(html)
        if not ids:
            return html

        try:
            users = await self.repo.get_users_by_ids(ids)
            name_by_id = {u.user_profile_id: _mention_display_name(u) for u in users}
        except Exception:
            logger.exception("Failed to resolve @mention names for a public comment")
            name_by_id = {}

        return _remove_mention_markup(html, name_by_id)

    async def _notify_mentioned_users(
        self,
        comment: InternalComment,
        entity_type: EntityTypeEnum,
        entity_id: int,
        mentioned_user_ids: List[int],
    ) -> None:
        """
        Send an in-app and email notification to each mentioned active IDIR
        user except the author. Failures are logged, never raised, so a
        notification problem can't fail the comment save.
        """
        requester = self.request.user
        requester_id = getattr(requester, "user_profile_id", None)
        candidate_ids = [uid for uid in mentioned_user_ids if uid != requester_id]
        if not candidate_ids:
            return

        try:
            recipients = await self.repo.get_active_idir_users_by_ids(candidate_ids)
            recipients = await self._filter_mention_recipients(
                recipients, entity_type, entity_id
            )
            if not recipients:
                return

            commenter_name = (
                f"{getattr(requester, 'first_name', '') or ''} "
                f"{getattr(requester, 'last_name', '') or ''}"
            ).strip() or getattr(requester, "keycloak_username", "A colleague")

            comment_html = (await self._refresh_mention_names([comment.comment]))[0]
            comment_text = sanitize_comment_text(comment_html)
            if len(comment_text) > 500:
                comment_text = comment_text[:500].rstrip() + "…"

            entity_label = _ENTITY_LABEL_BY_TYPE.get(entity_type, "a record")
            initiative_agreement_id = None
            if entity_type == EntityTypeEnum.DESIGNATED_ACTION:
                initiative_agreement_id = (
                    await self.repo.get_initiative_agreement_id_for_action(entity_id)
                )
            link_path = _build_entity_link_path(
                entity_type, entity_id, comment.compliance_year, initiative_agreement_id
            )
            message_payload = json.dumps(
                {
                    "id": entity_id,
                    "service": entity_type.value,
                    "compliancePeriod": comment.compliance_year,
                    "type": "Mention",
                    "linkPath": link_path,
                }
            )

            for recipient in recipients:
                notification_data = NotificationMessageSchema(
                    type="Mention",
                    message=message_payload,
                    related_organization_id=comment.organization_id,
                    origin_user_profile_id=requester_id,
                    related_transaction_id=str(entity_id),
                )
                email_context = {
                    "subject": f"You were mentioned in a comment on {entity_label}",
                    "commenter_name": commenter_name,
                    "comment_text": comment_text,
                    "entity_label": entity_label,
                    "link_path": link_path,
                }
                await self.notification_service.send_mention_notification(
                    recipient_user_profile_id=recipient.user_profile_id,
                    recipient_email=recipient.keycloak_email or recipient.email,
                    notification_data=notification_data,
                    email_context=email_context,
                )
        except Exception:
            logger.exception(
                "Failed to send @mention notifications",
                entity_type=entity_type,
                entity_id=entity_id,
            )

    @service_handler
    async def get_mentionable_users(
        self, query: Optional[str]
    ) -> List[MentionableUserSchema]:
        """Active IDIR users matching *query*, for the @mention lookup."""
        if not self._is_government_user() and not any(
            role in self.request.user.role_names
            for role in (RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER)
        ):
            raise HTTPException(status_code=403, detail="Forbidden resource")
        users = await self.repo.search_mentionable_users(query)
        return [MentionableUserSchema.model_validate(user) for user in users]

    async def _populate_comment_metadata(
        self,
        comment: InternalComment,
        entity_type: Optional[EntityTypeEnum],
        entity_id: Optional[int],
        category_display_name: Optional[str] = None,
    ) -> InternalComment:
        """
        Single source of truth for the Comment Log denormalized columns:
        ``organization_id``, ``compliance_year``, ``comment_category_id``,
        ``comment_search_text``, and ``comment_search_vector``.
        """
        if comment.comment is not None:
            search_text = sanitize_comment_text(comment.comment)
            comment.comment_search_text = search_text
            comment.comment_search_vector = func.to_tsvector("english", search_text)

        if entity_type is not None and entity_id is not None:
            org_id, year = await self.repo.get_entity_org_and_year(
                entity_type, entity_id
            )
            if org_id is not None:
                comment.organization_id = org_id
            if year is not None:
                comment.compliance_year = year

        category_name = category_display_name or (
            DEFAULT_CATEGORY_BY_ENTITY.get(entity_type) if entity_type else None
        )
        if category_name:
            category_id = await self.repo.get_category_id_by_name(category_name)
            if category_id is not None:
                comment.comment_category_id = category_id

        return comment

    def _get_audience_scope_for_user(self) -> Optional[AudienceScopeEnum]:
        role_names = self.request.user.role_names
        if RoleEnum.DIRECTOR in role_names:
            return AudienceScopeEnum.DIRECTOR
        if RoleEnum.ANALYST in role_names:
            return AudienceScopeEnum.ANALYST
        if RoleEnum.COMPLIANCE_MANAGER in role_names:
            return AudienceScopeEnum.COMPLIANCE_MANAGER
        if RoleEnum.GOVERNMENT in role_names:
            return AudienceScopeEnum.ANALYST
        return None

    @service_handler
    async def get_all_categories(self) -> List[str]:
        """Return all comment category display names from the DB, ordered by display_order."""
        return await self.repo.get_all_categories()

    @service_handler
    async def create_internal_comment(
        self, data: InternalCommentCreateSchema
    ) -> InternalCommentResponseSchema:
        """
        Creates a new internal comment based on the provided data schema.

        Args:
            data (InternalCommentCreateSchema): The input data for creating a new internal comment.

        Returns:
            InternalCommentResponseSchema: The created internal comment as a data transfer object.
        """
        agreement = await self._require_visible_initiative_agreement(
            data.entity_type, data.entity_id
        )
        is_government_user = self._is_government_user(data.entity_type)
        if data.entity_type == EntityTypeEnum.INITIATIVE_AGREEMENT:
            self._require_comment_entity_role(data.entity_type, agreement, write=True)
        elif is_government_user:
            self._require_comment_entity_role(data.entity_type, write=True)

        if data.entity_type == EntityTypeEnum.PENALTY_LOG:
            if not is_government_user:
                raise HTTPException(status_code=403, detail="Forbidden resource")
            if not unescape(sanitize_comment_text(data.comment)).strip():
                raise HTTPException(status_code=422, detail="Comment text is required.")
            data.visibility = CommentVisibilityEnum.INTERNAL
            data.comment_category = DEFAULT_CATEGORY_BY_ENTITY[
                EntityTypeEnum.PENALTY_LOG
            ]

        # Company Overview notes are internal working notes — the thread offers
        # no public commenting, so pin the visibility here rather than trusting
        # the client to send it (#4608).
        if data.entity_type == EntityTypeEnum.ORGANIZATION:
            data.visibility = CommentVisibilityEnum.INTERNAL

        # Keep legacy behavior for existing entities and enforce CI-specific visibility rules.
        if not is_government_user:
            if data.entity_type not in (
                EntityTypeEnum.COMPLIANCE_REPORT,
                EntityTypeEnum.CI_APPLICATION,
                EntityTypeEnum.DESIGNATED_ACTION,
                EntityTypeEnum.LCJFIP_APPLICATION,
            ):
                raise HTTPException(status_code=403, detail="Forbidden resource")
            if data.visibility != CommentVisibilityEnum.PUBLIC:
                raise HTTPException(status_code=403, detail="Forbidden resource")
            await self._require_own_organization(
                data.entity_type, data.entity_id, agreement
            )
            data.audience_scope = None
        elif (
            data.visibility == CommentVisibilityEnum.INTERNAL
            and data.audience_scope is None
        ):
            data.audience_scope = self._get_audience_scope_for_user()
            if data.audience_scope is None:
                raise HTTPException(
                    status_code=422,
                    detail="audience_scope is required for internal comments.",
                )
        await self._require_visible_lcjfip_application(data.entity_type, data.entity_id)

        # Enforced here as well as in the editor.
        data.comment = await self._sanitize_comment_for_visibility(
            data.comment, data.visibility
        )

        username = self.request.user.keycloak_username

        if data.entity_type == EntityTypeEnum.ORGANIZATION:
            category_name = (
                data.comment_category
                or DEFAULT_CATEGORY_BY_ENTITY[EntityTypeEnum.ORGANIZATION]
            )
            existing_comment_id = await self.repo.get_latest_organization_comment_id(
                data.entity_id, category_name
            )
            if existing_comment_id is not None:
                transient = InternalComment(comment=data.comment)
                await self._populate_comment_metadata(
                    transient,
                    entity_type=None,
                    entity_id=None,
                    category_display_name=category_name,
                )
                updated_comment = await self.repo.update_internal_comment(
                    internal_comment_id=existing_comment_id,
                    new_comment_text=data.comment,
                    visibility=CommentVisibilityEnum.INTERNAL.value,
                    audience_scope=(
                        data.audience_scope.value
                        if data.audience_scope is not None
                        else None
                    ),
                    comment_category_id=transient.comment_category_id,
                    comment_search_text=transient.comment_search_text,
                    comment_search_vector=transient.comment_search_vector,
                    update_user=username,
                )
                schema = InternalCommentResponseSchema.model_validate(updated_comment)
                schema.comment = (await self._refresh_mention_names([schema.comment]))[
                    0
                ]
                return schema

        comment = InternalComment(
            comment=data.comment,
            audience_scope=data.audience_scope,
            visibility=data.visibility,
            create_user=username,
        )
        await self._populate_comment_metadata(
            comment,
            entity_type=data.entity_type,
            entity_id=data.entity_id,
            category_display_name=data.comment_category,
        )
        created_comment = await self.repo.create_internal_comment(
            comment, data.entity_type, data.entity_id
        )

        if is_government_user and data.visibility == CommentVisibilityEnum.INTERNAL:
            mentioned_user_ids = _extract_mentioned_user_ids(data.comment)
            if mentioned_user_ids:
                await self._notify_mentioned_users(
                    created_comment,
                    data.entity_type,
                    data.entity_id,
                    mentioned_user_ids,
                )

        if not is_government_user and data.entity_type == EntityTypeEnum.CI_APPLICATION:
            await self._send_ci_comment_notification(
                data.entity_id,
                "applicant_activity",
                "CI Application Comment Received",
                (
                    self.request.user.user_profile_id
                    if hasattr(self.request.user, "user_profile_id")
                    else None
                ),
            )
        elif (
            is_government_user
            and data.entity_type == EntityTypeEnum.CI_APPLICATION
            and data.visibility == CommentVisibilityEnum.PUBLIC
        ):
            await self._send_ci_comment_notification(
                data.entity_id,
                "government_action",
                "CI Application Comment Received",
                (
                    self.request.user.user_profile_id
                    if hasattr(self.request.user, "user_profile_id")
                    else None
                ),
                related_organization_id=created_comment.organization_id,
            )

        schema = InternalCommentResponseSchema.from_orm(created_comment)
        schema.comment = (await self._refresh_mention_names([schema.comment]))[0]
        return schema

    @service_handler
    async def get_internal_comments(
        self, entity_type: str, entity_id: int, visibility_filter: Optional[str] = None
    ) -> List[InternalCommentResponseSchema]:
        """
        Retrieves internal comments associated with a specific entity, identified by
        its type and ID.

        Args:
            entity_type (str): The type of the associated entity.
            entity_id (int): The ID of the associated entity.
            visibility_filter (str, optional): Filter by visibility (e.g., "Public" for BCeID users).

        Returns:
            List[InternalCommentResponseSchema]: A list of internal comments as data transfer objects.
        """
        try:
            comment_entity_type = EntityTypeEnum(entity_type)
        except ValueError:
            comment_entity_type = None
        agreement = await self._require_visible_initiative_agreement(
            comment_entity_type, entity_id
        )
        is_government_user = self._is_government_user(comment_entity_type)
        if not is_government_user:
            if comment_entity_type not in (
                EntityTypeEnum.COMPLIANCE_REPORT,
                EntityTypeEnum.CI_APPLICATION,
                EntityTypeEnum.DESIGNATED_ACTION,
                EntityTypeEnum.LCJFIP_APPLICATION,
            ):
                raise HTTPException(status_code=403, detail="Forbidden resource")
            await self._require_own_organization(
                comment_entity_type, entity_id, agreement
            )
            visibility_filter = CommentVisibilityEnum.PUBLIC.value
        elif comment_entity_type == EntityTypeEnum.INITIATIVE_AGREEMENT:
            self._require_comment_entity_role(comment_entity_type, agreement)
        else:
            self._require_comment_entity_role(comment_entity_type)
        await self._require_visible_lcjfip_application(comment_entity_type, entity_id)

        comments = await self.repo.get_internal_comments(
            entity_type, entity_id, visibility_filter
        )
        schemas = [
            InternalCommentResponseSchema.model_validate(comment)
            for comment in comments
        ]
        refreshed = await self._refresh_mention_names([s.comment for s in schemas])
        for schema, comment_html in zip(schemas, refreshed):
            schema.comment = comment_html
        return schemas

    @service_handler
    async def get_internal_comment_by_id(
        self, internal_comment_id: int
    ) -> InternalCommentResponseSchema:
        """
        Retrieves a single internal comment by its ID.

        Args:
            internal_comment_id (int): The ID of the internal comment to be retrieved.

        Returns:
            InternalCommentResponseSchema: The internal comment as a data transfer object.
        """
        comment = await self.repo.get_internal_comment_by_id(internal_comment_id)
        schema = InternalCommentResponseSchema.from_orm(comment)
        schema.comment = (await self._refresh_mention_names([schema.comment]))[0]
        return schema

    @service_handler
    async def update_internal_comment(
        self, internal_comment_id: int, data: InternalCommentUpdateSchema
    ) -> InternalCommentResponseSchema:
        """
        Updates the text of an existing internal comment, identified by its ID and the
        username of the comment creator.

        Args:
            internal_comment_id (int): The ID of the internal comment to be updated.
            data (InternalCommentUpdateSchema): Partial update payload.

        Returns:
            InternalCommentResponseSchema: The updated internal comment as a data transfer object.
        """
        entity = await self.repo.get_comment_entity(internal_comment_id)
        entity_type = None
        if entity is not None:
            try:
                entity_type = EntityTypeEnum(entity[0])
            except ValueError:
                raise HTTPException(status_code=403, detail="Forbidden resource")
        agreement = await self._require_visible_initiative_agreement(
            entity_type, entity[1] if entity is not None else 0
        )
        if entity_type is None:
            raise HTTPException(status_code=403, detail="Forbidden resource")
        self._require_comment_entity_role(entity_type, agreement, write=True)
        is_government_user = self._is_government_user(entity_type)

        existing_comment = await self.repo.get_internal_comment_by_id(
            internal_comment_id
        )

        is_penalty_log = await self.repo.is_penalty_log_comment(internal_comment_id)
        if is_penalty_log:
            self._require_penalty_comment_management(existing_comment)
            if (
                data.comment is not None
                and not unescape(sanitize_comment_text(data.comment)).strip()
            ):
                raise HTTPException(status_code=422, detail="Comment text is required.")
            data.visibility = CommentVisibilityEnum.INTERNAL
            data.comment_category = DEFAULT_CATEGORY_BY_ENTITY[
                EntityTypeEnum.PENALTY_LOG
            ]

        current_visibility = existing_comment.visibility
        if not isinstance(current_visibility, CommentVisibilityEnum):
            current_visibility = CommentVisibilityEnum(str(current_visibility))

        # Non-government users (BCeID) may only edit the text of their own
        # Public comment — they cannot flip a comment to Internal or set
        # an audience scope, regardless of what the payload contains. The
        # creator-ownership check is enforced upstream in the view.
        if not is_government_user:
            next_visibility = CommentVisibilityEnum.PUBLIC
            next_audience_scope = None
        else:
            next_visibility = (
                data.visibility if data.visibility is not None else current_visibility
            )

            if data.audience_scope is not None:
                next_audience_scope = data.audience_scope
            elif existing_comment.audience_scope is None:
                next_audience_scope = None
            elif isinstance(existing_comment.audience_scope, AudienceScopeEnum):
                next_audience_scope = existing_comment.audience_scope
            else:
                next_audience_scope = AudienceScopeEnum(
                    str(existing_comment.audience_scope)
                )

        # A Company Overview note can never be flipped to public by an edit,
        # whatever the payload asks for (#4608).
        if await self.repo.is_organization_comment(internal_comment_id):
            next_visibility = CommentVisibilityEnum.INTERNAL

        if next_visibility == CommentVisibilityEnum.PUBLIC:
            next_audience_scope = None
        elif next_audience_scope is None:
            next_audience_scope = self._get_audience_scope_for_user()
            if next_audience_scope is None:
                raise HTTPException(
                    status_code=422,
                    detail="audience_scope is required for internal comments.",
                )

        refresh_text = (
            data.comment if data.comment is not None else existing_comment.comment
        )
        # Also runs when only the visibility changed (Internal -> Public).
        sanitized_text = await self._sanitize_comment_for_visibility(
            refresh_text, next_visibility
        )
        previously_mentioned = set(
            _extract_mentioned_user_ids(existing_comment.comment)
        )
        transient = InternalComment(comment=sanitized_text)
        await self._populate_comment_metadata(
            transient,
            entity_type=None,
            entity_id=None,
            category_display_name=data.comment_category,
        )

        updated_comment = await self.repo.update_internal_comment(
            internal_comment_id=internal_comment_id,
            new_comment_text=sanitized_text,
            visibility=next_visibility.value,
            audience_scope=(
                next_audience_scope.value if next_audience_scope is not None else None
            ),
            comment_category_id=transient.comment_category_id,
            comment_search_text=transient.comment_search_text,
            comment_search_vector=transient.comment_search_vector,
            update_user=self.request.user.keycloak_username,
        )

        # Only people mentioned for the first time by this edit are notified.
        if is_government_user and next_visibility == CommentVisibilityEnum.INTERNAL:
            new_mentions = [
                user_id
                for user_id in _extract_mentioned_user_ids(sanitized_text)
                if user_id not in previously_mentioned
            ]
            if new_mentions:
                entity = await self.repo.get_comment_entity(internal_comment_id)
                if entity:
                    entity_type, entity_id = entity
                    await self._notify_mentioned_users(
                        updated_comment, entity_type, entity_id, new_mentions
                    )

        schema = InternalCommentResponseSchema.model_validate(updated_comment)
        schema.comment = (await self._refresh_mention_names([schema.comment]))[0]
        return schema

    @service_handler
    async def delete_internal_comment(
        self, internal_comment_id: int, document_service: "DocumentService"
    ) -> List[str]:
        """Delete an authorized penalty comment through the shared document lifecycle.

        Returns the S3 keys of documents removed with the comment. Storage is
        left untouched so the caller can delete those objects only after the
        database transaction has committed.
        """
        if not await self.repo.is_penalty_log_comment(internal_comment_id):
            raise HTTPException(
                status_code=404, detail="Penalty log comment not found."
            )
        comment = await self.repo.get_internal_comment_by_id(internal_comment_id)
        self._require_penalty_comment_management(comment)
        file_keys: List[str] = []
        for document in list(comment.documents):
            file_key = await document_service.delete_file(
                document.document_id,
                internal_comment_id,
                "internal_comment",
                defer_storage_delete=True,
                include_deleted=True,
            )
            if file_key:
                file_keys.append(file_key)
        await self.repo.delete_penalty_log_comment(internal_comment_id)
        return file_keys

    def _require_penalty_comment_management(self, comment: InternalComment) -> None:
        if not can_manage_penalty_comment(self.request.user, comment):
            raise HTTPException(status_code=403, detail="Forbidden resource")

    @service_handler
    async def copy_internal_comments(
        self, source_report_id: int, target_report_id: int
    ) -> None:
        """
        Copy internal comments from one compliance report to another.

        Args:
            source_report_id (int): ID of the source report.
            target_report_id (int): ID of the target report.

        Returns:
            None
        """
        try:
            comment_ids = await self.repo.get_internal_comment_ids_for_entity(
                EntityTypeEnum.COMPLIANCE_REPORT, source_report_id
            )

            if not comment_ids:
                return

            associations = [
                ComplianceReportInternalComment(
                    compliance_report_id=target_report_id,
                    internal_comment_id=comment_id,
                )
                for comment_id in comment_ids
            ]
            self.repo.db.add_all(associations)
            await self.repo.db.flush()
        except Exception as e:
            logger.error(
                "Failed to copy internal comments",
                source_report_id=source_report_id,
                target_report_id=target_report_id,
                error=str(e),
            )
            raise

    @service_handler
    async def get_organization_comments(
        self,
        organization_id: int,
        page: int = 1,
        size: int = 25,
        filters: Optional[OrganizationCommentsFilterSchema] = None,
    ) -> OrganizationCommentsResponseSchema:
        """
        Paginated organization-scoped Comment Log feed.

        IDIR sees Internal + Public and may narrow via ``filters.visibility``.
        BCeID may only access their own organization and always sees Public
        only — any caller-supplied ``filters.visibility`` is ignored.
        """
        if filters is None:
            filters = OrganizationCommentsFilterSchema()

        is_government_user = self._is_government_user(
            EntityTypeEnum.INITIATIVE_AGREEMENT
        )
        current_user = self.request.user

        if not is_government_user:
            user_org_id = self._user_organization_id()
            if user_org_id is None or user_org_id != organization_id:
                raise HTTPException(status_code=403, detail="Forbidden resource")
            visibility_filter: Optional[str] = CommentVisibilityEnum.PUBLIC.value
        else:
            visibility_filter = (
                filters.visibility.value if filters.visibility is not None else None
            )

        page = page if page and page >= 1 else 1
        size = size if size and size >= 1 else 25
        if size > 100:
            size = 100

        # Imported here: the initiative agreement package imports this
        # service, so a module-level import would be circular.
        from lcfs.web.api.initiative_agreement.workflow import hidden_lifecycle_statuses

        role_names = current_user.role_names
        can_view_modern_ia_comments = self._can_access_comment_entity(
            EntityTypeEnum.INITIATIVE_AGREEMENT
        )
        can_view_legacy_ia_comments = any(
            role in role_names for role in LEGACY_AWARD_READ_ACCESS_ROLES
        )
        can_view_unapproved_legacy_awards = any(
            role in role_names for role in LEGACY_AWARD_STAFF_READ_ACCESS_ROLES
        )
        ia_entity_types = {
            EntityTypeEnum.INITIATIVE_AGREEMENT,
            EntityTypeEnum.DESIGNATED_ACTION,
        }
        accessible_entity_types = tuple(
            entity_type.value
            for entity_type in EntityTypeEnum
            if (
                (
                    entity_type in ia_entity_types
                    and (can_view_modern_ia_comments or can_view_legacy_ia_comments)
                )
                or (
                    entity_type not in ia_entity_types
                    and self._can_access_comment_entity(entity_type)
                )
            )
        )

        rows, total = await self.repo.get_comments_for_organization(
            organization_id=organization_id,
            page=page,
            size=size,
            visibility_filter=visibility_filter,
            category=filters.category,
            compliance_year=filters.compliance_year,
            date_from=filters.date_from,
            date_to=filters.date_to,
            search=filters.search,
            sort_by=filters.sort_by.value,
            sort_order=filters.sort_order.value,
            # A draft agreement's comments are hidden from the organization
            # (#5553).
            hidden_lifecycle_statuses=tuple(hidden_lifecycle_statuses(current_user)),
            can_view_modern_ia_comments=can_view_modern_ia_comments,
            can_view_legacy_ia_comments=can_view_legacy_ia_comments,
            can_view_unapproved_legacy_awards=can_view_unapproved_legacy_awards,
            accessible_entity_types=accessible_entity_types,
        )

        username = getattr(current_user, "keycloak_username", None)
        records = []
        for row in rows:
            entity_type = row.get("entity_type")
            try:
                entity_type = EntityTypeEnum(entity_type)
            except (TypeError, ValueError):
                entity_type = None

            agreement = None
            if entity_type == EntityTypeEnum.DESIGNATED_ACTION:
                agreement = await self.repo.get_parent_initiative_agreement(
                    entity_type, row["entity_id"]
                )
                if agreement is None:
                    can_access_entity = False
                else:
                    can_access_entity = True
            else:
                can_access_entity = entity_type is not None

            if can_access_entity:
                try:
                    self._require_comment_entity_role(
                        entity_type,
                        agreement,
                        record_kind=row.get("record_kind"),
                    )
                except HTTPException:
                    can_access_entity = False

            if agreement is not None:
                from lcfs.web.api.initiative_agreement.workflow import (
                    is_hidden_from,
                    is_legacy_award_hidden_from_portal,
                )

                if is_hidden_from(agreement, current_user) or (
                    is_legacy_award_hidden_from_portal(agreement, current_user)
                ):
                    can_access_entity = False
                    continue

            if not can_access_entity:
                continue

            can_edit = bool(
                can_access_entity
                and self._can_access_comment_entity(
                    entity_type,
                    agreement,
                    record_kind=row.get("record_kind"),
                    write=True,
                )
                and username is not None
                and (
                    row["create_user"] == username
                    or (
                        is_government_user
                        and entity_type == EntityTypeEnum.PENALTY_LOG
                        and RoleEnum.ADMINISTRATOR in current_user.role_names
                    )
                    or (
                        is_government_user
                        and entity_type == EntityTypeEnum.ORGANIZATION
                    )
                )
            )
            records.append(
                OrganizationCommentRecordSchema(
                    internal_comment_id=row["internal_comment_id"],
                    comment=row["comment"],
                    plain_text_comment=row["plain_text_comment"],
                    entity_type=row["entity_type"],
                    entity_id=row["entity_id"],
                    entity_record_kind=row.get("record_kind"),
                    category=row["category"],
                    compliance_year=row["compliance_year"],
                    organization_id=row["organization_id"],
                    organization_name=row["organization_name"],
                    visibility=row["visibility"],
                    audience_scope=row["audience_scope"],
                    create_user=row["create_user"],
                    full_name=row["full_name"],
                    create_date=row["create_date"],
                    update_date=row["update_date"],
                    update_user=row.get("update_user"),
                    update_full_name=row.get("update_full_name"),
                    documents=(
                        row.get("documents", [])
                        if can_access_entity
                        and (
                            is_government_user
                            or entity_type != EntityTypeEnum.INITIATIVE_AGREEMENT
                        )
                        else []
                    ),
                    can_edit=can_edit,
                )
            )

        refreshed = await self._refresh_mention_names([r.comment for r in records])
        for record, comment_html in zip(records, refreshed):
            record.comment = comment_html

        total_pages = ceil(total / size) if total and size else 0
        return OrganizationCommentsResponseSchema(
            comments=records,
            pagination=OrganizationCommentsPaginationSchema(
                page=page,
                size=size,
                total=total,
                total_pages=total_pages,
            ),
        )
