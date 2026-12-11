import json
import time
from dataclasses import dataclass
from typing import Optional

import httpx
import jwt
import structlog
from fastapi import HTTPException
from redis.asyncio import Redis
from sqlalchemy import func
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.future import select
from sqlalchemy.orm import joinedload
from starlette.authentication import AuthenticationBackend, AuthCredentials

from lcfs.db.models import UserLoginHistory
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.db.models.user.UserRole import UserRole
from lcfs.services.keycloak.dependencies import parse_external_username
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

        # Use a single session for all authentication database operations
        async with self.session_factory() as session:
            async with session.begin():
                user = None

                # Attempt #1: look up by keycloak_user_id
                if preferred_username:
                    try:
                        result = await session.execute(
                            select(UserProfile)
                            .options(
                                joinedload(UserProfile.organization),
                                joinedload(UserProfile.user_roles).joinedload(
                                    UserRole.role
                                ),
                            )
                            .where(
                                func.lower(UserProfile.keycloak_user_id)
                                == preferred_username
                            )
                        )
                        user = result.unique().scalar_one_or_none()
                        if user:
                            # Check if the user is active
                            if not user.is_active:
                                error_text = "The account is currently inactive."
                                await self._create_login_history_in_session(
                                    session, user_token, False, error_text
                                )
                                raise HTTPException(status_code=403, detail=error_text)
                            else:
                                # Already found by keycloak_user_id => return
                                return AuthCredentials(["authenticated"]), user

                    except NoResultFound:
                        pass

                # Attempt #2: if user was not found by keycloak_user_id, look up by email + username
                if email and not user:
                    user_query = (
                        select(UserProfile)
                        .options(
                            joinedload(UserProfile.organization),
                            joinedload(UserProfile.user_roles).joinedload(
                                UserRole.role
                            ),
                        )
                        .where(
                            func.lower(UserProfile.keycloak_email) == email,
                            func.lower(UserProfile.keycloak_username)
                            == parse_external_username(user_token),
                        )
                    )
                    # Check for Government or Supplier affiliation
                    if user_token["identity_provider"] == "idir":
                        user_query = user_query.where(
                            UserProfile.organization_id.is_(None)
                        )
                    elif user_token["identity_provider"] == "bceidbusiness":
                        user_query = user_query.where(
                            UserProfile.organization_id.isnot(None)
                        )
                    else:
                        error_text = "Unknown identity provider."
                        raise HTTPException(status_code=401, detail=error_text)

                    user_result = await session.execute(user_query)
                    user = user_result.unique().scalar_one_or_none()

                    if user is None:
                        error_text = "No User with that configuration exists."
                        await self._create_login_history_in_session(
                            session, user_token, False, error_text
                        )
                        raise HTTPException(status_code=403, detail=error_text)

                    # Check if the user is active
                    if not user.is_active:
                        error_text = "The account is currently inactive."
                        await self._create_login_history_in_session(
                            session, user_token, False, error_text
                        )
                        raise HTTPException(status_code=403, detail=error_text)
                else:
                    if not user:
                        error_text = (
                            "preferred_username or email is required in JWT payload."
                        )
                        raise HTTPException(status_code=401, detail=error_text)

                # Map the keycloak user id to the user for future login caching
                if user and user.keycloak_user_id != user_token["preferred_username"]:
                    user.keycloak_user_id = user_token["preferred_username"]
                    session.add(user)

                # Create successful login history
                await self._create_login_history_in_session(session, user_token, True)

                return AuthCredentials(["authenticated"]), user

    async def _create_login_history_in_session(
        self, session, user_token, is_success, error_msg=None
    ):
        """
        Create login history within an existing session (used during authentication).
        """
        email = user_token.get("email", "").lower()
        username = parse_external_username(user_token)
        preferred_username = user_token.get("preferred_username", "").lower()

        login_history = UserLoginHistory(
            keycloak_email=email,
            external_username=username,
            keycloak_user_id=preferred_username,
            is_login_successful=is_success,
            login_error_message=error_msg,
        )
        session.add(login_history)
