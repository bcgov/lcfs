import json
import time
from dataclasses import dataclass
from typing import Optional

import httpx
import jwt
import structlog
from fastapi import HTTPException
from redis.asyncio import Redis
from sqlalchemy import func, text, update
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.future import select
from sqlalchemy.orm import joinedload
from starlette.authentication import AuthenticationBackend, AuthCredentials

from lcfs.db.models import UserLoginHistory
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.db.models.user.UserRole import UserRole
from lcfs.services.keycloak.dependencies import (
    parse_bceid_business,
    parse_external_username,
)
from lcfs.settings import Settings

logger = structlog.get_logger(__name__)

# How long fetched signing keys are used before they are fetched again.
JWKS_TTL_SECONDS = 24 * 60 * 60
# A token signed with an unknown key fetches the keys again (key rotation), at
# most this often. The wait counts from the last attempt, failed or not.
JWKS_MIN_REFRESH_SECONDS = 60


@dataclass(frozen=True)
class OidcSigningKeys:
    jwks: dict
    jwks_uri: str
    issuer: Optional[str]
    fetched_at: float


# Signing keys fetched from the identity provider, by well-known endpoint. They
# live only in this process's memory: nothing outside the process, a shared
# cache included, can change which keys the API trusts.
_signing_keys: dict[str, OidcSigningKeys] = {}
# When the keys were last fetched or a fetch was last attempted, by well-known
# endpoint. Failed fetches count, so tokens with unknown key IDs can't make
# every request reach the identity provider while it is failing.
_fetch_attempted_at: dict[str, float] = {}


def clear_signing_key_cache() -> None:
    _signing_keys.clear()
    _fetch_attempted_at.clear()


NO_MATCHING_USER = "No User with that configuration exists."
INACTIVE_ACCOUNT = "The account is currently inactive."
UNKNOWN_IDENTITY_PROVIDER = "Unknown identity provider."
MISSING_USER_CLAIMS = "preferred_username or email is required in JWT payload."

BUSINESS_CHECK_OFF = "off"
BUSINESS_CHECK_REPORT = "report"
BUSINESS_CHECK_ENFORCE = "enforce"
BUSINESS_GUID_MISSING = "BCeID business check: the login token has no business GUID."
BUSINESS_GUID_MISMATCH = (
    "BCeID business check: the business does not match the organization."
)
BUSINESS_GUID_NOT_SET = "BCeID business check: the organization has no business GUID."
BUSINESS_GUID_SET_AT_FIRST_SIGN_IN = (
    "BCeID business check: organization business GUID set at its first sign in."
)
BUSINESS_GUID_WOULD_BE_SET = (
    "BCeID business check: would set the organization business GUID at its "
    "first sign in."
)


class RecordedLoginRejection(HTTPException):
    """
    A rejected login whose attempt is already in the login history.

    Raised inside the authentication transaction and caught before it ends,
    so the history row is committed instead of rolled back with the error.
    """


