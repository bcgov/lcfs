import os

import pytest
from pydantic import ValidationError

from lcfs.settings import DevelopmentConfigurationError, LogLevel, Settings

REAL_VALUES = {
    "LCFS_DB_PASS": "db-pass-from-vault",
    "LCFS_REDIS_PASS": "redis-pass-from-vault",
    "LCFS_S3_ACCESS_KEY": "s3-access-from-vault",
    "LCFS_S3_SECRET_KEY": "s3-secret-from-vault",
    "LCFS_WELL_KNOWN_ENDPOINT": (
        "https://idp.example.test/auth/realms/standard/.well-known/openid-configuration"
    ),
}


@pytest.fixture
def clean_env(monkeypatch):
    """No LCFS_* or APP_ENVIRONMENT variables from the test runner."""
    for name in list(os.environ):
        if name.startswith("LCFS_") or name in (
            "APP_ENVIRONMENT",
            "KUBERNETES_SERVICE_HOST",
        ):
            monkeypatch.delenv(name)
    return monkeypatch


def build(**kwargs) -> Settings:
    return Settings(_env_file=None, **kwargs)


@pytest.mark.parametrize("environment", ["prod", "test", "staging", "PROD"])
def test_deployed_environment_refuses_development_defaults(clean_env, environment):
    with pytest.raises(DevelopmentConfigurationError) as exc_info:
        build(environment=environment)

    message = str(exc_info.value)
    for name in REAL_VALUES:
        assert name in message
    assert "development_only" not in message


@pytest.mark.parametrize("missing", sorted(REAL_VALUES))
def test_each_development_value_is_reported(clean_env, missing):
    for name, value in REAL_VALUES.items():
        if name != missing:
            clean_env.setenv(name, value)
    clean_env.setenv("APP_ENVIRONMENT", "prod")

    with pytest.raises(DevelopmentConfigurationError) as exc_info:
        build()

    assert str(exc_info.value).endswith(f"Set real values for: {missing}")


@pytest.mark.parametrize(
    "name,value",
    [
        ("LCFS_DB_PASS", "development_only"),
        ("LCFS_REDIS_PASS", ""),
        ("LCFS_S3_SECRET_KEY", "development_only"),
        ("LCFS_S3_ACCESS_KEY", "s3_access_key"),
        ("LCFS_WELL_KNOWN_ENDPOINT", "http://idp.example.test/.well-known/x"),
        # https with no host is not an identity provider either.
        ("LCFS_WELL_KNOWN_ENDPOINT", "https://"),
        ("LCFS_WELL_KNOWN_ENDPOINT", "https:///.well-known/openid-configuration"),
        ("LCFS_WELL_KNOWN_ENDPOINT", "https://:443/.well-known/x"),
        ("LCFS_WELL_KNOWN_ENDPOINT", "https://[::1/.well-known/x"),
        ("LCFS_WELL_KNOWN_ENDPOINT", "https://idp.example.test:not-a-port/x"),
        ("LCFS_WELL_KNOWN_ENDPOINT", "https://idp.example.test:99999/x"),
        ("LCFS_WELL_KNOWN_ENDPOINT", "idp.example.test/.well-known/x"),
    ],
)
def test_explicit_development_values_are_refused(clean_env, name, value):
    for env_name, env_value in REAL_VALUES.items():
        clean_env.setenv(env_name, env_value)
    clean_env.setenv(name, value)

    with pytest.raises(DevelopmentConfigurationError) as exc_info:
        build(environment="prod")

    assert name in str(exc_info.value)


def test_deployed_environment_starts_with_real_values(clean_env):
    for name, value in REAL_VALUES.items():
        clean_env.setenv(name, value)
    clean_env.setenv("APP_ENVIRONMENT", "prod")

    configured = build()

    assert configured.environment == "prod"
    assert configured.log_level == LogLevel.INFO


def test_development_identity_provider_is_allowed_when_set_explicitly(clean_env):
    """The development deployment names the development realm on purpose."""
    for name, value in REAL_VALUES.items():
        clean_env.setenv(name, value)
    clean_env.setenv(
        "LCFS_WELL_KNOWN_ENDPOINT",
        "https://dev.loginproxy.gov.bc.ca/auth/realms/standard/.well-known/openid-configuration",
    )

    assert build(environment="prod").environment == "prod"


def test_explicit_log_level_is_kept_in_deployed_environment(clean_env):
    for name, value in REAL_VALUES.items():
        clean_env.setenv(name, value)
    clean_env.setenv("LCFS_LOG_LEVEL", "DEBUG")

    assert build(environment="prod").log_level == LogLevel.DEBUG


@pytest.mark.parametrize("environment", ["dev", "pytest"])
def test_local_environments_run_on_development_defaults(clean_env, environment):
    configured = build(environment=environment)

    assert configured.db_pass == "development_only"
    assert configured.log_level == LogLevel.DEBUG


def test_deployed_preview_running_as_dev_is_checked(clean_env):
    """PR previews run as dev on OpenShift."""
    clean_env.setenv("KUBERNETES_SERVICE_HOST", "10.0.0.1")
    with pytest.raises(DevelopmentConfigurationError):
        build(environment="dev")

    for name, value in REAL_VALUES.items():
        clean_env.setenv(name, value)
    configured = build(environment="dev")

    assert configured.environment == "dev"
    assert configured.log_level == LogLevel.INFO


def test_validation_errors_do_not_echo_values(clean_env):
    clean_env.setenv("LCFS_DB_PASS", "db-pass-from-vault")
    clean_env.setenv("LCFS_DB_PORT", "not-a-port")

    with pytest.raises(ValidationError) as exc_info:
        build(environment="dev")

    message = str(exc_info.value)
    assert "db_port" in message
    # The rejected input itself: echoed unless hide_input_in_errors is set.
    assert "not-a-port" not in message
    assert "db-pass-from-vault" not in message
