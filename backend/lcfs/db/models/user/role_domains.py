from collections import defaultdict
from typing import Any

from lcfs.db.models.user.Role import RoleEnum

# Application-area roles used to keep the tab surface and API boundaries in
# sync. Government is intentionally excluded: every IDIR user has that base
# role, including IA-only users.
IDIR_GENERAL_ACCESS_ROLES: tuple[RoleEnum, ...] = (
    RoleEnum.DIRECTOR,
    RoleEnum.ANALYST,
    RoleEnum.COMPLIANCE_MANAGER,
    RoleEnum.ADMINISTRATOR,
    RoleEnum.SYSTEM_ADMIN,
)

ORGANIZATION_TRANSACTION_ACCESS_ROLES: tuple[RoleEnum, ...] = (
    RoleEnum.TRANSFER,
    RoleEnum.COMPLIANCE_REPORTING,
    RoleEnum.IA_PROPONENT,
    RoleEnum.IA_SIGNER,
)
ORGANIZATION_TRANSACTION_READ_ACCESS_ROLES: tuple[RoleEnum, ...] = (
    ORGANIZATION_TRANSACTION_ACCESS_ROLES + (RoleEnum.SIGNING_AUTHORITY,)
)
TRANSACTION_ACCESS_ROLES: tuple[RoleEnum, ...] = (
    IDIR_GENERAL_ACCESS_ROLES + ORGANIZATION_TRANSACTION_ACCESS_ROLES
)
CREDIT_MARKET_ACCESS_ROLES: tuple[RoleEnum, ...] = TRANSACTION_ACCESS_ROLES + (
    RoleEnum.SIGNING_AUTHORITY,
)
TRANSFER_READ_ACCESS_ROLES: tuple[RoleEnum, ...] = TRANSACTION_ACCESS_ROLES + (
    RoleEnum.SIGNING_AUTHORITY,
)

FUEL_CODE_ACCESS_ROLES: tuple[RoleEnum, ...] = IDIR_GENERAL_ACCESS_ROLES + (
    RoleEnum.COMPLIANCE_REPORTING,
    RoleEnum.CI_APPLICANT,
    RoleEnum.IA_PROPONENT,
    RoleEnum.IA_SIGNER,
    RoleEnum.LCJFIP_APPLICANT,
    RoleEnum.LCJFIP_ADMINISTRATOR,
)

CI_APPLICATION_ACCESS_ROLES: tuple[RoleEnum, ...] = IDIR_GENERAL_ACCESS_ROLES + (
    RoleEnum.CI_APPLICANT,
)

COMPLIANCE_REPORT_ACCESS_ROLES: tuple[RoleEnum, ...] = IDIR_GENERAL_ACCESS_ROLES + (
    RoleEnum.COMPLIANCE_REPORTING,
)

# Legacy award records appear in transaction history. Their detail endpoint is
# organization-scoped, while the root create/update endpoints retain the
# narrower staff role check in initiative_agreement.views.
LEGACY_AWARD_READ_ACCESS_ROLES: tuple[RoleEnum, ...] = TRANSACTION_ACCESS_ROLES + (
    RoleEnum.IA_ANALYST,
    RoleEnum.IA_MANAGER,
)
LEGACY_AWARD_STAFF_READ_ACCESS_ROLES: tuple[RoleEnum, ...] = (
    IDIR_GENERAL_ACCESS_ROLES + (RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER)
)
LEGACY_AWARD_WRITE_ACCESS_ROLES: tuple[RoleEnum, ...] = (
    RoleEnum.ANALYST,
    RoleEnum.IA_ANALYST,
    RoleEnum.IA_MANAGER,
    RoleEnum.DIRECTOR,
)

INITIATIVE_AGREEMENT_ACCESS_ROLES: tuple[RoleEnum, ...] = (
    RoleEnum.DIRECTOR,
    RoleEnum.IA_ANALYST,
    RoleEnum.IA_MANAGER,
    RoleEnum.IA_PROPONENT,
    RoleEnum.IA_SIGNER,
)

INITIATIVE_AGREEMENT_COMMENT_READ_ACCESS_ROLES: tuple[RoleEnum, ...] = (
    INITIATIVE_AGREEMENT_ACCESS_ROLES + (RoleEnum.ADMINISTRATOR, RoleEnum.SYSTEM_ADMIN)
)

LCJFIP_ACCESS_ROLES: tuple[RoleEnum, ...] = (
    RoleEnum.DIRECTOR,
    RoleEnum.IA_ANALYST,
    RoleEnum.IA_MANAGER,
    RoleEnum.LCJFIP_APPLICANT,
    RoleEnum.LCJFIP_ADMINISTRATOR,
)


GOVERNMENT_ROLE_SET: set[RoleEnum] = {
    RoleEnum.GOVERNMENT,
    RoleEnum.ADMINISTRATOR,
    RoleEnum.ANALYST,
    RoleEnum.COMPLIANCE_MANAGER,
    RoleEnum.DIRECTOR,
    RoleEnum.SYSTEM_ADMIN,
    RoleEnum.IA_ANALYST,
    RoleEnum.IA_MANAGER,
}

