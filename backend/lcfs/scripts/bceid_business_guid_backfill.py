"""
BCeID business GUID backfill (#5526).

Fills organization.bceid_business_guid for one environment. Each
organization's GUID comes from its bound Business BCeID users:

1. the business GUID the login token supplied, recorded in
   user_login_history since #5525, or
2. for bound users with nothing recorded, the SSO (CSS) API. The API returns
   the attributes from the user's last login in that environment.

The script never connects to the database. The operator exports the users,
runs the script, reviews its output and applies the generated SQL through the
usual patch process. Run it per environment (dev, then test, then prod):
GUIDs differ between environments.

    cd backend

    # 1. Export (read-only)
    psql "<connection>" --csv -f lcfs/scripts/bceid_business_guid_export.sql \\
        -o <out>/users.csv

    # 2. Look up bound users with no recorded GUID. Credentials come from the
    #    team's CSS API account through CSS_API_CLIENT_ID,
    #    CSS_API_CLIENT_SECRET and CSS_API_INTEGRATION_ID.
    poetry run python -m lcfs.scripts.bceid_business_guid_backfill lookup \\
        --env prod --users <out>/users.csv --out <out>

    # 3. Plan: writes review.csv, users_review.csv, patch.sql, rollback.sql
    poetry run python -m lcfs.scripts.bceid_business_guid_backfill plan \\
        --env prod --users <out>/users.csv --out <out>

    # 4. Review review.csv. patch.sql ends in ROLLBACK (a dry run); change it
    #    to COMMIT for the real run. rollback.sql undoes a committed run.

<out> must be outside the repository (the repository's gitignored site/ is
allowed): the files hold organization names and GUIDs. Re-running is safe.
Lookups are cached in <out>/css_lookups.csv, and the patch only fills an
organization whose GUID is still empty, or already the same.
"""

import argparse
import csv
import os
import re
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional

import httpx

from lcfs.services.keycloak.dependencies import parse_bceid_business

ENVIRONMENTS = ("dev", "test", "prod")
# CSS API accounts get their token from the prod standard realm, whichever
# environment they query.
CSS_TOKEN_URL = (
    "https://loginproxy.gov.bc.ca/auth/realms/standard/protocol/openid-connect/token"
)
CSS_API_BASE_URL = "https://api.loginproxy.gov.bc.ca/api/v1"
CREDENTIAL_VARIABLES = (
    "CSS_API_CLIENT_ID",
    "CSS_API_CLIENT_SECRET",
    "CSS_API_INTEGRATION_ID",
)

BCEID_BUSINESS_SUFFIX = "@bceidbusiness"
GUID_PATTERN = re.compile(r"^[0-9A-F]{32}$")
AUDIT_USERNAME = "bceid-guid-backfill"
ROLLBACK_AUDIT_USERNAME = "bceid-guid-backfill-rollback"
TEMP_TABLE = "bceid_business_guid_backfill"

# CSS lookup outcomes
LOOKUP_FOUND = "found"
LOOKUP_NOT_FOUND = "not_found"
LOOKUP_NO_BUSINESS = "no_business"
LOOKUP_ERROR = "error"
FINAL_LOOKUP_STATUSES = {LOOKUP_FOUND, LOOKUP_NOT_FOUND, LOOKUP_NO_BUSINESS}
CACHE_FIELDS = [
    "environment",
    "user_guid",
    "status",
    "business_guid",
    "business_name",
    "detail",
    "looked_up_at",
]

# Per-user states
RESOLVED = "resolved"
PENDING = "pending"
SOURCES_DIFFER = "sources_differ"
BLOCKING_USER_STATES = {PENDING, LOOKUP_ERROR, SOURCES_DIFFER}

# Per-organization outcomes
PATCH = "patch"
ALREADY_SET = "already_set"
CONFLICT = "conflict"
AMBIGUOUS = "ambiguous"
INCOMPLETE = "incomplete"
INVALID_GUID = "invalid_guid"
INACTIVE_ONLY = "inactive_only"
UNRESOLVED = "unresolved"
NO_BOUND_USERS = "no_bound_users"

