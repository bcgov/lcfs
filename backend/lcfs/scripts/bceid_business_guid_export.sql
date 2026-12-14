-- Read-only export for lcfs.scripts.bceid_business_guid_backfill (#5526).
--
-- One row per user profile in each organization, or one row with empty user
-- columns for an organization that has no user profiles. Run it against the
-- environment being backfilled and keep the CSV outside the repository:
--
--   psql "<connection>" --csv -f backend/lcfs/scripts/bceid_business_guid_export.sql -o users.csv
--
-- captured_business_guid / captured_business_name are the latest values the
-- login token supplied for that user (recorded since #5525).

WITH captured AS (
    SELECT DISTINCT ON (lower(h.keycloak_user_id))
        lower(h.keycloak_user_id) AS keycloak_user_id,
        h.bceid_business_guid,
        h.bceid_business_name,
        h.create_date AS captured_at
    FROM user_login_history h
    WHERE h.is_login_successful
      AND h.bceid_business_guid IS NOT NULL
      AND h.keycloak_user_id ILIKE '%@bceidbusiness'
    ORDER BY lower(h.keycloak_user_id), h.create_date DESC, h.user_login_history_id DESC
),
last_login AS (
    SELECT lower(h.keycloak_user_id) AS keycloak_user_id,
           max(h.create_date) AS last_login_at
    FROM user_login_history h
    WHERE h.is_login_successful
      AND h.keycloak_user_id ILIKE '%@bceidbusiness'
    GROUP BY lower(h.keycloak_user_id)
)
SELECT
    o.organization_id,
    o.name AS organization_name,
    os.status AS organization_status,
    o.bceid_business_guid AS current_business_guid,
    up.user_profile_id,
    up.is_active,
    up.keycloak_user_id,
    c.bceid_business_guid AS captured_business_guid,
    c.bceid_business_name AS captured_business_name,
    c.captured_at,
    ll.last_login_at
FROM organization o
LEFT JOIN organization_status os
    ON os.organization_status_id = o.organization_status_id
LEFT JOIN user_profile up
    ON up.organization_id = o.organization_id
LEFT JOIN captured c
    ON c.keycloak_user_id = lower(up.keycloak_user_id)
LEFT JOIN last_login ll
    ON ll.keycloak_user_id = lower(up.keycloak_user_id)
ORDER BY o.organization_id, up.user_profile_id;
