from types import SimpleNamespace
from unittest.mock import AsyncMock, patch, MagicMock, Mock

import pytest
import json
import redis
from sqlalchemy import delete, func, select
from starlette.exceptions import HTTPException
from starlette.requests import Request
from redis.asyncio import Redis, ConnectionPool

from lcfs.db.models import UserLoginHistory, UserProfile
from lcfs.services.keycloak.authentication import UserAuthentication
from lcfs.services.keycloak.dependencies import parse_bceid_business
from lcfs.settings import Settings


@pytest.fixture
def redis_client():
    return AsyncMock()


@pytest.fixture
def session_generator():
    async_context = MagicMock()
    return async_context


@pytest.fixture
def settings():
    return Settings(
        well_known_endpoint="https://example.com/.well-known/openid-configuration",
        keycloak_audience="your-audience",
    )


@pytest.fixture
def auth_backend(redis_client, session_generator, settings):
    return UserAuthentication(redis_client, session_generator[0], settings)


@pytest.mark.anyio
async def test_load_jwk_from_redis(auth_backend):
    # Mock auth_backend.redis_client.get to return a JSON string directly
    mock_redis = AsyncMock()
    mock_redis.get = AsyncMock(
        return_value='{"jwks": "jwks_data", "jwks_uri": "jwks_uri_data"}'
    )

    # Patch Redis client in the auth backend
    with patch.object(auth_backend, "redis_client", mock_redis):
        await auth_backend.refresh_jwk()

        # Assertions to verify JWKS data was loaded correctly
        assert auth_backend.jwks == "jwks_data"
        assert auth_backend.jwks_uri == "jwks_uri_data"

        # Verify that Redis `get` was called with the correct key
        mock_redis.get.assert_awaited_once_with("jwks_data")


@pytest.mark.anyio
@patch("httpx.AsyncClient.get")
async def test_refresh_jwk_sets_new_keys_in_redis(mock_httpx_get, redis_client):
    # Mock responses for the well-known endpoint and JWKS URI
    mock_oidc_response = MagicMock()
    mock_oidc_response.json.return_value = {"jwks_uri": "https://example.com/jwks"}
    mock_oidc_response.raise_for_status = MagicMock()

    mock_certs_response = MagicMock()
    mock_certs_response.json.return_value = {
        "keys": [{"kty": "RSA", "kid": "key2", "use": "sig", "n": "def", "e": "AQAB"}]
    }
    mock_certs_response.raise_for_status = MagicMock()

    # Configure the mock to return the above responses in order
    mock_httpx_get.side_effect = [mock_oidc_response, mock_certs_response]

    # Mock Redis client behavior
    redis_client.get = AsyncMock(return_value=None)  # JWKS data not in cache
    redis_client.set = AsyncMock()

    # Create auth_backend with the mocked Redis client
    auth_backend = UserAuthentication(
        redis_client=redis_client,
        session_factory=AsyncMock(),
        settings=MagicMock(
            well_known_endpoint="https://example.com/.well-known/openid-configuration"
        ),
    )

    # Call refresh_jwk
    await auth_backend.refresh_jwk()

    # Assertions to verify JWKS data was fetched and set correctly
    expected_jwks = {
        "keys": [{"kty": "RSA", "kid": "key2", "use": "sig", "n": "def", "e": "AQAB"}]
    }
    assert auth_backend.jwks == expected_jwks
    assert auth_backend.jwks_uri == "https://example.com/jwks"

    # Verify that Redis `get` was called with "jwks_data"
    redis_client.get.assert_awaited_once_with("jwks_data")

    # Verify that the well-known endpoint was called twice
    assert mock_httpx_get.call_count == 2
    mock_httpx_get.assert_any_call(
        "https://example.com/.well-known/openid-configuration"
    )
    mock_httpx_get.assert_any_call("https://example.com/jwks")

    # Verify that Redis `set` was called with the correct parameters
    expected_jwks_data = {
        "jwks": expected_jwks,
        "jwks_uri": "https://example.com/jwks",
    }
    redis_client.set.assert_awaited_once_with(
        "jwks_data", json.dumps(expected_jwks_data), ex=86400
    )


@pytest.mark.anyio
async def test_authenticate_no_auth_header(auth_backend):
    request = MagicMock(spec=Request)
    request.headers = {}

    with pytest.raises(HTTPException) as exc_info:
        await auth_backend.authenticate(request)

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Authorization header is required"