EXPORT_COLUMNS = {
    "organization_id",
    "organization_name",
    "organization_status",
    "current_business_guid",
    "user_profile_id",
    "is_active",
    "keycloak_user_id",
    "captured_business_guid",
    "captured_business_name",
    "captured_at",
    "last_login_at",
}


# --------------------------------------------------------------------------
# Export parsing
# --------------------------------------------------------------------------


def normalize_business(guid, name):
    """Normalize a business GUID and name the same way login capture does."""
    return parse_bceid_business(
        {
            "identity_provider": "bceidbusiness",
            "bceid_business_guid": guid,
            "bceid_business_name": name,
        }
    )


def user_guid_from_keycloak_id(keycloak_user_id: Optional[str]) -> Optional[str]:
    """`<user guid>@bceidbusiness` -> `<user guid>`, or None for other logins."""
    value = (keycloak_user_id or "").strip().lower()
    if not value.endswith(BCEID_BUSINESS_SUFFIX):
        return None
    return value[: -len(BCEID_BUSINESS_SUFFIX)] or None


def _blank_to_none(value: Optional[str]) -> Optional[str]:
    value = (value or "").strip()
    return value or None


def _parse_bool(value: Optional[str]) -> bool:
    return (value or "").strip().lower() in {"t", "true", "1", "yes", "y"}


@dataclass
class ExportedUser:
    user_profile_id: int
    is_active: bool
    keycloak_user_id: Optional[str]
    captured_guid: Optional[str]
    captured_name: Optional[str]
    captured_at: Optional[str]
    last_login_at: Optional[str]

    @property
    def user_guid(self) -> Optional[str]:
        return user_guid_from_keycloak_id(self.keycloak_user_id)


@dataclass
class ExportedOrganization:
    organization_id: int
    name: str
    status: Optional[str]
    current_guid: Optional[str]
    users: List[ExportedUser] = field(default_factory=list)


def read_export(path: Path) -> Dict[int, ExportedOrganization]:
    """Read the CSV written by bceid_business_guid_export.sql."""
    organizations: Dict[int, ExportedOrganization] = {}
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = EXPORT_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(
                f"{path} is missing columns: {', '.join(sorted(missing))}. "
                "Export it with bceid_business_guid_export.sql."
            )
        for row in reader:
            organization_id = int(row["organization_id"])
            organization = organizations.get(organization_id)
            if organization is None:
                current_guid, _ = normalize_business(row["current_business_guid"], None)
                organization = ExportedOrganization(
                    organization_id=organization_id,
                    name=(row["organization_name"] or "").strip(),
                    status=_blank_to_none(row["organization_status"]),
                    current_guid=current_guid,
                )
                organizations[organization_id] = organization
            if not _blank_to_none(row["user_profile_id"]):
                continue
            captured_guid, captured_name = normalize_business(
                row["captured_business_guid"], row["captured_business_name"]
            )
            organization.users.append(
                ExportedUser(
                    user_profile_id=int(row["user_profile_id"]),
                    is_active=_parse_bool(row["is_active"]),
                    keycloak_user_id=_blank_to_none(row["keycloak_user_id"]),
                    captured_guid=captured_guid,
                    captured_name=captured_name,
                    captured_at=_blank_to_none(row["captured_at"]),
                    last_login_at=_blank_to_none(row["last_login_at"]),
                )
            )
    return organizations


# --------------------------------------------------------------------------
# CSS API
# --------------------------------------------------------------------------


class CssApiError(Exception):
    """The CSS API could not be used at all (for example, bad credentials)."""


@dataclass
class LookupResult:
    status: str
    business_guid: Optional[str] = None
    business_name: Optional[str] = None
    detail: Optional[str] = None


def _first(value):
    """CSS returns each user attribute as a list of strings."""
    if isinstance(value, list):
        return value[0] if value else None
    return value


