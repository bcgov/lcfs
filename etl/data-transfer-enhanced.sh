#!/bin/bash
set -e

# Enhanced PostgreSQL data transfer script with verification and reliability features
# Imports reuse valid dumps from today (UTC), resume interrupted downloads, and
# delete dump files on completion, failure, or interruption.
# Protected PROD imports omit unsupported sensitive data, discard originals,
# and reset the local public schema if sanitization does not finish.
#
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Expected parameters:
# $1 = 'tfrs' or 'lcfs' (application)
# $2 = 'test', 'prod', 'dev', or custom pod name (environment/pod)
# $3 = 'import' or 'export' (direction of data transfer)
# $4 = local container name or id
# $5 = (optional) table name to dump (e.g., compliance_report_history)
# Optional: --allow-un-anonymized-prod to explicitly permit a production transfer
# Optional: --include-audit-logs to include audit-log data in imports (excluded by default)
#
# Example commands:
# . data-transfer-enhanced.sh lcfs dev export 398cd4661173 compliance_report_history
# ./data-transfer-enhanced.sh lcfs lcfs-postgres-dev-3898-postgresql-0 export 74244337664e
# . data-transfer-enhanced.sh tfrs prod import 398cd4661173
# ./data-transfer-enhanced.sh lcfs prod import 20c56d49dd44
# ./data-transfer-enhanced.sh lcfs prod import 20c56d49dd44 --allow-un-anonymized-prod

if [ "$#" -lt 4 ] || [ "$#" -gt 7 ]; then
    echo "Passed $# parameters. Expected 4 to 7."
    echo "Usage: $0 <application> <environment_or_pod> <direction> <local_container> [<table>] [--allow-un-anonymized-prod] [--include-audit-logs]"
    echo "Where:"
    echo "  <application> is 'tfrs' or 'lcfs'"
    echo "  <environment_or_pod> is 'test', 'prod', 'dev', or a specific pod name"
    echo "  <direction> is 'import' or 'export'"
    echo "  <local_container> is the name or id of your local Docker container"
    echo "  <table> (optional) is the table name to dump (e.g., compliance_report_history)"
    echo "  --allow-un-anonymized-prod (optional) explicitly permits a production data transfer"
    echo "  --include-audit-logs (optional) includes audit-log data in imports"
    exit 1
fi

application=$1
env_or_pod=$2
direction=$3
local_container=$4

# Optional parameter: table name
table=""
allow_un_anonymized_prod=false
include_audit_logs=false
for arg in "${@:5}"; do
    case "$arg" in
        --allow-un-anonymized-prod)
            allow_un_anonymized_prod=true
            ;;
        --include-audit-logs)
            include_audit_logs=true
            ;;
        --*)
            echo "Unknown option: $arg"
            exit 1
            ;;
        *)
            if [ -n "$table" ]; then
                echo "Unexpected argument: $arg"
                exit 1
            fi
            table="$arg"
            ;;
    esac
done

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored messages
print_status() {
    echo -e "${GREEN}** $1${NC}"
}

print_error() {
    echo -e "${RED}ERROR: $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}WARNING: $1${NC}"
}

# Validate direction
if [ "$direction" != "import" ] && [ "$direction" != "export" ]; then
    print_error "Invalid direction. Use 'import' or 'export'."
    exit 1
fi

# Check if the operation is supported
if [ "$application" = "tfrs" ] && [ "$direction" = "export" ]; then
    print_error "Export operation is not supported for the TFRS application."
    exit 1
fi

# Check if this is a custom pod name (contains hyphens and doesn't match standard env names)
if [[ "$env_or_pod" =~ ^[a-zA-Z0-9\-]+$ ]] && [[ "$env_or_pod" != "test" ]] && [[ "$env_or_pod" != "prod" ]] && [[ "$env_or_pod" != "dev" ]]; then
    # Custom pod name provided
    custom_pod_name="pod/$env_or_pod"
    
    # Determine project from current context or pod name
    if [[ "${env_or_pod,,}" == *"prod"* ]]; then
        env="prod"
    elif [[ "${env_or_pod,,}" == *"dev"* ]]; then
        env="dev"
    else
        env="test"
    fi
else
    # Standard environment name
    env="$env_or_pod"
    custom_pod_name=""
fi

should_anonymize_prod=false
un_anonymized_prod_transfer=false
local_db_password=""
if [[ "$env" == "prod" ]] && [[ "$direction" == "import" ]]; then
    if [[ "$allow_un_anonymized_prod" == "true" ]]; then
        un_anonymized_prod_transfer=true
    elif [[ "$application" == "lcfs" ]]; then
        should_anonymize_prod=true
    else
        print_error "Automatic production anonymization is only supported for LCFS."
        print_error "Re-run with --allow-un-anonymized-prod only if an un-anonymized TFRS copy is approved."
        exit 1
    fi
fi