@pytest.mark.anyio
async def test_authenticate_rejects_id_token_type(auth_backend):
    request = MagicMock(spec=Request)
    request.headers = {"Authorization": "Bearer signed-token"}
    auth_backend.jwks = {"keys": [{"kid": "key-id"}]}
    auth_backend.refresh_jwk = AsyncMock()

    with (
        patch(
            "lcfs.services.keycloak.authentication.jwt.get_unverified_header",
            return_value={"kid": "key-id", "typ": "JWT"},
        ),
        patch(
            "lcfs.services.keycloak.authentication.jwt.algorithms.RSAAlgorithm.from_jwk",
            return_value=object(),
        ),
        patch(
            "lcfs.services.keycloak.authentication.jwt.decode",
            return_value={"typ": "ID", "azp": auth_backend.settings.keycloak_audience},
        ),
    ):
        with pytest.raises(HTTPException) as exc_info:
            await auth_backend.authenticate(request)

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Token type must be Bearer"


@pytest.mark.anyio
async def test_authenticate_rejects_token_from_another_authorized_party(auth_backend):
    request = MagicMock(spec=Request)
    request.headers = {"Authorization": "Bearer signed-token"}
    auth_backend.jwks = {"keys": [{"kid": "key-id"}]}
    auth_backend.refresh_jwk = AsyncMock()

    with (
        patch(
            "lcfs.services.keycloak.authentication.jwt.get_unverified_header",
            return_value={"kid": "key-id", "typ": "JWT"},
        ),
        patch(
            "lcfs.services.keycloak.authentication.jwt.algorithms.RSAAlgorithm.from_jwk",
            return_value=object(),
        ),
        patch(
            "lcfs.services.keycloak.authentication.jwt.decode",
            return_value={"typ": "Bearer", "azp": "another-client"},
        ),
    ):
        with pytest.raises(HTTPException) as exc_info:
            await auth_backend.authenticate(request)

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Token client is not authorized"


# BCeID business claims (#5525)

FAKE_BUSINESS_GUID = "0123456789abcdef0123456789abcdef"
FAKE_BUSINESS_NAME = "Test Business Ltd."


def _bceid_token(**overrides):
    token = {
        "identity_provider": "bceidbusiness",
        "preferred_username": "fedcba9876543210fedcba9876543210@bceidbusiness",
        "bceid_username": "testbceiduser",
        "email": "bceid.user@example.com",
        "bceid_business_guid": FAKE_BUSINESS_GUID,
        "bceid_business_name": FAKE_BUSINESS_NAME,
    }
    token.update(overrides)
    return token


def _idir_token():
    return {
        "identity_provider": "idir",
        "preferred_username": "abcdef0123456789abcdef0123456789@idir",
        "idir_username": "TESTIDIR",
        "email": "idir.user@example.com",
    }


class _AsyncContext:
    def __init__(self, value):
        self.value = value

    async def __aenter__(self):
        return self.value

    async def __aexit__(self, *exc_info):
        return False


def _session_returning(user):
    """A session whose first lookup (match on keycloak_user_id) finds `user`."""
    session = MagicMock()
    session.begin = MagicMock(return_value=_AsyncContext(session))
    result = MagicMock()
    result.unique.return_value.scalar_one_or_none.return_value = user
    session.execute = AsyncMock(return_value=result)
    return session


def test_parse_bceid_business_normalizes_guid():
    guid, name = parse_bceid_business(
        _bceid_token(bceid_business_guid=f"  {FAKE_BUSINESS_GUID}  ")
    )
    assert guid == FAKE_BUSINESS_GUID.upper()
    assert name == FAKE_BUSINESS_NAME


def test_parse_bceid_business_returns_none_for_idir():
    assert parse_bceid_business(_idir_token()) == (None, None)


@pytest.mark.parametrize(
    "guid_claim, name_claim",
    [(None, None), ("", "   "), (["not", "a", "string"], 123)],
)
def test_parse_bceid_business_ignores_missing_or_malformed_claims(
    guid_claim, name_claim
):
    token = _bceid_token(bceid_business_guid=guid_claim, bceid_business_name=name_claim)
    assert parse_bceid_business(token) == (None, None)


