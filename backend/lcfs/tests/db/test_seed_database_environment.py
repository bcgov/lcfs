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


@pytest.mark.anyio
@pytest.mark.parametrize("env", ["test", "prod"])
async def test_test_and_prod_load_no_fixture_data(monkeypatch, env):
    """Test and prod run only the (empty) prod seed, never dev or fixture data."""
    calls = []

    async def record(name):
        calls.append(name)

    monkeypatch.setattr(seed_module, "seed_prod", lambda s: record("prod"))
    monkeypatch.setattr(seed_module, "seed_dev", lambda s: record("dev"))
    monkeypatch.setattr(seed_module, "seed_pytest", lambda s: record("pytest"))

    class FakeSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        def begin(self):
            return self

        async def commit(self):
            pass

        async def rollback(self):
            pass

    monkeypatch.setattr(seed_module, "create_async_engine", lambda *a, **k: None)
    monkeypatch.setattr(seed_module, "sessionmaker", lambda **k: FakeSession)

    await seed_module.seed_database(env)

    assert calls == ["prod"]
