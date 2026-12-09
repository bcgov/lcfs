"""The seeder picks its seed set from APP_ENVIRONMENT unless told otherwise."""

import pytest

from lcfs.db.seeders import seed_database as seed_module
from lcfs.db.seeders.seed_database import resolve_seed_environment


@pytest.mark.parametrize("env", ["dev", "test", "prod", "pytest"])
def test_explicit_environment_is_used(env):
    assert resolve_seed_environment(env) == env


def test_explicit_environment_is_normalised():
    assert resolve_seed_environment("  TEST ") == "test"


@pytest.mark.parametrize("env", ["dev", "test", "prod"])
def test_falls_back_to_settings_environment(monkeypatch, env):
    monkeypatch.setattr(seed_module.settings, "environment", env)
    assert resolve_seed_environment() == env
    assert resolve_seed_environment("") == env


def test_staging_is_no_longer_accepted():
    with pytest.raises(ValueError, match="Unknown environment: 'staging'"):
        resolve_seed_environment("staging")


def test_unknown_settings_environment_raises(monkeypatch):
    monkeypatch.setattr(seed_module.settings, "environment", "qa")
    with pytest.raises(ValueError, match="Unknown environment: 'qa'"):
        resolve_seed_environment()
