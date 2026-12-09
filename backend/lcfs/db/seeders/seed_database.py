import sys
import asyncio
import structlog

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from lcfs.db.seeders.dev_seeder import seed_dev
from lcfs.db.seeders.prod_seeder import seed_prod
from lcfs.db.seeders.staging_seeder import seed_staging
from lcfs.db.seeders.pytest_seeder import seed_pytest
from lcfs.settings import settings

logger = structlog.get_logger(__name__)

SEED_ENVIRONMENTS = ("dev", "test", "prod", "pytest")


def resolve_seed_environment(environment: str | None = None) -> str:
    """
    Pick the seed set to run.

    An explicit value wins (pytest passes "pytest"). Otherwise follow
    APP_ENVIRONMENT, which settings maps onto ``settings.environment``.
    """
    resolved = (environment or settings.environment or "").strip().lower()
    if resolved not in SEED_ENVIRONMENTS:
        raise ValueError(
            f"Unknown environment: {resolved!r}. "
            f"Expected one of: {', '.join(SEED_ENVIRONMENTS)}"
        )
    return resolved


async def seed_database(environment: str | None = None):
    environment = resolve_seed_environment(environment)
    engine = create_async_engine(str(settings.db_url), poolclass=NullPool)
    AsyncSessionLocal = sessionmaker(bind=engine, class_=AsyncSession)

    async with AsyncSessionLocal() as session:
        async with session.begin():
            try:
                logger.info("Database seeding started.", environment=environment)

                if environment == "dev":
                    await seed_dev(session)
                    if settings.local_keycloak_enabled:
                        # Keep local identity fixtures out of the normal dev
                        # seeder unless the local Keycloak Compose override is
                        # explicitly enabled.
                        from lcfs.db.seeders.dev.local_keycloak_user_seeder import (
                            seed_local_keycloak_users,
                        )

                        await seed_local_keycloak_users(session)
                elif environment == "test":
                    # The test seed set still lives in staging_seeder.py and
                    # the seeders/staging/ package (dev_seeder reuses it).
                    await seed_staging(session)
                elif environment == "prod":
                    await seed_prod(session)
                elif environment == "pytest":
                    await seed_pytest(session)

                # commit all seeders
                await session.commit()

            except Exception as e:
                context = {
                    "function": "seed_database",
                }
                logger.error(
                    "An error occurred during seeding",
                    error=str(e),
                    exc_info=e,
                    **context,
                )
                await session.rollback()  # Ensure to rollback in case of an error
                raise


if __name__ == "__main__":
    # No argument: follow APP_ENVIRONMENT (settings.environment, default "dev").
    env = sys.argv[1] if len(sys.argv) > 1 else None
    asyncio.run(seed_database(env))
