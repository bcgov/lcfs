"""Permissions shared by penalty comments and their supporting documents."""

from typing import TYPE_CHECKING

from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.role_domains import IDIR_GENERAL_ACCESS_ROLES

if TYPE_CHECKING:
    from lcfs.db.models.comment.InternalComment import InternalComment
    from lcfs.db.models.user.UserProfile import UserProfile


def can_manage_penalty_comment(user: "UserProfile", comment: "InternalComment") -> bool:
    """Allow government authors and government administrators to make changes."""
    has_general_idir_role = any(
        role in user.role_names for role in IDIR_GENERAL_ACCESS_ROLES
    )
    is_ia_only = (
        any(
            role in user.role_names
            for role in (RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER)
        )
        and not has_general_idir_role
    )
    is_general_idir = RoleEnum.GOVERNMENT in user.role_names and not is_ia_only
    return is_general_idir and (
        comment.create_user == user.keycloak_username
        or RoleEnum.ADMINISTRATOR in user.role_names
    )