class CssApiClient:
    """Looks up Business BCeID users through the CSS API (client credentials)."""

    RETRY_STATUSES = {429, 500, 502, 503, 504}

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        integration_id: str,
        environment: str,
        *,
        http: Optional[httpx.Client] = None,
        token_url: str = CSS_TOKEN_URL,
        base_url: str = CSS_API_BASE_URL,
        max_attempts: int = 3,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._client_id = client_id
        self._client_secret = client_secret
        self.integration_id = integration_id
        self.environment = environment
        self.http = http or httpx.Client(timeout=30)
        self.token_url = token_url
        self.base_url = base_url.rstrip("/")
        self.max_attempts = max_attempts
        self._sleep = sleep
        self._clock = clock
        self._token: Optional[str] = None
        self._token_expires_at = 0.0

    def _fetch_token(self) -> None:
        try:
            response = self.http.post(
                self.token_url,
                data={"grant_type": "client_credentials"},
                auth=(self._client_id, self._client_secret),
            )
        except httpx.HTTPError as exc:
            raise CssApiError(
                f"token request failed: {exc.__class__.__name__}"
            ) from None
        if response.status_code != 200:
            raise CssApiError(f"token request failed with HTTP {response.status_code}")
        payload = response.json()
        self._token = payload["access_token"]
        expires_in = float(payload.get("expires_in") or 300)
        self._token_expires_at = self._clock() + max(expires_in - 30, 0)

    def _authorized_get(self, url: str, params: dict) -> httpx.Response:
        response = None
        for attempt in range(1, self.max_attempts + 1):
            if self._token is None or self._clock() >= self._token_expires_at:
                self._fetch_token()
            response = self.http.get(
                url, params=params, headers={"Authorization": f"Bearer {self._token}"}
            )
            if attempt == self.max_attempts:
                break
            if response.status_code == 401:
                self._token = None
                continue
            if response.status_code in self.RETRY_STATUSES:
                self._sleep(2**attempt)
                continue
            break
        return response

    def lookup(self, user_guid: str) -> LookupResult:
        """Find the business of one Business BCeID user by user GUID."""
        url = (
            f"{self.base_url}/integrations/{self.integration_id}"
            f"/{self.environment}/bceid/users"
        )
        try:
            response = self._authorized_get(
                url, {"bceidType": "business", "guid": user_guid}
            )
        except httpx.HTTPError as exc:
            return LookupResult(LOOKUP_ERROR, detail=exc.__class__.__name__)
        if response.status_code != 200:
            return LookupResult(LOOKUP_ERROR, detail=f"HTTP {response.status_code}")

        try:
            users = (response.json() or {}).get("data") or []
        except (ValueError, AttributeError):
            return LookupResult(LOOKUP_ERROR, detail="unexpected response body")

        # The guid search is a substring match, so require the exact username.
        expected_username = f"{user_guid.lower()}{BCEID_BUSINESS_SUFFIX}"
        match = next(
            (
                user
                for user in users
                if str(user.get("username", "")).lower() == expected_username
            ),
            None,
        )
        if match is None:
            return LookupResult(LOOKUP_NOT_FOUND)
        attributes = match.get("attributes") or {}
        business_guid, business_name = normalize_business(
            _first(attributes.get("bceid_business_guid")),
            _first(attributes.get("bceid_business_name")),
        )
        if not business_guid:
            return LookupResult(LOOKUP_NO_BUSINESS)
        return LookupResult(LOOKUP_FOUND, business_guid, business_name)


def client_from_environment(environment: str) -> CssApiClient:
    missing = [name for name in CREDENTIAL_VARIABLES if not os.environ.get(name)]
    if missing:
        raise CssApiError(f"set {', '.join(missing)} (from the CSS API account)")
    return CssApiClient(
        os.environ["CSS_API_CLIENT_ID"],
        os.environ["CSS_API_CLIENT_SECRET"],
        os.environ["CSS_API_INTEGRATION_ID"],
        environment,
        token_url=os.environ.get("CSS_API_TOKEN_URL", CSS_TOKEN_URL),
        base_url=os.environ.get("CSS_API_BASE_URL", CSS_API_BASE_URL),
    )


# --------------------------------------------------------------------------
# Lookup cache
# --------------------------------------------------------------------------


def read_cache(path: Path, environment: str) -> Dict[str, dict]:
    """Latest cached lookup per user GUID. Later rows win."""
    cache: Dict[str, dict] = {}
    if not path.exists():
        return cache
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["environment"] != environment:
                raise ValueError(
                    f"{path} holds lookups for '{row['environment']}', "
                    f"not '{environment}'. Use one output folder per environment."
                )
            cache[row["user_guid"]] = row
    return cache


