import time
from unittest.mock import AsyncMock, patch, MagicMock, Mock

import pytest
import json
import jwt
import redis
from cryptography.hazmat.primitives.asymmetric import rsa
from starlette.exceptions import HTTPException
from starlette.requests import Request
from redis.asyncio import Redis, ConnectionPool

from lcfs.db.models import UserProfile
from lcfs.services.keycloak import authentication
from lcfs.services.keycloak.authentication import (
    JWKS_MIN_REFRESH_SECONDS,
    JWKS_TTL_SECONDS,
    UserAuthentication,
    clear_signing_key_cache,
)
from lcfs.settings import Settings

WELL_KNOWN = "https://example.com/.well-known/openid-configuration"
ISSUER = "https://example.com/realms/standard"
PROVIDER_KEYS = {
    "keys": [{"kty": "RSA", "kid": "key2", "use": "sig", "n": "def", "e": "AQAB"}]
}


@pytest.fixture(autouse=True)
def empty_signing_key_cache():
    clear_signing_key_cache()
    yield
    clear_signing_key_cache()


def provider_responses(issuer=ISSUER, keys=PROVIDER_KEYS):
    oidc = MagicMock()
    oidc.json.return_value = {"jwks_uri": "https://example.com/jwks", "issuer": issuer}
    oidc.raise_for_status = MagicMock()
    certs = MagicMock()
    certs.json.return_value = keys
    certs.raise_for_status = MagicMock()
    return [oidc, certs]


def make_backend(redis_client=None, **settings_overrides):
    settings = MagicMock(well_known_endpoint=WELL_KNOWN, keycloak_issuer=None)
    for name, value in settings_overrides.items():
        setattr(settings, name, value)
    return UserAuthentication(
        redis_client=redis_client or AsyncMock(),
        session_factory=AsyncMock(),
        settings=settings,
    )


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
@patch("httpx.AsyncClient.get")
async def test_signing_keys_are_never_read_from_redis(mock_httpx_get):
    """Keys planted in the shared cache are ignored; the provider's are used."""
    redis_client = AsyncMock()
    redis_client.get = AsyncMock(
        return_value=json.dumps(
            {"jwks": {"keys": [{"kid": "planted"}]}, "jwks_uri": "https://x"}
        )
    )
    mock_httpx_get.side_effect = provider_responses()
    backend = make_backend(redis_client)

    await backend.refresh_jwk()

    assert backend.jwks == PROVIDER_KEYS
    assert backend.jwks_uri == "https://example.com/jwks"
    assert backend.issuer == ISSUER
    redis_client.get.assert_not_awaited()
    redis_client.set.assert_not_awaited()
    mock_httpx_get.assert_any_call(WELL_KNOWN)
    mock_httpx_get.assert_any_call("https://example.com/jwks")


@pytest.mark.anyio
@patch("httpx.AsyncClient.get")
async def test_signing_keys_are_reused_within_their_lifetime(mock_httpx_get):
    mock_httpx_get.side_effect = provider_responses()

    await make_backend().refresh_jwk()
    second = make_backend()
    await second.refresh_jwk()

    assert mock_httpx_get.call_count == 2
    assert second.jwks == PROVIDER_KEYS
    assert second.issuer == ISSUER


@pytest.mark.anyio
@patch("httpx.AsyncClient.get")
async def test_signing_keys_are_fetched_again_after_their_lifetime(
    mock_httpx_get, monkeypatch
):
    rotated = {"keys": [{"kid": "key3"}]}
    mock_httpx_get.side_effect = provider_responses() + provider_responses(keys=rotated)
    now = 1_000.0
    monkeypatch.setattr(authentication.time, "monotonic", lambda: now)
    await make_backend().refresh_jwk()

    now += JWKS_TTL_SECONDS + 1
    backend = make_backend()
    await backend.refresh_jwk()

    assert backend.jwks == rotated
    assert mock_httpx_get.call_count == 4


@pytest.mark.anyio
@patch("httpx.AsyncClient.get")
async def test_forced_refresh_is_rate_limited(mock_httpx_get, monkeypatch):
    rotated = {"keys": [{"kid": "key3"}]}
    mock_httpx_get.side_effect = provider_responses() + provider_responses(keys=rotated)
    now = 1_000.0
    monkeypatch.setattr(authentication.time, "monotonic", lambda: now)
    backend = make_backend()
    await backend.refresh_jwk()

    now += JWKS_MIN_REFRESH_SECONDS - 1
    await backend.refresh_jwk(force=True)
    assert mock_httpx_get.call_count == 2
    assert backend.jwks == PROVIDER_KEYS

    now += 2
    await backend.refresh_jwk(force=True)
    assert mock_httpx_get.call_count == 4
    assert backend.jwks == rotated


@pytest.mark.anyio
@patch("httpx.AsyncClient.get")
async def test_failed_forced_refresh_keeps_keys_within_their_lifetime(
    mock_httpx_get, monkeypatch
):
    mock_httpx_get.side_effect = provider_responses() + [Exception("unreachable")]
    now = 1_000.0
    monkeypatch.setattr(authentication.time, "monotonic", lambda: now)
    backend = make_backend()
    await backend.refresh_jwk()

    now += JWKS_MIN_REFRESH_SECONDS + 1
    await backend.refresh_jwk(force=True)

    assert backend.jwks == PROVIDER_KEYS