if [[ "$should_anonymize_prod" == "true" ]]; then
    if [[ -n "$table" ]]; then
        print_error "Anonymized production imports require a full database restore."
        exit 1
    fi
    if [[ "$include_audit_logs" == "true" ]]; then
        print_error "--include-audit-logs requires --allow-un-anonymized-prod for production imports."
        exit 1
    fi
    if [[ ! -f "$SCRIPT_DIR/anonymize-nonprod.sh" ]] || \
       [[ ! -f "$SCRIPT_DIR/anonymize_nonprod.sql" ]] || \
       [[ ! -f "$SCRIPT_DIR/anonymizer_dictionary.json" ]]; then
        print_error "The LCFS anonymizer or its required files are missing."
        exit 1
    fi
    if ! command -v python3 >/dev/null 2>&1; then
        print_error "python3 is required to anonymize a production import."
        exit 1
    fi

    local_db_password="${LCFS_DB_PASSWORD:-${LCFS_DB_PASS:-}}"
    if [[ -z "$local_db_password" ]]; then
        local_db_password="$(docker exec "$local_container" sh -c \
            'printf "%s" "${POSTGRES_PASSWORD:-${POSTGRES_POSTGRES_PASSWORD:-}}"' 2>/dev/null || true)"
    fi
    if [[ -z "$local_db_password" ]]; then
        print_error "Could not determine the local database password required by the anonymizer."
        print_error "Set LCFS_DB_PASSWORD or LCFS_DB_PASS and retry."
        exit 1
    fi
fi

timestamp="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
printf '[LCFS data transfer audit] timestamp=%s application=%s source=%s direction=%s local_container=%s un_anonymized_override=%s\n' \
    "$timestamp" "$application" "$env" "$direction" "$local_container" "$un_anonymized_prod_transfer"

if [[ "$un_anonymized_prod_transfer" == "true" ]]; then
    print_warning "UN-ANONYMIZED PRODUCTION DATA TRANSFER APPROVED"
    print_warning "The resulting dump may contain production data and may remain on this workstation."
fi

# Check if you are logged in to OpenShift
print_status "Checking Openshift creds"
oc whoami
echo "logged in"
echo

# Set project, app label, database name, and credentials
case $application in
    "tfrs")
        project_name="0ab226-$env"
        if [ "$env" = "prod" ]; then
            app_label="tfrs-crunchy-prod-tfrs"
        else
            app_label="tfrs-spilo"
        fi
        db_name="tfrs"
        remote_db_user="postgres"
        local_db_user="tfrs"
        ;;
    "lcfs")
        project_name="d2bd59-$env"
        app_label="lcfs-crunchy-$env-lcfs"
        db_name="lcfs"
        if [ "$env" = "prod" ]; then
            remote_db_user="postgres"
            local_db_user="lcfs"
        else
            remote_db_user="postgres"
            local_db_user="lcfs"
        fi
        ;;
    *)
        print_error "Invalid application. Use 'tfrs' or 'lcfs'."
        exit 1
        ;;
esac

print_status "Setting project $project_name"
oc project $project_name
echo

get_database_container() {
    local pod=$1
    local containers container
    containers=$(oc get "$pod" -n "$project_name" -o jsonpath='{.spec.containers[*].name}') || return 1
    for container in $containers; do
        if oc exec -n "$project_name" "${pod#pod/}" -c "$container" -- \
            sh -c 'command -v pg_dump >/dev/null && command -v pg_restore >/dev/null && command -v psql >/dev/null'; then
            printf '%s\n' "$container"
            return 0
        fi
    done
    print_error "No PostgreSQL container found in $pod" >&2
    return 1
}

remote_exec() {
    oc exec -n "$project_name" "${pod_name#pod/}" -c "$remote_container" -- "$@"
}

# Function to get the leader pod for Crunchy Data PostgreSQL clusters
get_leader_pod() {
    local project=$1
    local app_label=$2

    # Get all pods with the given app label
    pods=$(oc get pods -n $project -o name | grep "$app_label")

    # Loop through pods to find the leader (using remote_db_user)
    for pod in $pods; do
        # Strip 'pod/' prefix for oc exec
        pod_clean="${pod#pod/}"
        container=$(get_database_container "$pod") || continue
        print_status "Checking if $pod_clean is the leader..." >&2
        is_leader=$(oc exec -n "$project" "$pod_clean" -c "$container" -- \
            psql -U "$remote_db_user" -d "$db_name" -tAc 'SELECT pg_is_in_recovery();') || continue
        if [ "$is_leader" = "f" ]; then
            echo $pod
            return
        fi
    done

    print_error "No leader pod found" >&2
    return 1
}

# Get the appropriate pod
if [ -n "$custom_pod_name" ]; then
    pod_name="$custom_pod_name"
    print_status "Using custom pod: $pod_name"
    
    # Verify the custom pod exists and is accessible
    if ! oc get "$pod_name" -n "$project_name" >/dev/null; then
        print_error "Custom pod $pod_name not found or not accessible"
        exit 1
    fi
    remote_container=$(get_database_container "$pod_name")
    
    # Auto-detect database credentials for custom pods
    print_status "Auto-detecting database credentials..."
    pod_env=$(remote_exec env | grep -E "POSTGRES_USER|POSTGRES_PASSWORD|POSTGRES_DATABASE|POSTGRES_POSTGRES_PASSWORD" || true)

    # Check for postgres superuser password first (POSTGRES_POSTGRES_PASSWORD)
    if echo "$pod_env" | grep -q "POSTGRES_POSTGRES_PASSWORD="; then
        detected_password=$(echo "$pod_env" | grep "POSTGRES_POSTGRES_PASSWORD=" | cut -d'=' -f2 || echo "")
        detected_database=$(echo "$pod_env" | grep "POSTGRES_DATABASE=" | cut -d'=' -f2 || echo "$db_name")

        if [ -n "$detected_password" ]; then
            remote_db_user="postgres"
            remote_db_password="$detected_password"
            db_name="$detected_database"
            print_status "Detected credentials - User: $remote_db_user, Database: $db_name, Password: [HIDDEN]"
        fi
    elif echo "$pod_env" | grep -q "POSTGRES_PASSWORD="; then
        # Fallback to regular POSTGRES_PASSWORD if postgres-specific one not found
        detected_password=$(echo "$pod_env" | grep "POSTGRES_PASSWORD=" | cut -d'=' -f2 || echo "")
        detected_database=$(echo "$pod_env" | grep "POSTGRES_DATABASE=" | cut -d'=' -f2 || echo "$db_name")

        if [ -n "$detected_password" ]; then
            remote_db_user="postgres"
            remote_db_password="$detected_password"
            db_name="$detected_database"
            print_status "Detected credentials - User: $remote_db_user, Database: $db_name, Password: [HIDDEN]"
        fi
    fi