def append_cache(path: Path, environment: str, user_guid: str, result: LookupResult):
    is_new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CACHE_FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow(
            {
                "environment": environment,
                "user_guid": user_guid,
                "status": result.status,
                "business_guid": result.business_guid or "",
                "business_name": result.business_name or "",
                "detail": result.detail or "",
                "looked_up_at": datetime.now(timezone.utc).isoformat(
                    timespec="seconds"
                ),
            }
        )


def users_to_look_up(
    organizations: Dict[int, ExportedOrganization],
    cache: Dict[str, dict],
    *,
    all_users: bool = False,
    refresh: bool = False,
) -> List[str]:
    """User GUIDs that still need a CSS lookup, in a stable order."""
    guids = {
        user.user_guid
        for organization in organizations.values()
        for user in organization.users
        if user.user_guid and (all_users or not user.captured_guid)
    }
    if not refresh:
        guids = {
            guid
            for guid in guids
            if cache.get(guid, {}).get("status") not in FINAL_LOOKUP_STATUSES
        }
    return sorted(guids)


# --------------------------------------------------------------------------
# Planning
# --------------------------------------------------------------------------


@dataclass
class UserResolution:
    organization: ExportedOrganization
    user: ExportedUser
    state: str
    source: Optional[str] = None
    business_guid: Optional[str] = None
    business_name: Optional[str] = None


@dataclass
class OrganizationPlan:
    organization: ExportedOrganization
    outcome: str
    proposed_guid: Optional[str] = None
    proposed_name: Optional[str] = None
    resolutions: List[UserResolution] = field(default_factory=list)
    guid_shared_with: List[int] = field(default_factory=list)


def resolve_user(
    organization: ExportedOrganization, user: ExportedUser, cache: Dict[str, dict]
) -> UserResolution:
    cached = cache.get(user.user_guid)
    cached_status = cached["status"] if cached else None
    css_guid, css_name = (
        normalize_business(cached["business_guid"], cached["business_name"])
        if cached_status == LOOKUP_FOUND
        else (None, None)
    )
    if user.captured_guid:
        if css_guid and css_guid != user.captured_guid:
            return UserResolution(organization, user, SOURCES_DIFFER)
        return UserResolution(
            organization,
            user,
            RESOLVED,
            "login",
            user.captured_guid,
            user.captured_name or css_name,
        )
    if cached_status is None:
        return UserResolution(organization, user, PENDING)
    if cached_status == LOOKUP_FOUND:
        return UserResolution(organization, user, RESOLVED, "css", css_guid, css_name)
    return UserResolution(organization, user, cached_status)


def _most_common_name(names: Iterable[Optional[str]]) -> Optional[str]:
    counts = Counter(name for name in names if name)
    if not counts:
        return None
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[0][0]


def plan_organization(
    organization: ExportedOrganization, cache: Dict[str, dict]
) -> OrganizationPlan:
    bound_users = [user for user in organization.users if user.user_guid]
    if not bound_users:
        return OrganizationPlan(organization, NO_BOUND_USERS)

    resolutions = [resolve_user(organization, user, cache) for user in bound_users]
    resolved = [r for r in resolutions if r.state == RESOLVED]
    active_guids = {r.business_guid for r in resolved if r.user.is_active}
    inactive_guids = {r.business_guid for r in resolved} - active_guids
    blocked = any(
        r.user.is_active and r.state in BLOCKING_USER_STATES for r in resolutions
    )

    if len(active_guids) > 1:
        return OrganizationPlan(organization, AMBIGUOUS, resolutions=resolutions)
    if not active_guids:
        if blocked:
            outcome = INCOMPLETE
        elif inactive_guids:
            outcome = INACTIVE_ONLY
        else:
            outcome = UNRESOLVED
        return OrganizationPlan(organization, outcome, resolutions=resolutions)

    proposed_guid = next(iter(active_guids))
    proposed_name = _most_common_name(
        r.business_name
        for r in resolved
        if r.user.is_active and r.business_guid == proposed_guid
    )
    if not GUID_PATTERN.match(proposed_guid):
        outcome = INVALID_GUID
    elif blocked:
        outcome = INCOMPLETE
    elif organization.current_guid is None:
        outcome = PATCH
    elif organization.current_guid == proposed_guid:
        outcome = ALREADY_SET
    else:
        outcome = CONFLICT
    return OrganizationPlan(
        organization, outcome, proposed_guid, proposed_name, resolutions
    )