@pytest.mark.anyio
@patch("httpx.AsyncClient.get")
async def test_failed_forced_refresh_also_waits_before_the_next(
    mock_httpx_get, monkeypatch
):
    """While the provider is failing, unknown key IDs can't make every request
    fetch the keys again."""
    rotated = {"keys": [{"kid": "key3"}]}
    mock_httpx_get.side_effect = (
        provider_responses()
        + [Exception("unreachable")]
        + provider_responses(keys=rotated)
    )
    now = 1_000.0
    monkeypatch.setattr(authentication.time, "monotonic", lambda: now)
    backend = make_backend()
    await backend.refresh_jwk()

    now += JWKS_MIN_REFRESH_SECONDS + 1
    await backend.refresh_jwk(force=True)
    assert mock_httpx_get.call_count == 3

    now += JWKS_MIN_REFRESH_SECONDS - 1
    await make_backend().refresh_jwk(force=True)
    assert mock_httpx_get.call_count == 3

    now += 2
    retried = make_backend()
    await retried.refresh_jwk(force=True)
    assert mock_httpx_get.call_count == 5
    assert retried.jwks == rotated


@pytest.mark.anyio
@patch("httpx.AsyncClient.get")
async def test_failed_refresh_after_lifetime_is_an_error(mock_httpx_get, monkeypatch):
    mock_httpx_get.side_effect = provider_responses() + [Exception("unreachable")]
    now = 1_000.0
    monkeypatch.setattr(authentication.time, "monotonic", lambda: now)
    await make_backend().refresh_jwk()

    now += JWKS_TTL_SECONDS + 1
    with pytest.raises(HTTPException) as exc_info:
        await make_backend().refresh_jwk()

    assert exc_info.value.status_code == 500


@pytest.mark.anyio
@pytest.mark.parametrize("keys", [{}, {"keys": "not-a-list"}, ["not", "a", "dict"]])
@patch("httpx.AsyncClient.get")
async def test_refresh_rejects_a_response_without_keys(mock_httpx_get, keys):
    mock_httpx_get.side_effect = provider_responses(keys=keys)

    with pytest.raises(HTTPException) as exc_info:
        await make_backend().refresh_jwk()

    assert exc_info.value.status_code == 500


@pytest.mark.anyio
@patch("httpx.AsyncClient.get")
async def test_refresh_needs_an_issuer_unless_one_is_configured(mock_httpx_get):
    mock_httpx_get.side_effect = provider_responses(issuer=None) * 2

    with pytest.raises(HTTPException) as exc_info:
        await make_backend().refresh_jwk()
    assert exc_info.value.status_code == 500

    configured = make_backend(keycloak_issuer="http://keycloak.localhost/realms/x")
    await configured.refresh_jwk()
    assert configured.jwks == PROVIDER_KEYS


def signed_token(private_key, issuer, kid="key-id"):
    return jwt.encode(
        {
            "iss": issuer,
            "aud": "your-audience",
            "azp": "your-audience",
            "typ": "Bearer",
            "exp": int(time.time()) + 300,
        },
        private_key,
        algorithm="RS256",
        headers={"kid": kid},
    )


@pytest.fixture(scope="module")
def private_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def cache_public_key(private_key, issuer=ISSUER, kid="key-id"):
    public_jwk = json.loads(
        jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key())
    )
    public_jwk["kid"] = kid
    authentication._signing_keys[WELL_KNOWN] = authentication.OidcSigningKeys(
        jwks={"keys": [public_jwk]},
        jwks_uri="https://example.com/jwks",
        issuer=issuer,
        fetched_at=time.monotonic(),
    )


@pytest.mark.anyio
async def test_token_from_another_issuer_is_rejected(private_key):
    cache_public_key(private_key)
    backend = make_backend(keycloak_audience="your-audience")
    request = MagicMock(spec=Request)
    request.headers = {
        "Authorization": f"Bearer {signed_token(private_key, 'https://other.example.com/realms/x')}"
    }

    with pytest.raises(HTTPException) as exc_info:
        await backend.authenticate(request)

    assert exc_info.value.status_code == 401
    assert "issuer" in exc_info.value.detail.lower()


@pytest.mark.anyio
async def test_token_is_checked_against_the_configured_issuer_first(private_key):
    cache_public_key(private_key)
    backend = make_backend(
        keycloak_audience="your-audience",
        keycloak_issuer="http://keycloak.localhost/realms/lcfs-local",
    )
    request = MagicMock(spec=Request)
    request.headers = {"Authorization": f"Bearer {signed_token(private_key, ISSUER)}"}

    with pytest.raises(HTTPException) as exc_info:
        await backend.authenticate(request)

    assert exc_info.value.status_code == 401
    assert "issuer" in exc_info.value.detail.lower()


@pytest.mark.anyio
@patch("httpx.AsyncClient.get")
async def test_unknown_key_id_fetches_the_keys_again(mock_httpx_get, private_key):
    """A rotated key is picked up at once, not after the cache expires."""
    public_jwk = json.loads(
        jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key())
    )
    public_jwk["kid"] = "rotated-key"
    cache_public_key(private_key, kid="old-key")
    authentication._signing_keys[WELL_KNOWN] = authentication.OidcSigningKeys(
        **{
            **authentication._signing_keys[WELL_KNOWN].__dict__,
            "fetched_at": time.monotonic() - JWKS_MIN_REFRESH_SECONDS - 1,
        }
    )
    mock_httpx_get.side_effect = provider_responses(keys={"keys": [public_jwk]})
    backend = make_backend(keycloak_audience="your-audience")
    request = MagicMock(spec=Request)
    request.headers = {
        "Authorization": f"Bearer {signed_token(private_key, ISSUER, kid='rotated-key')}"
    }

    backend.session_factory = MagicMock(side_effect=RuntimeError("db"))

    with pytest.raises(RuntimeError, match="db"):
        await backend.authenticate(request)

    # The token verified with the fetched key and reached the user lookup.
    assert mock_httpx_get.call_count == 2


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