else
    pod_name=$(get_leader_pod $project_name $app_label)
    if [ -z "$pod_name" ]; then
        print_error "No leader pod identified."
        exit 1
    fi
    print_status "Leader pod identified: $pod_name"
    remote_container=$(get_database_container "$pod_name")
fi
print_status "Using PostgreSQL container: $remote_container"
if [[ "$should_anonymize_prod" == "true" ]] && \
   [[ "$db_name" == "postgres" || "$db_name" == "template0" || "$db_name" == "template1" ]]; then
    print_error "Refusing a protected import into a PostgreSQL maintenance database."
    exit 1
fi

# Set up table option for pg_dump if a table name is provided.
table_option=""
file_suffix="$db_name"
if [ -n "$table" ]; then
    table_option="-t $table"
    file_suffix="${db_name}_${table}"
fi
if [[ "$direction" == "import" ]]; then
    if [[ "$include_audit_logs" == "true" ]]; then
        file_suffix="${file_suffix}_with_audit_logs"
        print_warning "Audit-log data will be included in this import."
    else
        file_suffix="${file_suffix}_without_audit_logs"
        print_status "Audit-log data excluded (table schemas retained). Use --include-audit-logs to include it."
    fi
    if [[ "$should_anonymize_prod" == "true" ]]; then
        file_suffix="${file_suffix}_sanitized_v5"
        print_status "Excluding application records, login history and audit data; masking contacts after restore."
    fi
fi

cleanup_import_dumps() {
    local status=$?
    trap - EXIT INT TERM
    if [[ "${production_restore_pending:-false}" == "true" ]]; then
        print_error "Protected production import did not finish; resetting the local public schema."
        if ! docker exec "$local_container" psql -X -U "$local_db_user" \
            -d "$db_name" -v ON_ERROR_STOP=1 --single-transaction \
            -c 'DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public; GRANT USAGE ON SCHEMA public TO PUBLIC;'; then
            print_error "CRITICAL: Could not reset the public schema in local database $db_name in $local_container. It may contain production data."
        fi
        if ((status == 0)); then status=1; fi
    fi
    if [[ -n "${anonymizer_work_dir:-}" ]]; then
        if ! rm -f -- "$anonymizer_work_dir/anonymize_nonprod.sql" \
            "$anonymizer_work_dir/psql" || ! rmdir -- "$anonymizer_work_dir"; then
            print_error "Could not clean up temporary anonymizer files."
            status=1
        fi
    fi
    print_status "Cleaning up import dump files..."
    if ! rm -f -- "${file_suffix}.tar"; then
        print_error "Could not delete the workstation dump: ${file_suffix}.tar"
        status=1
    fi
    if [[ "$local_dump_copied" == "true" ]] && \
       ! docker exec "$local_container" rm -f -- "/tmp/${file_suffix}.tar" \
           "/tmp/${file_suffix}.tar.restore.list" "/tmp/${file_suffix}.tar.restore.list.all" /tmp/restore_log.txt; then
        print_error "Could not delete the dump in local container $local_container."
        status=1
    fi
    if ! remote_exec rm -f -- "/tmp/${file_suffix}.tar" "/tmp/${file_suffix}.tar.partial"; then
        print_error "Could not delete remote dump files in $pod_name. Remove them when connectivity is restored."
        status=1
    fi
    return "$status"
}

if [[ "$direction" == "import" ]]; then
    local_dump_copied=false
    production_restore_pending=false
    anonymizer_work_dir=""
    trap 'cleanup_import_dumps; exit $?' EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
fi

# Function to verify tar file integrity
verify_tar_file() {
    local tar_file=$1
    local expected_min_size=${2:-1000000}  # Default 1MB minimum
    
    if [ ! -f "$tar_file" ]; then
        print_error "Tar file $tar_file does not exist"
        return 1
    fi
    
    local file_size=$(stat -f%z "$tar_file" 2>/dev/null || stat -c%s "$tar_file" 2>/dev/null)
    
    if [ "$file_size" -lt "$expected_min_size" ]; then
        print_warning "Tar file seems too small: $file_size bytes"
        return 1
    fi
    
    # Check if tar file is valid
    if ! tar -tf "$tar_file" >/dev/null 2>&1; then
        print_error "Tar file is corrupted or invalid"
        return 1
    fi
    
    print_status "Tar file verified: $file_size bytes"
    return 0
}