def test_parse_bceid_business_truncates_to_column_lengths():
    guid, name = parse_bceid_business(
        _bceid_token(bceid_business_guid="a" * 100, bceid_business_name="b" * 900)
    )
    assert guid == "A" * 64
    assert name == "b" * 500


@pytest.mark.anyio
async def test_login_history_records_bceid_business_claims(auth_backend):
    session = MagicMock()

    await auth_backend._create_login_history_in_session(
        session, _bceid_token(), False, "No User with that configuration exists."
    )

    history = session.add.call_args[0][0]
    assert isinstance(history, UserLoginHistory)
    assert history.bceid_business_guid == FAKE_BUSINESS_GUID.upper()
    assert history.bceid_business_name == FAKE_BUSINESS_NAME
    assert history.is_login_successful is False


@pytest.mark.anyio
async def test_login_history_leaves_business_claims_null_for_idir(auth_backend):
    session = MagicMock()

    await auth_backend._create_login_history_in_session(session, _idir_token(), True)

    history = session.add.call_args[0][0]
    assert history.bceid_business_guid is None
    assert history.bceid_business_name is None


class FakeSession:
    """Async session double that keeps added rows only if its transaction commits."""

    def __init__(self, committed, user=None):
        self._committed = committed
        self._user = user
        self._pending = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def begin(self):
        session = self

        class _Transaction:
            async def __aenter__(self):
                return session

            async def __aexit__(self, exc_type, exc, tb):
                if exc_type is None:
                    session._committed.extend(session._pending)
                session._pending = []
                return False

        return _Transaction()

    def add(self, obj):
        self._pending.append(obj)

    async def execute(self, *args, **kwargs):
        result = MagicMock()
        result.unique.return_value.scalar_one_or_none.return_value = self._user
        return result


def _login_backend(settings, session_factory):
    backend = UserAuthentication(AsyncMock(), session_factory, settings)
    backend.refresh_jwk = AsyncMock()
    return backend


def _fake_login_backend(settings, user=None):
    """Backend on fake sessions, plus the list of rows those sessions committed."""
    committed = []
    backend = _login_backend(settings, lambda: FakeSession(committed, user))
    return backend, committed


async def _authenticate_with_claims(backend, claims):
    request = MagicMock(spec=Request)
    request.headers = {"Authorization": "Bearer signed-token"}
    backend.test_keycloak_user = claims
    return await backend.authenticate(request)


IDIR_CLAIMS = {
    "preferred_username": "abc@idir",
    "email": "a@gov.bc.ca",
    "identity_provider": "idir",
    "idir_username": "ABC",
}
UNKNOWN_IDP_CLAIMS = {
    "preferred_username": "abc@github",
    "email": "a@gov.bc.ca",
    "identity_provider": "github",
}
MISSING_IDP_CLAIMS = {"preferred_username": "abc", "email": "a@gov.bc.ca"}
MISSING_USER_CLAIMS = {"identity_provider": "idir", "idir_username": "ABC"}

INACTIVE = "The account is currently inactive."
NO_USER = "No User with that configuration exists."
UNKNOWN_IDP = "Unknown identity provider."
MISSING_CLAIMS = "preferred_username or email is required in JWT payload."


@pytest.mark.anyio
@pytest.mark.parametrize(
    "claims,user,status_code,message,external_username",
    [
        pytest.param(
            IDIR_CLAIMS,
            SimpleNamespace(is_active=False),
            403,
            INACTIVE,
            "abc",
            id="inactive_found_by_keycloak_user_id",
        ),
        pytest.param(
            {**IDIR_CLAIMS, "preferred_username": ""},
            SimpleNamespace(is_active=False),
            403,
            INACTIVE,
            "abc",
            id="inactive_found_by_email",
        ),
        pytest.param(IDIR_CLAIMS, None, 403, NO_USER, "abc", id="user_not_found"),
        pytest.param(
            UNKNOWN_IDP_CLAIMS, None, 401, UNKNOWN_IDP, None, id="unknown_idp"
        ),
        pytest.param(
            MISSING_IDP_CLAIMS, None, 401, UNKNOWN_IDP, None, id="missing_idp"
        ),
        pytest.param(
            MISSING_USER_CLAIMS, None, 401, MISSING_CLAIMS, "abc", id="missing_claims"
        ),
    ],
)
async def test_failed_login_history_survives_auth_rollback(
    settings, claims, user, status_code, message, external_username
):
    backend, committed = _fake_login_backend(settings, user)

    with pytest.raises(HTTPException) as exc_info:
        await _authenticate_with_claims(backend, claims)

    assert exc_info.value.status_code == status_code
    assert exc_info.value.detail == message
    assert len(committed) == 1
    history = committed[0]
    assert isinstance(history, UserLoginHistory)
    assert history.is_login_successful is False
    assert history.login_error_message == message
    assert history.keycloak_email == claims.get("email", "")
    assert history.keycloak_user_id == claims.get("preferred_username", "")
    assert history.external_username == external_username