ORG_ROLE_SET: set[RoleEnum] = {
    RoleEnum.SUPPLIER,
    RoleEnum.MANAGE_USERS,
    RoleEnum.TRANSFER,
    RoleEnum.COMPLIANCE_REPORTING,
    RoleEnum.SIGNING_AUTHORITY,
    RoleEnum.READ_ONLY,
    RoleEnum.CI_APPLICANT,
    RoleEnum.IA_PROPONENT,
    RoleEnum.IA_SIGNER,
    RoleEnum.LCJFIP_APPLICANT,
    RoleEnum.LCJFIP_ADMINISTRATOR,
}

# Roles an analyst can enable/disable per organization (#4565). Stored in
# organization_available_role; every other org role is always available.
ORG_CONTROLLABLE_ROLES: set[RoleEnum] = {
    RoleEnum.TRANSFER,
    RoleEnum.COMPLIANCE_REPORTING,
    RoleEnum.CI_APPLICANT,
    RoleEnum.IA_PROPONENT,
    RoleEnum.LCJFIP_APPLICANT,
}

# Government-assigned BCeID roles that are never stored in
# organization_available_role; each is allowed exactly when its parent
# controllable role is available to the organization.
DEPENDENT_ORG_ROLES: dict[RoleEnum, RoleEnum] = {
    RoleEnum.IA_PROPONENT: RoleEnum.IA_SIGNER,
    RoleEnum.LCJFIP_APPLICANT: RoleEnum.LCJFIP_ADMINISTRATOR,
}

ALWAYS_AVAILABLE_ORG_ROLES: set[RoleEnum] = {
    RoleEnum.SUPPLIER,
    RoleEnum.MANAGE_USERS,
    RoleEnum.SIGNING_AUTHORITY,
    RoleEnum.READ_ONLY,
}


def allowed_roles_for_org(available_roles: set[RoleEnum]) -> set[RoleEnum]:
    """Roles assignable to an organization's BCeID users.

    Dependent roles (IA Signer, LCJFIP Administrator) are never directly
    toggleable: each is allowed exactly when its parent role is available.
    """
    allowed = ALWAYS_AVAILABLE_ORG_ROLES | (available_roles & ORG_CONTROLLABLE_ROLES)
    for parent, dependent in DEPENDENT_ORG_ROLES.items():
        if parent in allowed:
            allowed.add(dependent)
    return allowed


def is_government_seed_user(profile_seed_row: dict[str, Any]) -> bool:
    return profile_seed_row.get("organization_id") is None


def validate_seed_user_roles(
    profile_seed_rows: list[dict[str, Any]],
    role_seed_rows: list[dict[str, Any]],
    role_id_to_enum: dict[int, RoleEnum],
) -> None:
    user_type_by_id: dict[int, str] = {}
    assigned_roles: dict[int, set[RoleEnum]] = defaultdict(set)
    errors: list[str] = []

    for profile in profile_seed_rows:
        profile_id = profile.get("user_profile_id")
        if profile_id is None:
            continue
        profile_id_int = int(profile_id)
        user_type_by_id[profile_id_int] = (
            "government" if is_government_seed_user(profile) else "org"
        )

    for role_row in role_seed_rows:
        profile_id = int(role_row.get("user_profile_id"))
        role_id = int(role_row.get("role_id"))

        if profile_id not in user_type_by_id:
            errors.append(
                f"user_profile_id={profile_id} role_id={role_id}: unknown user_profile_id"
            )
            continue

        if role_id not in role_id_to_enum:
            errors.append(
                f"user_profile_id={profile_id} role_id={role_id}: unknown role_id"
            )
            continue

        role_enum = role_id_to_enum[role_id]
        user_type = user_type_by_id[profile_id]
        allowed_roles = (
            GOVERNMENT_ROLE_SET if user_type == "government" else ORG_ROLE_SET
        )
        if role_enum not in allowed_roles:
            errors.append(
                f"user_profile_id={profile_id} role_id={role_id} role={role_enum.name}: "
                f"role not allowed for {user_type} user"
            )
            continue

        assigned_roles[profile_id].add(role_enum)

    for profile_id, user_type in user_type_by_id.items():
        roles_for_user = assigned_roles.get(profile_id, set())
        if user_type == "government" and RoleEnum.GOVERNMENT not in roles_for_user:
            errors.append(
                f"user_profile_id={profile_id}: government user missing base role GOVERNMENT"
            )
        if user_type == "org" and RoleEnum.SUPPLIER not in roles_for_user:
            errors.append(
                f"user_profile_id={profile_id}: org user missing base role SUPPLIER"
            )

    if errors:
        raise ValueError(
            "Invalid seeded role assignments detected:\n- " + "\n- ".join(errors)
        )
