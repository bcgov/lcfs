#!/usr/bin/env bash

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
export PYTHONPATH=$SCRIPT_DIR:$PYTHONPATH

echo '   __   _____________  ___  ___    __  ____               __  _         '
echo '  / /  / ___/ __/ __/ / _ \/ _ )  /  |/  (_)__ ________ _/ /_(_)__  ___ '
echo ' / /__/ /__/ _/_\ \  / // / _  | / /|_/ / / _ `/ __/ _ `/ __/ / _ \/ _ \'
echo '/____/\___/_/ /___/ /____/____/ /_/  /_/_/\_, /_/  \_,_/\__/_/\___/_//_/'
echo '                                         /___/                          '
echo -e

# Function to seed the database
seed_database() {
    echo "🌱  Seeding the database..."

    # Note: Calling seed_database will default to using 'dev' seeds for the development environment.
    if poetry run python "$SCRIPT_DIR/lcfs/db/seeders/seed_database.py" dev; then
        echo "✅  Database successfully seeded."
    else
        echo "❌  Seeding failed. Database retained for diagnosis." >&2
        return 1
    fi
}

# Function for generating new migrations
generate_migration() {
    if [ "$#" -ne 1 ]; then
        echo "Usage: $0 -g <Description of changes>"
        exit 1
    fi
    echo "🛠  Generating new migration: $1"
    if poetry run alembic revision --autogenerate -m "$1"; then
        echo "✅  New migration created."
    else
        echo "❌  Failed to create migration."
        exit 1
    fi
}

# Function for upgrading the database
upgrade_database() {
    local revision=${1:-head}
    echo "📈  Upgrading the database to revision: $revision"
    if poetry run alembic upgrade "$revision"; then
        echo "✅  Database upgraded to $revision."
    else
        echo "❌  Database upgrade failed."
        exit 1
    fi
}

# Function for resetting and seeding the database
reset_and_seed_database() {
    local database_name=$1
    echo "🔄  Recreating and seeding local development database: $database_name"
    poetry run python - "$database_name" <<'PY' || return 1
import asyncio
import os
import re
import sys

import asyncpg
from lcfs.settings import settings

name = sys.argv[1]
if (
    os.environ.get("APP_ENVIRONMENT") != "dev"
    or settings.environment != "dev"
    or settings.db_host not in {"localhost", "127.0.0.1", "::1", "db", "inventory-db"}
    or not re.fullmatch(r"lcfs_dev_[a-z0-9_]+", name)
    or len(name) > 63
    or name != settings.db_base
):
    sys.exit(
        "Reset refused: specify the matching disposable LCFS_DB_BASE (lcfs_dev_*), "
        "with APP_ENVIRONMENT=dev and a local database host."
    )


async def recreate():
    connection = await asyncpg.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_pass,
        database="postgres",
    )
    try:
        # Identifiers are restricted above; do not force-drop or disconnect clients.
        await connection.execute(f'DROP DATABASE IF EXISTS "{name}"')
        await connection.execute(f'CREATE DATABASE "{name}"')
    finally:
        await connection.close()


asyncio.run(recreate())
PY
    upgrade_database || return 1
    seed_database || return 1
    echo "✅  Database reset and seeded. Ready for fresh start. 🌱"
}

# Function for displaying help manual
display_help() {
    echo "Usage: $0 [option]"
    echo "Options:"
    echo "  -g <message>  Generate new migration with a description."
    echo "  -u [revision] Upgrade the database to a specific revision or to the latest ('head'). Optional argument."
    echo "  -d [revision] Unsupported: baseline migrations cannot be downgraded."
    echo "  -s <database> Recreate and seed the matching disposable local dev database (data is lost)."
    echo "  -h            Display this help manual."
}

# Installing dependencies using Poetry
echo "📚  Installing dependencies with Poetry..."
if poetry install; then
    echo "✅  Dependencies installed."
else
    echo "❌  Failed to install dependencies."
    exit 1
fi
echo "====================================================="

# Check if no arguments were provided
if [ $# -eq 0 ]; then
    display_help
    exit 0
fi

# Command line options
while getopts ":g:u::d::s:h" opt; do
    case $opt in
        g) generate_migration "$OPTARG" ;;
        u) upgrade_database "$OPTARG" ;;
        d) echo "❌  Downgrade is unsupported. Use -s <database> for a disposable local dev database." >&2; exit 1 ;;
        s) reset_and_seed_database "$OPTARG" || exit 1 ;;
        h) display_help; exit 0 ;;
        \?) echo "❌  Invalid option -$OPTARG" >&2; exit 1 ;;
        :) case $OPTARG in
                u) upgrade_database ;;
                *) echo "❌  Option -$OPTARG requires an argument." >&2; exit 1 ;;
           esac ;;
    esac
done