@pytest.mark.anyio
async def test_successful_login_records_only_success_history(settings):
    user = SimpleNamespace(is_active=True, keycloak_user_id=None, organization=None)
    backend, committed = _fake_login_backend(settings, user)

    credentials, authenticated_user = await _authenticate_with_claims(
        backend, {**IDIR_CLAIMS, "preferred_username": ""}
    )

    assert credentials.scopes == ["authenticated"]
    assert authenticated_user is user
    histories = [row for row in committed if isinstance(row, UserLoginHistory)]
    assert len(histories) == 1
    assert histories[0].is_login_successful is True
    assert histories[0].login_error_message is None


@pytest.mark.anyio
@pytest.mark.parametrize(
    "token, expected_guid, expected_name",
    [
        (_bceid_token(), FAKE_BUSINESS_GUID.upper(), FAKE_BUSINESS_NAME),
        (_idir_token(), None, None),
    ],
)
async def test_authenticate_exposes_business_claims_on_request(
    auth_backend, token, expected_guid, expected_name
):
    user = UserProfile(is_active=True, keycloak_user_id=token["preferred_username"])
    session = _session_returning(user)
    auth_backend.session_factory = MagicMock(return_value=_AsyncContext(session))
    auth_backend.refresh_jwk = AsyncMock()
    auth_backend.test_keycloak_user = token

    request = MagicMock(spec=Request)
    request.headers = {"Authorization": "Bearer test-token"}

    _, authenticated_user = await auth_backend.authenticate(request)

    assert authenticated_user is user
    assert request.state.bceid_business_guid == expected_guid
    assert request.state.bceid_business_name == expected_name
    # An already-bound login does not change binding or add history here.
    session.add.assert_not_called()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "claims,status_code,message",
    [
        pytest.param(
            {
                "preferred_username": "nosuchuser@idir",
                "email": "no.such.user@example.com",
                "identity_provider": "idir",
                "idir_username": "NOSUCHUSER",
            },
            403,
            NO_USER,
            id="user_not_found",
        ),
        pytest.param(UNKNOWN_IDP_CLAIMS, 401, UNKNOWN_IDP, id="unknown_idp"),
        pytest.param(MISSING_USER_CLAIMS, 401, MISSING_CLAIMS, id="missing_claims"),
    ],
)
async def test_failed_login_history_is_committed_to_database(
    dbsession_factory, settings, claims, status_code, message
):
    """Against a real database, the failure row outlives the rejected request."""
    async with dbsession_factory() as check:
        last_id = await check.scalar(
            select(func.coalesce(func.max(UserLoginHistory.user_login_history_id), 0))
        )
    written_by_test = UserLoginHistory.user_login_history_id > last_id
    backend = _login_backend(settings, dbsession_factory)

    try:
        with pytest.raises(HTTPException) as exc_info:
            await _authenticate_with_claims(backend, claims)

        assert exc_info.value.status_code == status_code
        assert exc_info.value.detail == message
        # A fresh session only sees what was actually committed.
        async with dbsession_factory() as check:
            rows = (
                await check.scalars(select(UserLoginHistory).where(written_by_test))
            ).all()
        assert len(rows) == 1
        assert rows[0].is_login_successful is False
        assert rows[0].login_error_message == message
        assert rows[0].keycloak_email == claims.get("email", "")
        assert rows[0].keycloak_user_id == claims.get("preferred_username", "")
    finally:
        # These rows are committed, so remove them for the tests that count history.
        async with dbsession_factory() as cleanup:
            async with cleanup.begin():
                await cleanup.execute(delete(UserLoginHistory).where(written_by_test))