stream_with_progress() (
    local output_file=$1
    local expected_bytes=$2
    shift 2
    local started_at=$SECONDS
    local bytes elapsed transfer_pid status
    local initial_bytes
    local expected_display="unknown"
    if [[ "$expected_bytes" =~ ^[0-9]+$ ]] && ((expected_bytes > 0)); then
        expected_display=$(numfmt --to=iec-i --suffix=B "$expected_bytes" 2>/dev/null || echo "$expected_bytes bytes")
    else
        expected_bytes=0
    fi

    render_progress() {
        local label=$1
        local received_display percentage="N/A"
        bytes=$(stat -c%s "$output_file" 2>/dev/null || stat -f%z "$output_file")
        elapsed=$((SECONDS - started_at))
        received_display=$(numfmt --to=iec-i --suffix=B "$bytes" 2>/dev/null || echo "$bytes bytes")
        if ((expected_bytes > 0)); then
            percentage="$((bytes * 100 / expected_bytes))%"
        fi
        printf '\r\033[KTransfer %s: %s / %s (%s) | %ss elapsed | %s bytes/s average' \
            "$label" "$received_display" "$expected_display" "$percentage" \
            "$elapsed" "$(((bytes - initial_bytes) / (elapsed > 0 ? elapsed : 1)))" >&2
    }

    touch "$output_file" || return 1
    initial_bytes=$(stat -c%s "$output_file" 2>/dev/null || stat -f%z "$output_file") || return 1
    "$@" >> "$output_file" &
    transfer_pid=$!
    trap 'kill "$transfer_pid" 2>/dev/null || true; wait "$transfer_pid" 2>/dev/null || true' EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM

    while kill -0 "$transfer_pid" 2>/dev/null; do
        render_progress "progress"
        sleep 2
    done

    if wait "$transfer_pid"; then
        status=0
    else
        status=$?
    fi
    trap - EXIT INT TERM
    render_progress "finished"
    printf ' | exit status %s\n' "$status" >&2
    return "$status"
)

run_with_activity() (
    local label=$1
    shift
    local started_at=$SECONDS
    local command_pid status

    "$@" &
    command_pid=$!
    trap 'kill "$command_pid" 2>/dev/null || true; wait "$command_pid" 2>/dev/null || true; printf "\n" >&2' EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM

    while kill -0 "$command_pid" 2>/dev/null; do
        printf '\r\033[K%s running | %ss elapsed' "$label" "$((SECONDS - started_at))" >&2
        sleep 2
    done
    if wait "$command_pid"; then
        status=0
    else
        status=$?
    fi
    trap - EXIT INT TERM
    if ((status == 0)); then
        printf '\r\033[K%s completed | %ss elapsed\n' "$label" "$((SECONDS - started_at))" >&2
    else
        printf '\r\033[K%s failed | %ss elapsed | exit status %s\n' \
            "$label" "$((SECONDS - started_at))" "$status" >&2
    fi
    return "$status"
)