def build_plans(
    organizations: Dict[int, ExportedOrganization], cache: Dict[str, dict]
) -> List[OrganizationPlan]:
    plans = [
        plan_organization(organization, cache)
        for _, organization in sorted(organizations.items())
    ]
    # One business may legitimately own more than one organization, so a shared
    # GUID is reported for review rather than blocked.
    by_guid = defaultdict(set)
    for plan in plans:
        for guid in {plan.proposed_guid, plan.organization.current_guid} - {None}:
            by_guid[guid].add(plan.organization.organization_id)
    for plan in plans:
        own_id = plan.organization.organization_id
        shared = set()
        for guid in {plan.proposed_guid, plan.organization.current_guid} - {None}:
            shared |= by_guid[guid] - {own_id}
        plan.guid_shared_with = sorted(shared)
    return plans


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------

REVIEW_FIELDS = [
    "organization_id",
    "organization_name",
    "organization_status",
    "outcome",
    "current_business_guid",
    "proposed_business_guid",
    "proposed_business_name",
    "bound_users",
    "active_bound_users",
    "business_guids",
    "users_not_resolved",
    "guid_shared_with",
]
USER_REVIEW_FIELDS = [
    "organization_id",
    "organization_name",
    "user_profile_id",
    "is_active",
    "user_guid",
    "state",
    "source",
    "business_guid",
    "business_name",
    "last_login_at",
]


def _business_guid_summary(plan: OrganizationPlan) -> str:
    counts = defaultdict(lambda: {"active": 0, "inactive": 0, "names": []})
    for resolution in plan.resolutions:
        if resolution.state != RESOLVED:
            continue
        entry = counts[resolution.business_guid]
        entry["active" if resolution.user.is_active else "inactive"] += 1
        entry["names"].append(resolution.business_name)
    parts = []
    for guid, entry in sorted(counts.items()):
        name = _most_common_name(entry["names"]) or "no name"
        parts.append(
            f"{guid} ({name}): {entry['active']} active, {entry['inactive']} inactive"
        )
    return "; ".join(parts)


def _unresolved_summary(plan: OrganizationPlan) -> str:
    counts = Counter(r.state for r in plan.resolutions if r.state != RESOLVED)
    return ", ".join(f"{state} {count}" for state, count in sorted(counts.items()))


def write_review(plans: List[OrganizationPlan], path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=REVIEW_FIELDS)
        writer.writeheader()
        for plan in plans:
            organization = plan.organization
            bound = [u for u in organization.users if u.user_guid]
            writer.writerow(
                {
                    "organization_id": organization.organization_id,
                    "organization_name": organization.name,
                    "organization_status": organization.status or "",
                    "outcome": plan.outcome,
                    "current_business_guid": organization.current_guid or "",
                    "proposed_business_guid": plan.proposed_guid or "",
                    "proposed_business_name": plan.proposed_name or "",
                    "bound_users": len(bound),
                    "active_bound_users": sum(1 for u in bound if u.is_active),
                    "business_guids": _business_guid_summary(plan),
                    "users_not_resolved": _unresolved_summary(plan),
                    "guid_shared_with": " ".join(
                        str(organization_id)
                        for organization_id in plan.guid_shared_with
                    ),
                }
            )


def write_user_review(plans: List[OrganizationPlan], path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=USER_REVIEW_FIELDS)
        writer.writeheader()
        for plan in plans:
            for resolution in plan.resolutions:
                writer.writerow(
                    {
                        "organization_id": plan.organization.organization_id,
                        "organization_name": plan.organization.name,
                        "user_profile_id": resolution.user.user_profile_id,
                        "is_active": resolution.user.is_active,
                        "user_guid": resolution.user.user_guid,
                        "state": resolution.state,
                        "source": resolution.source or "",
                        "business_guid": resolution.business_guid or "",
                        "business_name": resolution.business_name or "",
                        "last_login_at": resolution.user.last_login_at or "",
                    }
                )


def sql_literal(value: Optional[str]) -> str:
    if value is None:
        return "NULL"
    cleaned = "".join(ch for ch in value if ch >= " " or ch == "\t")
    return "'" + cleaned.replace("'", "''") + "'"


