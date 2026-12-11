#!/usr/bin/env bash

# Enable strict error handling
set -e

# Wait for the database to be ready
./wait-for-it.sh $LCFS_DB_HOST:5432 --timeout=30

# Migrations, seeding and views. Set LCFS_RUN_PRESTART=false when a separate
# step (an init container or job) runs prestart.sh with the schema owner's
# credentials, so the application itself needs only data access.
if [ "${LCFS_RUN_PRESTART:-true}" = "false" ]; then
    echo "Skipping prestart.sh (LCFS_RUN_PRESTART=false)"
else
    ./lcfs/prestart.sh
fi

# Start the FastAPI application
poetry run python -m lcfs