anonymize_import() {
    anonymizer_work_dir=$(mktemp -d) || return 1
    python3 - "$SCRIPT_DIR/anonymize_nonprod.sql" "$anonymizer_work_dir/anonymize_nonprod.sql" <<'PY'
import pathlib
import re
import sys

sql = pathlib.Path(sys.argv[1]).read_text()
if sql.count("BEGIN;") != 1 or sql.count("COMMIT;") != 1:
    raise SystemExit("Unexpected anonymizer transaction structure; refusing to retain originals.")
# This import is irreversible: mask existing rows without copying their originals.
sql, creates = re.subn(
    r"CREATE TABLE IF NOT EXISTS anonymizer_original_values \(.*?\n\);\n",
    "", sql, flags=re.S,
)
sql, backups = re.subn(
    r"INSERT INTO anonymizer_original_values .*?DO NOTHING;\n",
    "", sql, flags=re.S,
)
sql, joins = re.subn(
    r"    LEFT JOIN anonymizer_original_values a\n.*?AND a.record_id = src.organization_id\n",
    "", sql, flags=re.S,
)
if creates != 1 or backups < 4 or joins != 1:
    raise SystemExit("Unexpected anonymizer backup structure; refusing to copy originals.")
sql = sql.replace("a.original_value AS original_name", "src.name AS original_name")
sql = sql.replace("(SELECT COUNT(*) FROM anonymizer_original_values) AS backup_values_stored",
                  "0 AS backup_values_stored")
if "anonymizer_original_values" in sql:
    raise SystemExit("Unexpected remaining originals backup reference.")

snapshots = """
-- Keep report snapshots and all IDs; use the already-masked linked organization.
UPDATE compliance_report_organization_snapshot s
SET name = CASE WHEN s.name IS NULL THEN NULL
                ELSE coalesce(o.name, 'Example Organization ' || s.organization_snapshot_id) END,
    operating_name = CASE WHEN s.operating_name IS NULL THEN NULL
                          ELSE coalesce(o.operating_name, 'Example Operating Name') END,
    email = CASE WHEN s.email IS NULL THEN NULL
                 ELSE coalesce(o.email, 'snapshot' || s.organization_snapshot_id || '@example.com') END,
    phone = CASE WHEN s.phone IS NULL THEN NULL
                 ELSE coalesce(o.phone, pg_temp.mask_phone(s.organization_snapshot_id)) END,
    contact_name = CASE WHEN s.contact_name IS NULL THEN NULL
                        ELSE coalesce(o.credit_market_contact_name, 'Example Contact') END,
    head_office_address = CASE WHEN s.head_office_address IS NULL THEN NULL
                               ELSE 'Example Head Office Address' END,
    service_address = CASE WHEN s.service_address IS NULL THEN NULL
                           ELSE 'Example Service Address' END,
    records_address = CASE WHEN s.records_address IS NULL THEN NULL
                           ELSE coalesce(o.records_address, 'Example Records Address') END,
    latitude = NULL,
    longitude = NULL,
    create_user = 'ANONYMIZER',
    update_user = 'ANONYMIZER',
    update_date = now()
FROM compliance_report_organization_snapshot original
LEFT JOIN compliance_report r ON r.compliance_report_id = original.compliance_report_id
LEFT JOIN organization o ON o.organization_id = r.organization_id
WHERE s.organization_snapshot_id = original.organization_snapshot_id;
"""

contacts = """
-- Fuel codes and the compliance schedules that reference them are kept, so
-- mask the personal contact fields they carry.
UPDATE fuel_code
SET contact_name = CASE WHEN contact_name IS NULL THEN NULL ELSE 'Example Contact' END,
    contact_email = CASE WHEN contact_email IS NULL THEN NULL
                         ELSE 'fuel.code.' || fuel_code_id || '@example.com' END
WHERE contact_name IS NOT NULL OR contact_email IS NOT NULL;

UPDATE fuel_code_history h
SET fuel_code_snapshot = (
    SELECT json_object_agg(
        e.key,
        CASE
            WHEN e.value::text = 'null' THEN e.value
            WHEN e.key IN ('contact_name', 'contactName') THEN to_json('Example Contact'::text)
            WHEN e.key IN ('contact_email', 'contactEmail')
                THEN to_json('fuel.code.' || h.fuel_code_id || '@example.com')
            ELSE e.value
        END
    )
    FROM json_each(h.fuel_code_snapshot) e
)
WHERE json_typeof(h.fuel_code_snapshot) = 'object';

UPDATE fuel_production_facility
SET contact_name = CASE WHEN contact_name IS NULL THEN NULL ELSE 'Example Contact' END,
    contact_email = CASE WHEN contact_email IS NULL THEN NULL
                         ELSE 'facility.' || fuel_production_facility_id || '@example.com' END
WHERE contact_name IS NOT NULL OR contact_email IS NOT NULL;

UPDATE allocation_agreement
SET transaction_partner_email = CASE WHEN transaction_partner_email IS NULL THEN NULL
        ELSE 'partner.' || allocation_agreement_id || '@example.com' END,
    transaction_partner_phone = CASE WHEN transaction_partner_phone IS NULL THEN NULL
        ELSE pg_temp.mask_phone(allocation_agreement_id) END,
    postal_address = CASE WHEN postal_address IS NULL THEN NULL
        ELSE 'Example Partner Address' END
WHERE transaction_partner_email IS NOT NULL
   OR transaction_partner_phone IS NOT NULL
   OR postal_address IS NOT NULL;

-- History rows store the acting user's name; use the masked profile name.
DO $mask_history$
DECLARE
    t record;
BEGIN
    FOR t IN
        SELECT c.table_name
        FROM information_schema.columns c
        JOIN information_schema.columns u
          ON u.table_schema = c.table_schema
         AND u.table_name = c.table_name
         AND u.column_name = 'user_profile_id'
        JOIN information_schema.tables tb
          ON tb.table_schema = c.table_schema
         AND tb.table_name = c.table_name
         AND tb.table_type = 'BASE TABLE'
        WHERE c.table_schema = 'public' AND c.column_name = 'display_name'
    LOOP
        EXECUTE format(
            'UPDATE public.%I h
             SET display_name = coalesce(
                 nullif(concat_ws('' '', up.first_name, up.last_name), ''''),
                 ''Example User'')
             FROM public.user_profile up
             WHERE up.user_profile_id = h.user_profile_id
               AND h.display_name IS NOT NULL',
            t.table_name);
        EXECUTE format(
            'UPDATE public.%I SET display_name = ''Example User''
             WHERE display_name IS NOT NULL AND user_profile_id IS NULL',
            t.table_name);
    END LOOP;
END
$mask_history$;

-- The dump leaves materialized views unpopulated; rebuild them from the
-- masked tables. Retry views that depend on another view.
DO $refresh_views$
DECLARE
    pending text[];
    view_name text;
    refreshed boolean;
BEGIN
    SELECT coalesce(array_agg(format('%I.%I', schemaname, matviewname)), '{}')
    INTO pending
    FROM pg_matviews
    WHERE schemaname = 'public';
    WHILE cardinality(pending) > 0 LOOP
        refreshed := false;
        FOREACH view_name IN ARRAY pending LOOP
            BEGIN
                EXECUTE 'REFRESH MATERIALIZED VIEW ' || view_name;
                pending := array_remove(pending, view_name);
                refreshed := true;
            EXCEPTION WHEN object_not_in_prerequisite_state THEN
                NULL;
            END;
        END LOOP;
        IF NOT refreshed THEN
            RAISE EXCEPTION 'Could not refresh materialized views: %', pending;
        END IF;
    END LOOP;
END
$refresh_views$;
"""
sql = sql.replace("BEGIN;", "BEGIN;\nSET LOCAL session_replication_role = replica;", 1)
sql = sql.replace("COMMIT;", snapshots + contacts + "\nCOMMIT;", 1)
pathlib.Path(sys.argv[2]).write_text(sql)
PY
    if [[ $? -ne 0 ]]; then return 1; fi

    # Pin SQL execution to the imported container, even when host psql is installed.
    cat > "$anonymizer_work_dir/psql" <<'SH'
#!/bin/bash
set -e
args=()
while (($#)); do
    if [[ "$1" == "-f" || "$1" == "-h" || "$1" == "-p" ]]; then
        shift 2
    else
        args+=("$1")
        shift
    fi
done
docker exec -i -e PGPASSWORD "$LCFS_ANONYMIZER_CONTAINER" \
    psql -h localhost -p 5432 "${args[@]}" < "$LCFS_ANONYMIZER_SQL_FILE"
SH
    chmod +x "$anonymizer_work_dir/psql" || return 1
    LCFS_ANONYMIZER_CONTAINER="$local_container" LCFS_DB_PASSWORD="$local_db_password" \
        LCFS_ANONYMIZER_SQL_FILE="$anonymizer_work_dir/anonymize_nonprod.sql" \
        PATH="$anonymizer_work_dir:$PATH" \
        run_with_activity "Anonymization" bash "$SCRIPT_DIR/anonymize-nonprod.sh" \
            --env local --host "${LCFS_DB_HOST:-localhost}" --port "${LCFS_DB_PORT:-5432}" \
            --db-container "$local_container" --db-name "$db_name" --db-user "$local_db_user"
}

# Function to perform database dump with retry logic
dump_with_retry() {
    local max_retries=3
    local dump_file="${file_suffix}.tar"
    local remote_file="/tmp/${file_suffix}.tar"
    local cache_state remote_size remote_checksum local_size local_checksum attempt
    local -a checksum_command
    if command -v sha256sum >/dev/null 2>&1; then
        checksum_command=(sha256sum)
    elif command -v shasum >/dev/null 2>&1; then
        checksum_command=(shasum -a 256)
    else
        print_error "sha256sum or shasum is required to verify downloaded dumps."
        return 1
    fi

    cache_state=$(remote_exec bash -c '
        set -e
        file=$1
        if [[ ! -s "$file" ]]; then
            echo missing
        elif [[ "$(date -u -r "$file" +%F)" != "$(date -u +%F)" ]]; then
            echo stale
        elif pg_restore --list "$file" >/dev/null && tar -tf "$file" >/dev/null; then
            echo reusable
        else
            echo invalid
        fi
    ' bash "$remote_file") || {
        print_error "Could not check the existing remote dump. No new dump was started."
        return 1
    }

    if [[ "$cache_state" == "reusable" ]]; then
        print_status "Reusing today's remote dump: $remote_file (UTC date)"
    else
        print_status "Remote dump is $cache_state; generating a new dump."
        if ! remote_exec bash -c '
            set -e
            file=$1
            options=()
            if [[ -n "$4" ]]; then options=(-t "$4"); fi
            if [[ "$5" != "true" ]]; then
                options+=(--exclude-table-data="*.audit_log*" --exclude-table-data="*.credit_market_audit_log*")
            fi
            if [[ "$6" == "true" ]]; then
                # Omit the application records themselves; the FK walk below
                # also omits their history, comments, documents and children.
                # Status and type lookups stay, and so do fuel codes and the
                # compliance schedules that reference them: the anonymizer
                # masks their contact fields after the restore.
                excluded_tables=$(psql -X -U "$2" -d "$3" -v ON_ERROR_STOP=1 -Atc "
                    WITH RECURSIVE excluded(oid) AS (
                        SELECT c.oid
                        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                        WHERE n.nspname = \$\$public\$\$
                          AND (c.relkind = \$\$r\$\$ AND c.relname = ANY(ARRAY[
                              \$\$user_login_history\$\$, \$\$anonymizer_original_values\$\$,
                              \$\$ci_application\$\$, \$\$pathway\$\$,
                              \$\$initiative_agreement\$\$, \$\$initiative_agreement_change_order\$\$,
                              \$\$designated_action\$\$, \$\$evidence_requirement\$\$,
                              \$\$evidence_submission\$\$, \$\$da_eoc_submission\$\$,
                              \$\$lcjfip_application\$\$, \$\$generated_document\$\$
                          ]) OR c.relname LIKE ANY(ARRAY[
                              \$\$audit_log%\$\$, \$\$credit_market_audit_log%\$\$
                          ]) OR c.relkind = \$\$m\$\$)
                        UNION
                        SELECT fk.conrelid FROM pg_constraint fk
                        JOIN excluded parent ON parent.oid = fk.confrelid
                        WHERE fk.contype = \$\$f\$\$
                    )
                    SELECT format(\$\$%I.%I\$\$, n.nspname, c.relname)
                    FROM excluded e JOIN pg_class c ON c.oid = e.oid
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    ORDER BY 1;
                ")
                if [[ -z "$excluded_tables" ]]; then
                    echo "No sensitive-table exclusions resolved; refusing production dump." >&2
                    exit 1
                fi
                while IFS= read -r excluded; do
                    options+=("--exclude-table-data=$excluded")
                done <<< "$excluded_tables"
                options+=(--exclude-table="*.anonymizer_original_values")
            fi
            pg_dump -U "$2" "${options[@]}" -F t --no-privileges --no-owner -c -d "$3" > "${file}.partial"
            pg_restore --list "${file}.partial" >/dev/null
            tar -tf "${file}.partial" >/dev/null
            mv -- "${file}.partial" "$file"
        ' bash "$remote_file" "$remote_db_user" "$db_name" "$table" "$include_audit_logs" "$should_anonymize_prod"; then
            print_error "Remote dump generation failed; no download was started."
            return 1
        fi
    fi

    remote_size=$(remote_exec stat -c%s "$remote_file") || return 1
    remote_checksum=$(remote_exec sha256sum "$remote_file") || return 1
    remote_checksum=${remote_checksum%% *}
    if [[ ! "$remote_size" =~ ^[0-9]+$ ]] || ((remote_size == 0)) || \
       [[ ! "$remote_checksum" =~ ^[[:xdigit:]]{64}$ ]]; then
        print_error "Invalid remote dump size or checksum."
        return 1
    fi
    print_status "Remote file size: $(numfmt --to=iec-i --suffix=B "$remote_size" 2>/dev/null || echo "$remote_size bytes")"

    : > "$dump_file" || return 1

    for ((attempt=1; attempt<=max_retries; attempt++)); do
        if ((attempt > 1)); then
            sleep 2
        fi
        touch "$dump_file"
        local_size=$(stat -c%s "$dump_file" 2>/dev/null || stat -f%z "$dump_file") || return 1
        if ((local_size > remote_size)); then
            print_warning "Local dump is larger than the remote file; restarting the download."
            : > "$dump_file"
            local_size=0
        fi
        print_status "Download attempt $attempt of $max_retries (resuming at byte $local_size)"
        if ((local_size < remote_size)); then
            if ! stream_with_progress "$dump_file" "$remote_size" \
                oc exec -n "$project_name" "${pod_name#pod/}" -c "$remote_container" -- \
                    tail -c "+$((local_size + 1))" "$remote_file"; then
                print_warning "Download interrupted; keeping the partial file for retry."
                continue
            fi
        fi

        local_size=$(stat -c%s "$dump_file" 2>/dev/null || stat -f%z "$dump_file") || return 1
        if ((local_size != remote_size)); then
            print_warning "Downloaded $local_size of $remote_size bytes; retrying the existing remote dump."
            continue
        fi
        local_checksum=$("${checksum_command[@]}" "$dump_file") || return 1
        local_checksum=${local_checksum%% *}
        if [[ "$local_checksum" == "$remote_checksum" ]] && verify_tar_file "$dump_file" "$remote_size"; then
            print_status "Download successful!"
            return 0
        fi
        print_warning "Download checksum/archive verification failed; downloading the same remote dump again."
        : > "$dump_file"
    done

    print_error "Download failed after $max_retries attempts. Dump files will be cleaned up."
    return 1
}

# Function to verify restoration success
verify_restoration() {
    local container=$1
    local user=$2
    local database=$3
    
    print_status "Verifying database restoration..."
    
    # Count tables
    local table_count=$(docker exec $container psql -U $user -d $database -tAc "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE'")
    print_status "Tables restored: $table_count"
    
    # Count total rows across major tables
    local total_rows=$(docker exec $container psql -U $user -d $database -tAc "
        SELECT SUM(n_live_tup) 
        FROM pg_stat_user_tables 
        WHERE schemaname = 'public'
    " 2>/dev/null || echo "0")
    
    print_status "Total rows across all tables: $(numfmt --to=si $total_rows 2>/dev/null || echo "$total_rows")"
    
    # Check for specific important tables
    for important_table in compliance_report organization user_profile; do
        if docker exec $container psql -U $user -d $database -tAc "SELECT 1 FROM information_schema.tables WHERE table_name = '$important_table'" | grep -q 1; then
            local row_count=$(docker exec $container psql -U $user -d $database -tAc "SELECT COUNT(*) FROM $important_table")
            print_status "Table $important_table: $row_count rows"
        fi
    done
}

if [ "$direction" = "import" ]; then
    print_status "Starting database import process..."
    
    # Perform dump with retry logic
    if ! dump_with_retry; then
        exit 1
    fi
    
    print_status "Copying .tar to local database container $local_container"
    local_dump_copied=true
    docker cp ${file_suffix}.tar $local_container:/tmp/${file_suffix}.tar
    
    print_status "Starting database restoration (this may take several minutes)..."
    if [[ "$should_anonymize_prod" == "true" ]]; then
        print_warning "Any protected restore or anonymization failure resets the public schema in local database $db_name in $local_container; the database itself is preserved."
        production_restore_pending=true
    else
        print_warning "You may see some errors during restoration - this is normal when importing into an existing database"
    fi

    # A protected restore must not proceed after partial/failed SQL execution.
    if [[ "$should_anonymize_prod" == "true" ]]; then
        if ! run_with_activity "Database restoration" docker exec "$local_container" \
            bash -e -o pipefail -c '
                restore_list="${3}.restore.list"
                pg_restore --list "$3" > "${restore_list}.all"
                pgaudit_available=$(psql -X -U "$1" -d "$2" -v ON_ERROR_STOP=1 -Atc \
                    "SELECT EXISTS (SELECT 1 FROM pg_available_extensions WHERE name = \$\$pgaudit\$\$)")
                if [[ "$pgaudit_available" == "f" ]]; then
                    echo "WARNING: pgaudit is unavailable locally; skipping its extension and comment."
                    awk '"'"'
                        / EXTENSION - pgaudit[[:space:]]*$/ || / COMMENT - EXTENSION pgaudit[[:space:]]*$/ {
                            print ";" $0
                            next
                        }
                        { print }
                    '"'"' "${restore_list}.all" > "$restore_list"
                elif [[ "$pgaudit_available" == "t" ]]; then
                    cp "${restore_list}.all" "$restore_list"
                else
                    echo "ERROR: Could not determine local pgaudit availability." >&2
                    exit 1
                fi
                pg_restore -U "$1" --dbname="$2" --no-owner --clean --if-exists \
                    --use-list="$restore_list" --exit-on-error --verbose "$3" 2>&1 | tee /tmp/restore_log.txt
            ' bash "$local_db_user" "$db_name" "/tmp/${file_suffix}.tar"; then
            print_error "Protected restore failed; the local public schema will be reset."
            exit 1
        fi
    else
        run_with_activity "Database restoration" docker exec $local_container bash -c "
        pg_restore -U $local_db_user --dbname=$db_name --no-owner --clean --if-exists --verbose /tmp/${file_suffix}.tar 2>&1 | 
        tee /tmp/restore_log.txt | 
        grep -E '(ERROR|WARNING|restored|processing|creating)' || true
    " || true
    fi
    
    # Check for critical errors
    if docker exec $local_container grep -q "ERROR:  could not access file" /tmp/restore_log.txt 2>/dev/null; then
        print_error "Critical errors detected during restoration"
    fi

    if [[ "$should_anonymize_prod" == "true" ]]; then
        print_status "Anonymizing the production import in the local database..."
        if ! anonymize_import; then
            print_error "Anonymization failed; the local public schema will be reset."
            exit 1
        fi
    fi
    
    # Verify restoration
    verify_restoration $local_container $local_db_user $db_name
    production_restore_pending=false
    
    cleanup_import_dumps
    
elif [ "$direction" = "export" ]; then
    print_status "Starting database export process..."
    
    # Show export details and ask for confirmation
    echo
    echo "=========================================="
    echo "EXPORT CONFIRMATION"
    echo "=========================================="
    echo "Source (Local):"
    echo "  Container: $local_container"
    echo "  Database: $db_name"
    echo "  User: $local_db_user"
    if [ -n "$table" ]; then
        echo "  Table: $table"
    else
        echo "  Scope: Full database"
    fi
    echo
    echo "Destination (OpenShift):"
    echo "  Project: $project_name"
    echo "  Pod: $pod_name"
    echo "  Database: $db_name"
    echo "  User: $remote_db_user"
    echo
    print_warning "This will OVERWRITE the destination database!"
    echo
    read -p "Do you want to proceed with this export? (yes/no): " confirm
    
    if [[ "$confirm" != "yes" ]] && [[ "$confirm" != "y" ]] && [[ "$confirm" != "Y" ]]; then
        print_status "Export cancelled by user"
        exit 0
    fi
    
    print_status "Export confirmed. Proceeding..."
    echo
    
    print_status "Creating pg_dump on local container (using local user $local_db_user)"
    docker exec $local_container bash -c "pg_dump -U $local_db_user $table_option -F t --no-privileges --no-owner -c -d $db_name > /tmp/${file_suffix}.tar"
    
    print_status "Copying .tar file from local container"
    docker cp $local_container:/tmp/${file_suffix}.tar ./
    
    # Verify the exported file
    if ! verify_tar_file "${file_suffix}.tar"; then
        print_error "Export verification failed"
        exit 1
    fi
    
    print_status "Preparing .tar file for OpenShift pod"
    mkdir -p tmp_transfer
    mv ${file_suffix}.tar tmp_transfer/
    
    print_status "Uploading .tar file to OpenShift pod"
    # First create the directory on the pod
    oc exec $pod_name -- mkdir -p /tmp/tmp_transfer
    
    # Upload the file
    oc cp ./tmp_transfer/${file_suffix}.tar ${pod_name#pod/}:/tmp/tmp_transfer/${file_suffix}.tar
    
    print_status "Restoring database on OpenShift pod (using remote user $remote_db_user)"
    # Use password if detected
    if [ -n "$remote_db_password" ]; then
        print_status "Using detected password for authentication"
        oc exec ${pod_name#pod/} -- bash -c "PGPASSWORD='$remote_db_password' pg_restore -h localhost -p 5432 -U '$remote_db_user' --dbname='$db_name' --no-owner --clean --if-exists --verbose '/tmp/tmp_transfer/${file_suffix}.tar'" || true
    else
        oc exec ${pod_name#pod/} -- pg_restore -U "$remote_db_user" --dbname="$db_name" --no-owner --clean --if-exists --verbose "/tmp/tmp_transfer/${file_suffix}.tar" || true
    fi
    
    print_status "Cleaning up temporary files on OpenShift pod"
    oc exec ${pod_name#pod/} -- bash -c "rm -rf /tmp/tmp_transfer"
    
    print_status "Cleaning up dump file from local container"
    docker exec $local_container bash -c "rm -f /tmp/${file_suffix}.tar" || true
    
    print_status "Cleaning up local temporary directory"
    rm -rf tmp_transfer
fi

print_status "Data transfer completed successfully!"
print_status "Summary:"
print_status "  Application: $application"
print_status "  Environment: $env"
print_status "  Direction: $direction"
print_status "  Database: $db_name"
if [ -n "$table" ]; then
    print_status "  Table: $table"
fi

# Provide helpful next steps
if [ "$direction" = "import" ]; then
    echo
    print_status "Next steps:"
    echo "1. Connect to your database: docker exec -it $local_container psql -U $local_db_user -d $db_name"
    echo "2. Verify your data: \\dt (list tables), SELECT COUNT(*) FROM <table_name>;"
    echo "3. Check for any missing data or errors in the restoration"
fi