class UserAuthentication(AuthenticationBackend):
    """
    Class to handle authentication when calling the lcfs api
    """

    def __init__(
        self,
        redis_client: Redis,
        session_factory: async_sessionmaker,
        settings: Settings,
    ):
        self.session_factory = session_factory
        self.settings = settings
        self.redis_client = redis_client
        self.jwks = None
        self.jwks_uri = None
        self.issuer = None
        self.test_keycloak_user = None

    def _use_signing_keys(self, keys: OidcSigningKeys) -> None:
        self.jwks = keys.jwks
        self.jwks_uri = keys.jwks_uri
        self.issuer = keys.issuer

    async def refresh_jwk(self, force: bool = False):
        """
        Load the identity provider's signing keys (JWKS).

        Keys come from this process's cache while they are younger than
        JWKS_TTL_SECONDS, otherwise from the well-known endpoint. With
        force=True (a token signed with an unknown key) they are fetched again
        unless the last attempt, failed or not, was under
        JWKS_MIN_REFRESH_SECONDS ago.
        """
        endpoint = self.settings.well_known_endpoint
        now = time.monotonic()
        cached = _signing_keys.get(endpoint)
        age = now - cached.fetched_at if cached else None
        if cached and age < JWKS_TTL_SECONDS:
            last_attempt = _fetch_attempted_at.get(endpoint, cached.fetched_at)
            if not force or now - last_attempt < JWKS_MIN_REFRESH_SECONDS:
                self._use_signing_keys(cached)
                return

        # Recorded before the first await, so concurrent requests see it too.
        _fetch_attempted_at[endpoint] = now
        try:
            async with httpx.AsyncClient() as client:
                oidc_response = await client.get(endpoint)
                oidc_response.raise_for_status()
                oidc_config = oidc_response.json()
                jwks_uri = oidc_config.get("jwks_uri")

                if not jwks_uri:
                    raise ValueError(
                        "JWKS URI not found in the well-known endpoint response."
                    )

                certs_response = await client.get(jwks_uri)
                certs_response.raise_for_status()
                jwks = certs_response.json()

            if not isinstance(jwks, dict) or not isinstance(jwks.get("keys"), list):
                raise ValueError("JWKS response has no keys.")
            issuer = oidc_config.get("issuer")
            if not issuer and not self.settings.keycloak_issuer:
                raise ValueError(
                    "Issuer not found in the well-known endpoint response."
                )
        except Exception as e:
            # Keep using keys that are still within their lifetime when a
            # forced refresh fails.
            if cached and age < JWKS_TTL_SECONDS:
                logger.warning("Could not refresh signing keys", error=str(e))
                self._use_signing_keys(cached)
                return
            raise HTTPException(
                status_code=500, detail=f"Error refreshing JWK: {str(e)}"
            )

        keys = OidcSigningKeys(
            jwks=jwks, jwks_uri=jwks_uri, issuer=issuer, fetched_at=time.monotonic()
        )
        _signing_keys[endpoint] = keys
        self._use_signing_keys(keys)

    async def authenticate(self, request):
        # Extract the authorization header from the request
        auth = request.headers.get("Authorization")
        if not auth:
            raise HTTPException(
                status_code=401, detail="Authorization header is required"
            )

        # Split the authorization header into scheme and token
        parts = auth.split()
        if parts[0].lower() != "bearer":
            raise HTTPException(
                status_code=401, detail="Authorization header must start with Bearer"
            )
        elif len(parts) == 1:
            raise HTTPException(status_code=401, detail="Token not found")
        elif len(parts) > 2:
            raise HTTPException(
                status_code=401, detail="Authorization header must be Bearer token"
            )

        token = parts[1]
        # Call the method to refresh the JWKs from the cache or the endpoint
        await self.refresh_jwk()

        if not self.test_keycloak_user:
            # Attempt to find the signing key from the cached JWKS payload
            try:
                unverified_header = jwt.get_unverified_header(token)
            except jwt.DecodeError as exc:
                raise HTTPException(status_code=401, detail=str(exc))

            kid = unverified_header.get("kid")
            if not kid:
                raise HTTPException(status_code=401, detail="Token header missing kid")

            if not self.jwks:
                raise HTTPException(
                    status_code=500, detail="JWKS payload is unavailable"
                )

            keys = self.jwks.get("keys", [])
            signing_jwk = next((key for key in keys if key.get("kid") == kid), None)

            if not signing_jwk:
                # JWKS may have rotated. Refresh once and retry lookup before failing.
                await self.refresh_jwk(force=True)
                keys = self.jwks.get("keys", [])
                signing_jwk = next((key for key in keys if key.get("kid") == kid), None)

            if not signing_jwk:
                raise HTTPException(
                    status_code=401, detail="Signing key not found for token"
                )

            try:
                signing_key = jwt.algorithms.RSAAlgorithm.from_jwk(
                    json.dumps(signing_jwk)
                )
            except (ValueError, TypeError) as exc:
                raise HTTPException(status_code=401, detail=str(exc))

            # Decode and validate the JWT token
            try:
                user_token = jwt.decode(
                    token,
                    signing_key,
                    algorithms=["RS256"],
                    audience=self.settings.keycloak_audience,
                    # A configured issuer wins (local Keycloak is reached by
                    # another host name); otherwise the provider's own.
                    issuer=self.settings.keycloak_issuer or self.issuer,
                    options={"verify_exp": True},
                    leeway=5,  # Allows for 5 seconds of clock skew
                )
                # Keycloak sets the token type in the payload `typ` claim
                # ("Bearer" for access tokens, "ID" for ID tokens). The JOSE
                # header `typ` is "JWT" for all of them, so it can't be used.
                if user_token.get("typ") != "Bearer":
                    raise HTTPException(
                        status_code=401, detail="Token type must be Bearer"
                    )
                if user_token.get("azp") != self.settings.keycloak_audience:
                    raise HTTPException(
                        status_code=401, detail="Token client is not authorized"
                    )
            except jwt.ExpiredSignatureError:
                raise HTTPException(status_code=401, detail="Token has expired")
            except (jwt.InvalidTokenError, jwt.DecodeError) as exc:
                raise HTTPException(status_code=401, detail=str(exc))
        else:
            user_token = self.test_keycloak_user

        # Normalize
        preferred_username = user_token.get("preferred_username", "").lower()
        email = user_token.get(
            "email",
            (
                "lcfstest@gov.bc.ca"
                if user_token.get("idir_username", "").lower() == "lcfstest"
                else ""
            ),
        ).lower()

        # Keep the token's BCeID business claims on the request so that
        # POST /users/logged-in can record them in the login history.
        bceid_business_guid, bceid_business_name = parse_bceid_business(user_token)
        request.state.bceid_business_guid = bceid_business_guid
        request.state.bceid_business_name = bceid_business_name

        # Use a single session for all authentication database operations.
        # A rejection that wrote a login history row is caught inside the
        # transaction block, so the row is committed before the error is raised.
        async with self.session_factory() as session:
            rejection = None
            async with session.begin():
                try:
                    user = await self._match_user(
                        session, request, user_token, preferred_username, email
                    )
                except RecordedLoginRejection as exc:
                    rejection = exc
            if rejection is not None:
                raise HTTPException(
                    status_code=rejection.status_code, detail=rejection.detail
                )
            return AuthCredentials(["authenticated"]), user

    async def _match_user(
        self, session, request, user_token, preferred_username, email
    ) -> UserProfile:
        """Find the LCFS user for a token, binding it on the first sign in."""
        user = None

        # Attempt #1: look up by keycloak_user_id
        if preferred_username:
            try:
                result = await session.execute(
                    select(UserProfile)
                    .options(
                        joinedload(UserProfile.organization),
                        joinedload(UserProfile.user_roles).joinedload(UserRole.role),
                    )
                    .where(
                        func.lower(UserProfile.keycloak_user_id) == preferred_username
                    )
                )
                user = result.unique().scalar_one_or_none()
                if user:
                    # Check if the user is active
                    if not user.is_active:
                        await self._reject(session, user_token, INACTIVE_ACCOUNT)
                    await self._check_bceid_business(
                        session, request, user_token, user, first_bind=False
                    )
                    # Already found by keycloak_user_id => return
                    return user

            except NoResultFound:
                pass

        # Attempt #2: if user was not found by keycloak_user_id, look up by email + username
        if email and not user:
            identity_provider = user_token.get("identity_provider")
            if identity_provider not in ("idir", "bceidbusiness"):
                await self._reject(
                    session, user_token, UNKNOWN_IDENTITY_PROVIDER, status_code=401
                )

            user_query = (
                select(UserProfile)
                .options(
                    joinedload(UserProfile.organization),
                    joinedload(UserProfile.user_roles).joinedload(UserRole.role),
                )
                .where(
                    func.lower(UserProfile.keycloak_email) == email,
                    func.lower(UserProfile.keycloak_username)
                    == parse_external_username(user_token),
                )
            )
            # Check for Government or Supplier affiliation
            if identity_provider == "idir":
                user_query = user_query.where(UserProfile.organization_id.is_(None))
            else:
                user_query = user_query.where(UserProfile.organization_id.isnot(None))

            user_result = await session.execute(user_query)
            user = user_result.unique().scalar_one_or_none()

            if user is None:
                await self._reject(session, user_token, NO_MATCHING_USER)

            # Check if the user is active
            if not user.is_active:
                await self._reject(session, user_token, INACTIVE_ACCOUNT)

            note = await self._check_bceid_business(
                session, request, user_token, user, first_bind=True
            )
        else:
            if not user:
                await self._reject(
                    session, user_token, MISSING_USER_CLAIMS, status_code=401
                )

        # Map the keycloak user id to the user for future login caching
        if user and user.keycloak_user_id != user_token["preferred_username"]:
            user.keycloak_user_id = user_token["preferred_username"]
            session.add(user)

        # Create successful login history
        await self._create_login_history_in_session(session, user_token, True, note)

        return user

    async def _reject(
        self, session, user_token, error_text, detail=None, status_code=403
    ):
        """Record a failed attempt, then reject the login (403 by default)."""
        await self._create_login_history_in_session(
            session, user_token, False, error_text
        )
        raise RecordedLoginRejection(
            status_code=status_code, detail=detail or error_text
        )

    def _business_check_mode(self) -> str:
        mode = getattr(self.settings, "bceid_business_guid_check", None)
        if mode in (BUSINESS_CHECK_REPORT, BUSINESS_CHECK_ENFORCE):
            return mode
        return BUSINESS_CHECK_OFF

    async def _check_bceid_business(
        self, session, request, user_token, user, first_bind
    ) -> Optional[str]:
        """
        Check that a Business BCeID login belongs to the organization's business.

        LCFS_BCEID_BUSINESS_GUID_CHECK sets the mode:
        - off (default): no check.
        - report: never rejects. What enforce would do is returned as a note
          for the login history, and kept on request.state.bceid_business_check
          so POST /users/logged-in records it once per sign in.
        - enforce: a token without a business GUID, or with a different one
          from the organization's, is rejected. When an organization with no
          GUID gets its first bound BCeID user, the token's GUID is stored on it.

        Every request of a bound user is checked, not only the first sign in.
        The person signing in only sees the usual "no user" message; the
        reason is in the login history.
        """
        mode = self._business_check_mode()
        organization = user.organization
        if (
            mode == BUSINESS_CHECK_OFF
            or user_token.get("identity_provider") != "bceidbusiness"
            or organization is None
        ):
            return None

        token_guid, token_name = parse_bceid_business(user_token)
        organization_guid = (organization.bceid_business_guid or "").strip().upper()

        problem = None
        if not token_guid:
            problem = BUSINESS_GUID_MISSING
        elif organization_guid and organization_guid != token_guid:
            problem = BUSINESS_GUID_MISMATCH

        if problem and mode == BUSINESS_CHECK_ENFORCE:
            await self._reject(session, user_token, problem, detail=NO_MATCHING_USER)

        if problem:
            note = f"{problem} Allowed in report mode."
        elif organization_guid:
            note = None
        elif first_bind and not await self._organization_has_other_bceid_users(
            session, user
        ):
            if mode == BUSINESS_CHECK_ENFORCE:
                await self._store_organization_business(
                    session, user_token, user, token_guid, token_name
                )
                note = BUSINESS_GUID_SET_AT_FIRST_SIGN_IN
            else:
                note = BUSINESS_GUID_WOULD_BE_SET
        else:
            note = BUSINESS_GUID_NOT_SET

        request.state.bceid_business_check = note
        return note

    async def _organization_has_other_bceid_users(self, session, user) -> bool:
        count = await session.scalar(
            select(func.count())
            .select_from(UserProfile)
            .where(
                UserProfile.organization_id == user.organization_id,
                UserProfile.user_profile_id != user.user_profile_id,
                func.lower(UserProfile.keycloak_user_id).like("%@bceidbusiness"),
            )
        )
        return bool(count)

    async def _store_organization_business(
        self, session, user_token, user, token_guid, token_name
    ):
        """Store the token's business on the organization, if it has none yet."""
        organization_id = user.organization_id
        await session.execute(
            text("SELECT set_config('app.username', :username, true)"),
            {"username": user.keycloak_username or ""},
        )
        result = await session.execute(
            update(Organization)
            .where(
                Organization.organization_id == organization_id,
                Organization.bceid_business_guid.is_(None),
            )
            .values(
                bceid_business_guid=token_guid,
                bceid_business_name=token_name,
                update_user=user.keycloak_username,
            )
        )
        if result.rowcount:
            return
        # Another sign in stored a GUID first: it has to be this business.
        stored_guid = await session.scalar(
            select(Organization.bceid_business_guid).where(
                Organization.organization_id == organization_id
            )
        )
        if (stored_guid or "").strip().upper() != token_guid:
            await self._reject(
                session, user_token, BUSINESS_GUID_MISMATCH, detail=NO_MATCHING_USER
            )

    async def _create_login_history_in_session(
        self, session, user_token, is_success, error_msg=None
    ):
        """
        Create login history within an existing session (used during authentication).
        """
        email = user_token.get("email", "").lower()
        try:
            username = parse_external_username(user_token)
        except HTTPException:
            # Unknown or missing identity provider: record the attempt without it
            username = None
        preferred_username = user_token.get("preferred_username", "").lower()
        bceid_business_guid, bceid_business_name = parse_bceid_business(user_token)

        login_history = UserLoginHistory(
            keycloak_email=email,
            external_username=username,
            keycloak_user_id=preferred_username,
            is_login_successful=is_success,
            login_error_message=error_msg,
            bceid_business_guid=bceid_business_guid,
            bceid_business_name=bceid_business_name,
        )
        session.add(login_history)