def _load_statements(plans: List[OrganizationPlan], audit_username: str) -> List[str]:
    rows = ",\n".join(
        f"    ({plan.organization.organization_id}, "
        f"{sql_literal(plan.proposed_guid)}, {sql_literal(plan.proposed_name)})"
        for plan in plans
    )
    return [
        f"SET LOCAL app.username = {sql_literal(audit_username)}",
        f"CREATE TEMP TABLE {TEMP_TABLE} (\n"
        "    organization_id integer PRIMARY KEY,\n"
        "    bceid_business_guid varchar(64) NOT NULL,\n"
        "    bceid_business_name varchar(500)\n"
        ") ON COMMIT DROP",
        f"INSERT INTO {TEMP_TABLE} "
        "(organization_id, bceid_business_guid, bceid_business_name) VALUES\n"
        f"{rows}",
    ]


def patch_statements(plans: List[OrganizationPlan]) -> List[str]:
    """Statements that set each planned organization's GUID, then verify."""
    patch_plans = [plan for plan in plans if plan.outcome == PATCH]
    return _load_statements(patch_plans, AUDIT_USERNAME) + [
        "UPDATE organization AS o\n"
        "SET bceid_business_guid = b.bceid_business_guid,\n"
        "    bceid_business_name = b.bceid_business_name,\n"
        f"    update_user = {sql_literal(AUDIT_USERNAME)},\n"
        "    update_date = now()\n"
        f"FROM {TEMP_TABLE} AS b\n"
        "WHERE o.organization_id = b.organization_id\n"
        "  AND (o.bceid_business_guid IS NULL\n"
        "       OR upper(o.bceid_business_guid) = b.bceid_business_guid)",
        "DO $$\n"
        "DECLARE\n"
        "    planned integer;\n"
        "    matching integer;\n"
        "BEGIN\n"
        f"    SELECT count(*) INTO planned FROM {TEMP_TABLE};\n"
        "    SELECT count(*) INTO matching\n"
        f"    FROM {TEMP_TABLE} AS b\n"
        "    JOIN organization AS o ON o.organization_id = b.organization_id\n"
        "    WHERE o.bceid_business_guid = b.bceid_business_guid;\n"
        "    IF matching <> planned THEN\n"
        "        RAISE EXCEPTION 'BCeID business GUID backfill: % of % planned "
        "organizations hold the planned GUID', matching, planned;\n"
        "    END IF;\n"
        "    RAISE NOTICE 'BCeID business GUID backfill: % organizations hold "
        "the planned GUID', matching;\n"
        "END\n"
        "$$",
    ]


def rollback_statements(plans: List[OrganizationPlan]) -> List[str]:
    """Statements that clear the GUIDs a committed patch set.

    Only organizations whose GUID was empty when planned are patched, so
    clearing them restores the previous state. An organization changed since
    the patch is left alone.
    """
    patch_plans = [plan for plan in plans if plan.outcome == PATCH]
    return _load_statements(patch_plans, ROLLBACK_AUDIT_USERNAME) + [
        "UPDATE organization AS o\n"
        "SET bceid_business_guid = NULL,\n"
        "    bceid_business_name = NULL,\n"
        f"    update_user = {sql_literal(ROLLBACK_AUDIT_USERNAME)},\n"
        "    update_date = now()\n"
        f"FROM {TEMP_TABLE} AS b\n"
        "WHERE o.organization_id = b.organization_id\n"
        "  AND o.bceid_business_guid = b.bceid_business_guid",
    ]


def render_sql_file(statements: List[str], header: str) -> str:
    body = ";\n\n".join(statements) + ";"
    return (
        f"{header}\n"
        "\\set ON_ERROR_STOP on\n\n"
        "BEGIN;\n\n"
        f"{body}\n\n"
        "-- Dry run: nothing is saved. Change ROLLBACK to COMMIT for the real run.\n"
        "ROLLBACK;\n"
    )


def _sql_header(title: str, environment: str, count: int) -> str:
    generated = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return (
        f"-- {title}\n"
        f"-- Environment: {environment}. Organizations: {count}.\n"
        f"-- Generated {generated} by lcfs.scripts.bceid_business_guid_backfill.\n"
        '-- Run with psql in one transaction: psql "<connection>" -f <this file>'
    )


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------


