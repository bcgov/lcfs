# Keep this minor-version tag aligned with .python-version.
# Base stage for common setup
FROM python:3.13-slim-trixie as base

RUN apt-get update && apt-get install -y \
  gcc \
  libpango-1.0-0 \
  libpangocairo-1.0-0 \
  libcairo2 \
  libgdk-pixbuf-2.0-0 \
  tzdata \
  && rm -rf /var/lib/apt/lists/*

RUN pip install poetry==2.5.1

# Configuring poetry
RUN poetry config virtualenvs.create false

# Copying requirements of a project
COPY pyproject.toml poetry.lock .python-version /app/
WORKDIR /app

# Catch version drift even when building outside CI.
RUN python -c 'import pathlib, sys; expected = pathlib.Path(".python-version").read_text().strip(); actual = ".".join(map(str, sys.version_info[:2])); assert actual == expected, f"Python {actual} does not match .python-version ({expected})"'

# Installing requirements
RUN poetry install --only main --no-root

# Removing gcc
RUN apt-get purge -y \
  gcc \
  && rm -rf /var/lib/apt/lists/*

# Copying the actual application, wait-for-it script, and prestart script
COPY . /app/

# Note: We mount the local directory using docker-compose so ensure these scripts also have execute permissions
# by running the following command on your host machine from the root of this project:
# chmod +x ./backend/wait-for-it.sh ./backend/lcfs/prestart.sh ./backend/lcfs/start.sh ./backend/lcfs/start-reload.sh

# Make all startup scripts executable
RUN chmod +x /app/wait-for-it.sh /app/lcfs/prestart.sh /app/lcfs/start.sh

# Fail the build if the time zone data predates BC's permanent UTC-7 (IANA tzdb 2026b)
RUN poetry run python -m lcfs.scripts.check_tzdata

CMD /bin/bash /app/lcfs/start.sh

# Production stage
FROM base as prod
# Set the APP_ENVIRONMENT variable to 'production'
ENV APP_ENVIRONMENT=prod

# Immutable server/client toolchain for migration evidence (also used by the verifier).
FROM postgres:17.12-trixie@sha256:1b1eb5b6a5814539681da4115da7c68dba070af277f94e0a771b05d3b2ff4b3a as inventory-postgres

FROM base as migration-tools
ENV APP_ENVIRONMENT=dev
RUN poetry install
RUN apt-get update && apt-get install -y --no-install-recommends \
  libpq5=17.12-0+deb13u1 \
  libzstd1=1.5.7+dfsg-1+deb13u1 \
  liblz4-1=1.10.0-4 \
  && rm -rf /var/lib/apt/lists/*
COPY --from=inventory-postgres /usr/lib/postgresql/17/bin/pg_dump /usr/local/bin/pg_dump
CMD ["python", "-m", "lcfs.db.migrations.inventory", "--help"]

# Development stage
FROM base as dev
# Set the APP_ENVIRONMENT variable to 'development'
ENV APP_ENVIRONMENT=dev
# Install additional dependencies for development
RUN poetry install