def check_output_dir(out: Path) -> Path:
    """Refuse an output folder inside the repository, except its site/ folder."""
    out = out.resolve()
    repository_root = Path(__file__).resolve().parents[3]
    inside_repository = out == repository_root or repository_root in out.parents
    allowed = repository_root / "site"
    if inside_repository and not (out == allowed or allowed in out.parents):
        raise ValueError(
            f"{out} is inside the repository. Use a folder outside it, "
            f"or under {allowed} (gitignored)."
        )
    out.mkdir(parents=True, exist_ok=True)
    return out


def run_lookup(
    args, client_factory: Callable[[str], CssApiClient] = client_from_environment
) -> int:
    out = check_output_dir(Path(args.out))
    cache_path = out / "css_lookups.csv"
    organizations = read_export(Path(args.users))
    cache = read_cache(cache_path, args.env)
    pending = users_to_look_up(
        organizations, cache, all_users=args.all_users, refresh=args.refresh
    )
    print(f"{len(pending)} users to look up in {args.env}.")
    if not pending:
        return 0

    client = client_factory(args.env)
    outcomes = Counter()
    for index, user_guid in enumerate(pending, start=1):
        result = client.lookup(user_guid)
        append_cache(cache_path, args.env, user_guid, result)
        outcomes[result.status] += 1
        if index % 25 == 0 or index == len(pending):
            print(f"  {index}/{len(pending)} looked up")
        if args.delay and index < len(pending):
            time.sleep(args.delay)

    print(
        "Lookups: "
        + ", ".join(f"{status} {count}" for status, count in sorted(outcomes.items()))
    )
    if outcomes[LOOKUP_ERROR]:
        print("Re-run lookup to retry the errors.")
    return 0


def run_plan(args) -> int:
    out = check_output_dir(Path(args.out))
    organizations = read_export(Path(args.users))
    cache = read_cache(out / "css_lookups.csv", args.env)
    plans = build_plans(organizations, cache)

    write_review(plans, out / "review.csv")
    write_user_review(plans, out / "users_review.csv")
    patch_count = sum(1 for plan in plans if plan.outcome == PATCH)
    for name in ("patch.sql", "rollback.sql"):
        (out / name).unlink(missing_ok=True)
    if patch_count:
        (out / "patch.sql").write_text(
            render_sql_file(
                patch_statements(plans),
                _sql_header("BCeID business GUID backfill", args.env, patch_count),
            ),
            encoding="utf-8",
        )
        (out / "rollback.sql").write_text(
            render_sql_file(
                rollback_statements(plans),
                _sql_header(
                    "BCeID business GUID backfill rollback", args.env, patch_count
                ),
            ),
            encoding="utf-8",
        )

    outcomes = Counter(plan.outcome for plan in plans)
    print(f"{len(plans)} organizations in {args.env}:")
    for outcome, count in sorted(outcomes.items()):
        print(f"  {outcome}: {count}")
    print(f"Wrote review.csv and users_review.csv to {out}.")
    if patch_count:
        print("Wrote patch.sql and rollback.sql. Review review.csv before running.")
    else:
        print("Nothing to patch.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m lcfs.scripts.bceid_business_guid_backfill",
        description="Fill organization.bceid_business_guid for one environment.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("lookup", "Look up bound users with no recorded GUID in the CSS API."),
        ("plan", "Write the review files, patch.sql and rollback.sql."),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--env", required=True, choices=ENVIRONMENTS)
        command.add_argument(
            "--users", required=True, help="CSV from bceid_business_guid_export.sql"
        )
        command.add_argument(
            "--out", required=True, help="Output folder, outside the repository"
        )
        if name == "lookup":
            command.add_argument(
                "--all-users",
                action="store_true",
                help="Also look up users whose GUID was recorded at login.",
            )
            command.add_argument(
                "--refresh",
                action="store_true",
                help="Look up again users already cached.",
            )
            command.add_argument(
                "--delay",
                type=float,
                default=0.2,
                help="Seconds between lookups (default 0.2).",
            )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "lookup":
            return run_lookup(args)
        return run_plan(args)
    except (CssApiError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
