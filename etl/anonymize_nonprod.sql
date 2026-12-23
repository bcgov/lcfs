\set ON_ERROR_STOP on

-- Required psql variables:
--   target_env
--   salt_phrase
--   first_names_json
--   last_names_json
--   org_prefixes_json
--   org_focuses_json
--   org_suffixes_json
--   street_names_json
--   street_types_json
--   cities_json
--   execute_changes (on|off)

BEGIN;

CREATE TABLE IF NOT EXISTS anonymizer_original_values (
    table_name text NOT NULL,
    record_id integer NOT NULL,
    column_name text NOT NULL,
    original_value text,
    create_date timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (table_name, record_id, column_name)
);

DO $$
DECLARE
    v_db_name text := current_database();
BEGIN
    -- Extra safety check against obvious production DB naming.
    IF v_db_name ILIKE '%prod%' THEN
        RAISE EXCEPTION 'Refusing to run anonymizer on database "%" because name appears production-like.', v_db_name;
    END IF;
END
$$;

CREATE OR REPLACE FUNCTION pg_temp.mask_phone(seed integer, area text DEFAULT '250')
RETURNS text
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT area || '-' || substr(num, 1, 3) || '-' || substr(num, 4, 4)
    FROM (
        SELECT lpad((seed % 10000000)::text, 7, '0') AS num
    ) s;
$$;

CREATE OR REPLACE FUNCTION pg_temp.org_name_hash(
    original_name text,
    salt_phrase text,
    org_id integer
)
RETURNS text
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT substr(
        md5(lower(coalesce(original_name, '')) || ':' || coalesce(salt_phrase, '') || ':' || org_id::text),
        1,
        10
    );
$$;

CREATE OR REPLACE FUNCTION pg_temp.mask_audit_username(
    original_username text,
    salt_phrase text
)
RETURNS text
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT CASE
        WHEN original_username IS NULL THEN NULL
        WHEN upper(original_username) = 'ANONYMIZER'
          OR upper(original_username) LIKE 'ETL%'
          OR upper(original_username) LIKE 'SYSTEM%'
          OR upper(original_username) LIKE 'MIGRATION%'
          OR upper(original_username) LIKE 'SCHEDULER%'
          OR upper(original_username) LIKE 'AUTOMATION%'
          OR upper(original_username) LIKE 'BACKFILL%'
          OR upper(original_username) LIKE 'BATCH%'
          OR upper(original_username) LIKE 'SCRIPT%'
          OR upper(original_username) LIKE 'DATA_PATCH_%'
          OR upper(original_username) LIKE '%_ETL'
          OR lower(original_username) LIKE 'bceid-guid-%'
        THEN original_username
        ELSE 'MASKED_USER_' || substr(
            md5(lower(trim(original_username)) || ':' || coalesce(salt_phrase, '')),
            1,
            12
        )
    END;
$$;

INSERT INTO anonymizer_original_values (table_name, record_id, column_name, original_value)
SELECT 'organization', o.organization_id, v.col_name, v.col_value
FROM organization o
CROSS JOIN LATERAL (VALUES
    ('name', o.name),
    ('operating_name', o.operating_name),
    ('email', o.email),
    ('phone', o.phone),
    ('records_address', o.records_address),
    ('credit_market_contact_name', o.credit_market_contact_name),
    ('credit_market_contact_email', o.credit_market_contact_email),
    ('credit_market_contact_phone', o.credit_market_contact_phone)
) AS v(col_name, col_value)
ON CONFLICT (table_name, record_id, column_name) DO NOTHING;

INSERT INTO anonymizer_original_values (table_name, record_id, column_name, original_value)
SELECT 'organization_address', oa.organization_address_id, v.col_name, v.col_value
FROM organization_address oa
CROSS JOIN LATERAL (VALUES
    ('name', oa.name),
    ('street_address', oa.street_address),
    ('address_other', oa.address_other),
    ('city', oa.city),
    ('province_state', oa.province_state),
    ('country', oa.country),
    ('postalCode_zipCode', oa."postalCode_zipCode")
) AS v(col_name, col_value)
ON CONFLICT (table_name, record_id, column_name) DO NOTHING;

INSERT INTO anonymizer_original_values (table_name, record_id, column_name, original_value)
SELECT 'organization_attorney_address', oaa.organization_attorney_address_id, v.col_name, v.col_value
FROM organization_attorney_address oaa
CROSS JOIN LATERAL (VALUES
    ('name', oaa.name),
    ('street_address', oaa.street_address),
    ('address_other', oaa.address_other),
    ('city', oaa.city),
    ('province_state', oaa.province_state),
    ('country', oaa.country),
    ('postalCode_zipCode', oaa."postalCode_zipCode")
) AS v(col_name, col_value)
ON CONFLICT (table_name, record_id, column_name) DO NOTHING;

INSERT INTO anonymizer_original_values (table_name, record_id, column_name, original_value)
SELECT 'user_profile', up.user_profile_id, v.col_name, v.col_value
FROM user_profile up
CROSS JOIN LATERAL (VALUES
    ('keycloak_username', up.keycloak_username),
    ('keycloak_email', up.keycloak_email),
    ('email', up.email),
    ('phone', up.phone),
    ('mobile_phone', up.mobile_phone),
    ('first_name', up.first_name),
    ('last_name', up.last_name)
) AS v(col_name, col_value)
ON CONFLICT (table_name, record_id, column_name) DO NOTHING;

INSERT INTO anonymizer_original_values (table_name, record_id, column_name, original_value)
SELECT 'organization', o.organization_id, v.col_name, v.col_value
FROM organization o
CROSS JOIN LATERAL (VALUES
    ('contact_name', o.contact_name),
    ('bceid_business_name', o.bceid_business_name),
    ('bceid_business_guid', o.bceid_business_guid),
    ('representative_organization_name', o.representative_organization_name)
) AS v(col_name, col_value)
ON CONFLICT (table_name, record_id, column_name) DO NOTHING;

INSERT INTO anonymizer_original_values (table_name, record_id, column_name, original_value)
SELECT 'allocation_agreement', aa.allocation_agreement_id, 'transaction_partner', aa.transaction_partner
FROM allocation_agreement aa
ON CONFLICT (table_name, record_id, column_name) DO NOTHING;

INSERT INTO anonymizer_original_values (table_name, record_id, column_name, original_value)
SELECT 'notional_transfer', nt.notional_transfer_id, 'legal_name', nt.legal_name
FROM notional_transfer nt
ON CONFLICT (table_name, record_id, column_name) DO NOTHING;

INSERT INTO anonymizer_original_values (table_name, record_id, column_name, original_value)
SELECT 'charging_site', cs.charging_site_id, v.col_name, v.col_value
FROM charging_site cs
CROSS JOIN LATERAL (VALUES
    ('allocating_organization_name', cs.allocating_organization_name),
    ('site_name', cs.site_name),
    ('street_address', cs.street_address),
    ('city', cs.city),
    ('postal_code', cs.postal_code),
    ('latitude', cs.latitude::text),
    ('longitude', cs.longitude::text)
) AS v(col_name, col_value)
ON CONFLICT (table_name, record_id, column_name) DO NOTHING;

INSERT INTO anonymizer_original_values (table_name, record_id, column_name, original_value)
SELECT 'final_supply_equipment', fse.final_supply_equipment_id, v.col_name, v.col_value
FROM final_supply_equipment fse
CROSS JOIN LATERAL (VALUES
    ('organization_name', fse.organization_name),
    ('street_address', fse.street_address),
    ('city', fse.city),
    ('postal_code', fse.postal_code),
    ('latitude', fse.latitude::text),
    ('longitude', fse.longitude::text)
) AS v(col_name, col_value)
ON CONFLICT (table_name, record_id, column_name) DO NOTHING;

INSERT INTO anonymizer_original_values (table_name, record_id, column_name, original_value)
SELECT 'document', d.document_id, 'file_name', d.file_name
FROM document d
ON CONFLICT (table_name, record_id, column_name) DO NOTHING;

CREATE TEMP TABLE _dict_first_names AS
SELECT row_number() OVER ()::integer AS idx, value AS name
FROM jsonb_array_elements_text((:'first_names_json')::jsonb) AS t(value);

CREATE TEMP TABLE _dict_last_names AS
SELECT row_number() OVER ()::integer AS idx, value AS name
FROM jsonb_array_elements_text((:'last_names_json')::jsonb) AS t(value);

CREATE TEMP TABLE _dict_org_prefixes AS
SELECT row_number() OVER ()::integer AS idx, value AS name
FROM jsonb_array_elements_text((:'org_prefixes_json')::jsonb) AS t(value);

CREATE TEMP TABLE _dict_org_focuses AS
SELECT row_number() OVER ()::integer AS idx, value AS name
FROM jsonb_array_elements_text((:'org_focuses_json')::jsonb) AS t(value);

CREATE TEMP TABLE _dict_org_suffixes AS
SELECT row_number() OVER ()::integer AS idx, value AS name
FROM jsonb_array_elements_text((:'org_suffixes_json')::jsonb) AS t(value);

CREATE TEMP TABLE _dict_street_names AS
SELECT row_number() OVER ()::integer AS idx, value AS name
FROM jsonb_array_elements_text((:'street_names_json')::jsonb) AS t(value);

CREATE TEMP TABLE _dict_street_types AS
SELECT row_number() OVER ()::integer AS idx, value AS name
FROM jsonb_array_elements_text((:'street_types_json')::jsonb) AS t(value);

CREATE TEMP TABLE _dict_cities AS
SELECT row_number() OVER ()::integer AS idx, value AS name
FROM jsonb_array_elements_text((:'cities_json')::jsonb) AS t(value);

CREATE TEMP TABLE _dict_counts AS
SELECT 'first_names'::text AS dict_name, COUNT(*)::integer AS count FROM _dict_first_names
UNION ALL SELECT 'last_names', COUNT(*)::integer FROM _dict_last_names
UNION ALL SELECT 'org_prefixes', COUNT(*)::integer FROM _dict_org_prefixes
UNION ALL SELECT 'org_focuses', COUNT(*)::integer FROM _dict_org_focuses
UNION ALL SELECT 'org_suffixes', COUNT(*)::integer FROM _dict_org_suffixes
UNION ALL SELECT 'street_names', COUNT(*)::integer FROM _dict_street_names
UNION ALL SELECT 'street_types', COUNT(*)::integer FROM _dict_street_types
UNION ALL SELECT 'cities', COUNT(*)::integer FROM _dict_cities;

CREATE TEMP TABLE _original_org_names AS
SELECT organization_id, name AS original_name
FROM organization;

-- Organizations and organization-level contact information.
WITH org_dict AS (
    SELECT
        src.organization_id,
        op.name || ' ' || ofc.name || ' ' || os.name AS org_name,
        op2.name || ' ' || ofc2.name || ' ' || os2.name AS operating_name,
        fn.name || ' ' || ln.name AS contact_name,
        a.original_value AS original_name
    FROM organization src
    JOIN _dict_org_prefixes op
      ON op.idx = ((src.organization_id - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'org_prefixes')) + 1
    JOIN _dict_org_focuses ofc
      ON ofc.idx = (((src.organization_id * 3) - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'org_focuses')) + 1
    JOIN _dict_org_suffixes os
      ON os.idx = (((src.organization_id * 5) - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'org_suffixes')) + 1
    JOIN _dict_org_prefixes op2
      ON op2.idx = (((src.organization_id * 7) - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'org_prefixes')) + 1
    JOIN _dict_org_focuses ofc2
      ON ofc2.idx = (((src.organization_id * 11) - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'org_focuses')) + 1
    JOIN _dict_org_suffixes os2
      ON os2.idx = (((src.organization_id * 13) - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'org_suffixes')) + 1
    JOIN _dict_first_names fn
      ON fn.idx = (((src.organization_id * 17) - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'first_names')) + 1
    JOIN _dict_last_names ln
      ON ln.idx = (((src.organization_id * 19) - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'last_names')) + 1
    LEFT JOIN anonymizer_original_values a
      ON a.table_name = 'organization'
     AND a.column_name = 'name'
     AND a.record_id = src.organization_id
)
UPDATE organization o
SET
    name = CASE
        WHEN o.name IS NULL THEN NULL
        ELSE d.org_name || ' #' || pg_temp.org_name_hash(d.original_name, :'salt_phrase', o.organization_id)
    END,
    operating_name = CASE
        WHEN o.operating_name IS NULL THEN NULL
        ELSE d.operating_name
    END,
    email = CASE
        WHEN o.email IS NULL THEN NULL
        ELSE 'org' || o.organization_id::text || '@example.com'
    END,
    phone = CASE
        WHEN o.phone IS NULL THEN NULL
        ELSE pg_temp.mask_phone(o.organization_id, '250')
    END,
    records_address = CASE
        WHEN o.records_address IS NULL THEN NULL
        ELSE 'Records Address ' || lpad(o.organization_id::text, 4, '0')
    END,
    credit_market_contact_name = CASE
        WHEN o.credit_market_contact_name IS NULL THEN NULL
        ELSE d.contact_name
    END,
    credit_market_contact_email = CASE
        WHEN o.credit_market_contact_email IS NULL THEN NULL
        ELSE 'org-contact' || o.organization_id::text || '@example.com'
    END,
    credit_market_contact_phone = CASE
        WHEN o.credit_market_contact_phone IS NULL THEN NULL
        ELSE pg_temp.mask_phone(o.organization_id + 10000, '236')
    END,
    contact_name = CASE
        WHEN o.contact_name IS NULL THEN NULL
        ELSE d.contact_name
    END,
    bceid_business_name = CASE
        WHEN o.bceid_business_name IS NULL THEN NULL
        ELSE d.org_name || ' #' || pg_temp.org_name_hash(d.original_name, :'salt_phrase', o.organization_id)
    END,
    bceid_business_guid = NULL,
    representative_organization_name = CASE
        WHEN o.representative_organization_name IS NULL THEN NULL
        ELSE d.org_name || ' #' || pg_temp.org_name_hash(d.original_name, :'salt_phrase', o.organization_id)
    END,
    update_user = 'ANONYMIZER',
    update_date = now()
FROM org_dict d
WHERE d.organization_id = o.organization_id;

-- Organization addresses.
WITH oa_dict AS (
    SELECT
        src.organization_address_id,
        (100 + (src.organization_address_id % 900))::text || ' ' || sn.name || ' ' || st.name AS street_address,
        c.name AS city_name
    FROM organization_address src
    JOIN _dict_street_names sn
      ON sn.idx = ((src.organization_address_id - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'street_names')) + 1
    JOIN _dict_street_types st
      ON st.idx = (((src.organization_address_id * 3) - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'street_types')) + 1
    JOIN _dict_cities c
      ON c.idx = (((src.organization_address_id * 5) - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'cities')) + 1
)
UPDATE organization_address oa
SET
    name = CASE
        WHEN oa.name IS NULL THEN NULL
        ELSE 'Org Address ' || lpad(oa.organization_address_id::text, 4, '0')
    END,
    street_address = CASE
        WHEN oa.street_address IS NULL THEN NULL
        ELSE d.street_address
    END,
    address_other = CASE
        WHEN oa.address_other IS NULL THEN NULL
        ELSE 'Suite ' || (oa.organization_address_id % 100)::text
    END,
    city = CASE
        WHEN oa.city IS NULL THEN NULL
        ELSE d.city_name
    END,
    province_state = CASE
        WHEN oa.province_state IS NULL THEN NULL
        ELSE 'BC'
    END,
    country = CASE
        WHEN oa.country IS NULL THEN NULL
        ELSE 'Canada'
    END,
    "postalCode_zipCode" = CASE
        WHEN oa."postalCode_zipCode" IS NULL THEN NULL
        ELSE 'V0V 0V0'
    END,
    update_user = 'ANONYMIZER',
    update_date = now()
FROM oa_dict d
WHERE d.organization_address_id = oa.organization_address_id;

-- Organization attorney addresses.
WITH oaa_dict AS (
    SELECT
        src.organization_attorney_address_id,
        (200 + (src.organization_attorney_address_id % 800))::text || ' ' || sn.name || ' ' || st.name AS street_address,
        c.name AS city_name
    FROM organization_attorney_address src
    JOIN _dict_street_names sn
      ON sn.idx = ((src.organization_attorney_address_id - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'street_names')) + 1
    JOIN _dict_street_types st
      ON st.idx = (((src.organization_attorney_address_id * 7) - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'street_types')) + 1
    JOIN _dict_cities c
      ON c.idx = (((src.organization_attorney_address_id * 11) - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'cities')) + 1
)
UPDATE organization_attorney_address oaa
SET
    name = CASE
        WHEN oaa.name IS NULL THEN NULL
        ELSE 'Attorney Address ' || lpad(oaa.organization_attorney_address_id::text, 4, '0')
    END,
    street_address = CASE
        WHEN oaa.street_address IS NULL THEN NULL
        ELSE d.street_address
    END,
    address_other = CASE
        WHEN oaa.address_other IS NULL THEN NULL
        ELSE 'Unit ' || (oaa.organization_attorney_address_id % 100)::text
    END,
    city = CASE
        WHEN oaa.city IS NULL THEN NULL
        ELSE d.city_name
    END,
    province_state = CASE
        WHEN oaa.province_state IS NULL THEN NULL
        ELSE 'BC'
    END,
    country = CASE
        WHEN oaa.country IS NULL THEN NULL
        ELSE 'Canada'
    END,
    "postalCode_zipCode" = CASE
        WHEN oaa."postalCode_zipCode" IS NULL THEN NULL
        ELSE 'V0V 0V0'
    END,
    update_user = 'ANONYMIZER',
    update_date = now()
FROM oaa_dict d
WHERE d.organization_attorney_address_id = oaa.organization_attorney_address_id;

-- User identity and contact fields.
WITH up_dict AS (
    SELECT
        src.user_profile_id,
        fn.name AS first_name,
        ln.name AS last_name,
        regexp_replace(
            lower(fn.name || '.' || ln.name || '.' || lpad(src.user_profile_id::text, 4, '0')),
            '[^a-z0-9.]',
            '',
            'g'
        ) AS username_base
    FROM user_profile src
    JOIN _dict_first_names fn
      ON fn.idx = ((src.user_profile_id - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'first_names')) + 1
    JOIN _dict_last_names ln
      ON ln.idx = (((src.user_profile_id * 3) - 1) % (SELECT count FROM _dict_counts WHERE dict_name = 'last_names')) + 1
)
UPDATE user_profile up
SET
    keycloak_username = 'bceid.' || d.username_base,
    keycloak_email = CASE
        WHEN up.keycloak_email IS NULL THEN NULL
        ELSE d.username_base || '@example.com'
    END,
    email = CASE
        WHEN up.email IS NULL THEN NULL
        ELSE 'notify.' || d.username_base || '@example.com'
    END,
    phone = CASE
        WHEN up.phone IS NULL THEN NULL
        ELSE pg_temp.mask_phone(up.user_profile_id, '250')
    END,
    mobile_phone = CASE
        WHEN up.mobile_phone IS NULL THEN NULL
        ELSE pg_temp.mask_phone(up.user_profile_id + 50000, '236')
    END,
    first_name = CASE
        WHEN up.first_name IS NULL THEN NULL
        ELSE d.first_name
    END,
    last_name = CASE
        WHEN up.last_name IS NULL THEN NULL
        ELSE d.last_name
    END,
    update_user = 'ANONYMIZER',
    update_date = now()
FROM up_dict d
WHERE d.user_profile_id = up.user_profile_id;

-- Mask free text that can identify suppliers, staff, government staff or locations.
UPDATE internal_comment
SET comment = CASE WHEN comment IS NULL THEN NULL ELSE 'Comment removed for non-production use.' END,
    comment_search_text = CASE WHEN comment_search_text IS NULL THEN NULL ELSE 'Comment removed for non-production use.' END,
    comment_search_vector = CASE
        WHEN comment_search_vector IS NULL THEN NULL
        ELSE to_tsvector('english', 'Comment removed for non-production use.')
    END;

UPDATE transfer_comment
SET comment = CASE WHEN comment IS NULL THEN NULL ELSE 'Comment removed for non-production use.' END;

UPDATE admin_adjustment
SET gov_comment = CASE WHEN gov_comment IS NULL THEN NULL ELSE 'Comment removed for non-production use.' END;

UPDATE aggregator_issuance
SET gov_comment = CASE WHEN gov_comment IS NULL THEN NULL ELSE 'Comment removed for non-production use.' END;

UPDATE fuel_code
SET notes = CASE WHEN notes IS NULL THEN NULL ELSE 'Notes removed for non-production use.' END;

UPDATE final_supply_equipment
SET notes = CASE WHEN notes IS NULL THEN NULL ELSE 'Notes removed for non-production use.' END,
    organization_name = CASE
        WHEN organization_name IS NULL THEN NULL
        ELSE coalesce(
            (SELECT o.name FROM organization o
             JOIN _original_org_names orig ON orig.organization_id = o.organization_id
             WHERE lower(trim(orig.original_name)) = lower(trim(final_supply_equipment.organization_name))
             LIMIT 1),
            'Example Organization'
        )
    END,
    street_address = CASE WHEN street_address IS NULL THEN NULL ELSE '100 Example Street' END,
    city = CASE WHEN city IS NULL THEN NULL ELSE 'Victoria' END,
    postal_code = CASE WHEN postal_code IS NULL THEN NULL ELSE 'V8V 1A1' END,
    latitude = CASE WHEN latitude IS NULL THEN NULL ELSE 48.4284 END,
    longitude = CASE WHEN longitude IS NULL THEN NULL ELSE -123.3656 END;

UPDATE charging_site
SET notes = CASE WHEN notes IS NULL THEN NULL ELSE 'Notes removed for non-production use.' END,
    allocating_organization_name = CASE
        WHEN allocating_organization_name IS NULL THEN NULL
        ELSE coalesce(
            (SELECT o.name FROM organization o
             JOIN _original_org_names orig ON orig.organization_id = o.organization_id
             WHERE lower(trim(orig.original_name)) = lower(trim(charging_site.allocating_organization_name))
             LIMIT 1),
            'Example Organization'
        )
    END,
    site_name = CASE
        WHEN site_name IS NULL THEN NULL
        ELSE 'Example Charging Site ' || lpad(charging_site_id::text, 4, '0')
    END,
    street_address = CASE WHEN street_address IS NULL THEN NULL ELSE
        (100 + (charging_site_id % 900))::text || ' Example Street' END,
    city = CASE WHEN city IS NULL THEN NULL ELSE
        (ARRAY['Victoria','Vancouver','Kelowna','Nanaimo','Prince George'])[
            ((charging_site_id - 1) % 5) + 1
        ] END,
    postal_code = CASE WHEN postal_code IS NULL THEN NULL ELSE 'V0V 0V0' END,
    latitude = CASE WHEN latitude IS NULL THEN NULL ELSE
        48.0 + ((charging_site_id % 500)::numeric / 10000)::double precision END,
    longitude = CASE WHEN longitude IS NULL THEN NULL ELSE
        -123.0 - ((charging_site_id % 500)::numeric / 10000)::double precision END;

UPDATE charging_equipment
SET notes = CASE WHEN notes IS NULL THEN NULL ELSE 'Notes removed for non-production use.' END;

UPDATE compliance_report_charging_equipment
SET compliance_notes = CASE WHEN compliance_notes IS NULL THEN NULL ELSE 'Notes removed for non-production use.' END;

UPDATE penalty_log
SET notes = CASE WHEN notes IS NULL THEN NULL ELSE 'Notes removed for non-production use.' END;

UPDATE allocation_agreement aa
SET transaction_partner = coalesce(
        (SELECT o.name FROM organization o
         JOIN _original_org_names orig ON orig.organization_id = o.organization_id
         WHERE lower(trim(orig.original_name)) = lower(trim(aa.transaction_partner))
         LIMIT 1),
        'Example Partner'
    ),
    transaction_partner_email = CASE
        WHEN transaction_partner_email IS NULL THEN NULL
        ELSE 'partner.' || allocation_agreement_id || '@example.com'
    END,
    transaction_partner_phone = CASE
        WHEN transaction_partner_phone IS NULL THEN NULL
        ELSE pg_temp.mask_phone(allocation_agreement_id)
    END,
    postal_address = CASE
        WHEN postal_address IS NULL THEN NULL
        ELSE 'Example Partner Address'
    END;

UPDATE notional_transfer nt
SET legal_name = coalesce(
        (SELECT o.name FROM organization o
         JOIN _original_org_names orig ON orig.organization_id = o.organization_id
         WHERE lower(trim(orig.original_name)) = lower(trim(nt.legal_name))
         LIMIT 1),
        'Example Organization'
    );

UPDATE document
SET file_name = 'document-' || document_id ||
    coalesce((regexp_match(file_name, '\.[^.]+$'))[1], '');

-- Replace every human audit username while retaining explicit system markers.
CREATE TEMP TABLE _audit_original_usernames (
    username text PRIMARY KEY
);

DO $mask_audit_usernames$
DECLARE
    t record;
    r record;
BEGIN
    FOR t IN
        SELECT c.table_schema, c.table_name, c.column_name
        FROM information_schema.columns c
        JOIN information_schema.tables tb
          ON tb.table_schema = c.table_schema
         AND tb.table_name = c.table_name
         AND tb.table_type = 'BASE TABLE'
        WHERE c.table_schema = 'public'
          AND c.column_name IN ('create_user', 'update_user')
    LOOP
        FOR r IN EXECUTE format(
            'SELECT %I::text AS username FROM public.%I WHERE %I IS NOT NULL',
            t.column_name, t.table_name, t.column_name
        )
        LOOP
            BEGIN
                INSERT INTO _audit_original_usernames(username)
                VALUES (r.username)
                ON CONFLICT DO NOTHING;
            EXCEPTION WHEN null_value_not_allowed THEN
                NULL;
            END;
        END LOOP;
    END LOOP;

    FOR t IN
        SELECT c.table_schema, c.table_name
        FROM information_schema.columns c
        JOIN information_schema.tables tb
          ON tb.table_schema = c.table_schema
         AND tb.table_name = c.table_name
         AND tb.table_type = 'BASE TABLE'
        WHERE c.table_schema = 'public'
          AND c.column_name IN ('create_user', 'update_user')
        GROUP BY c.table_schema, c.table_name
    LOOP
        IF EXISTS (
            SELECT 1 FROM information_schema.columns c
            WHERE c.table_schema = t.table_schema
              AND c.table_name = t.table_name
              AND c.column_name = 'create_user'
        ) THEN
            EXECUTE format(
                'UPDATE public.%I SET create_user = pg_temp.mask_audit_username(create_user, %L)',
                t.table_name, :'salt_phrase'
            );
        END IF;
        IF EXISTS (
            SELECT 1 FROM information_schema.columns c
            WHERE c.table_schema = t.table_schema
              AND c.table_name = t.table_name
              AND c.column_name = 'update_user'
        ) THEN
            EXECUTE format(
                'UPDATE public.%I SET update_user = pg_temp.mask_audit_username(update_user, %L)',
                t.table_name, :'salt_phrase'
            );
        END IF;
    END LOOP;
END
$mask_audit_usernames$;

-- Fail the protected import if a covered field is not actually masked.
DO $verify_masks$
DECLARE
    t record;
    u record;
    found boolean;
BEGIN
    IF EXISTS (
        SELECT 1 FROM internal_comment
        WHERE comment IS NOT NULL
          AND comment <> 'Comment removed for non-production use.'
    ) OR EXISTS (
        SELECT 1 FROM transfer_comment
        WHERE comment IS NOT NULL
          AND comment <> 'Comment removed for non-production use.'
    ) OR EXISTS (
        SELECT 1 FROM admin_adjustment
        WHERE gov_comment IS NOT NULL
          AND gov_comment <> 'Comment removed for non-production use.'
    ) OR EXISTS (
        SELECT 1 FROM aggregator_issuance
        WHERE gov_comment IS NOT NULL
          AND gov_comment <> 'Comment removed for non-production use.'
    ) OR EXISTS (
        SELECT 1 FROM fuel_code
        WHERE notes IS NOT NULL
          AND notes <> 'Notes removed for non-production use.'
    ) OR EXISTS (
        SELECT 1 FROM final_supply_equipment
        WHERE notes IS NOT NULL
          AND notes <> 'Notes removed for non-production use.'
    ) OR EXISTS (
        SELECT 1 FROM charging_site
        WHERE notes IS NOT NULL
          AND notes <> 'Notes removed for non-production use.'
    ) OR EXISTS (
        SELECT 1 FROM charging_equipment
        WHERE notes IS NOT NULL
          AND notes <> 'Notes removed for non-production use.'
    ) OR EXISTS (
        SELECT 1 FROM compliance_report_charging_equipment
        WHERE compliance_notes IS NOT NULL
          AND compliance_notes <> 'Notes removed for non-production use.'
    ) OR EXISTS (
        SELECT 1 FROM penalty_log
        WHERE notes IS NOT NULL
          AND notes <> 'Notes removed for non-production use.'
    ) THEN
        RAISE EXCEPTION 'Protected import masking verification failed: free text remains.';
    END IF;

    IF EXISTS (
        SELECT 1 FROM internal_comment
        WHERE comment_search_text IS NOT NULL
          AND comment_search_text <> 'Comment removed for non-production use.'
    ) THEN
        RAISE EXCEPTION 'Protected import masking verification failed: comment search columns remain.';
    END IF;

    IF EXISTS (
        SELECT 1 FROM organization
        WHERE bceid_business_guid IS NOT NULL
    ) THEN
        RAISE EXCEPTION 'Protected import masking verification failed: organization BCeID fields remain.';
    END IF;

    IF EXISTS (
        SELECT 1 FROM organization o
        JOIN _original_org_names orig ON orig.organization_id = o.organization_id
        WHERE (o.contact_name IS NOT NULL AND o.contact_name = orig.original_name)
           OR (o.representative_organization_name IS NOT NULL
               AND o.representative_organization_name = orig.original_name)
    ) THEN
        RAISE EXCEPTION 'Protected import masking verification failed: organization identity fields remain.';
    END IF;

    IF EXISTS (
        SELECT 1 FROM allocation_agreement
        WHERE transaction_partner IS NOT NULL
          AND transaction_partner NOT LIKE 'Example %'
          AND transaction_partner IN (SELECT original_name FROM _original_org_names)
    ) OR EXISTS (
        SELECT 1 FROM notional_transfer
        WHERE legal_name IS NOT NULL
          AND legal_name NOT LIKE 'Example %'
          AND legal_name IN (SELECT original_name FROM _original_org_names)
    ) OR EXISTS (
        SELECT 1 FROM charging_site
        WHERE allocating_organization_name IS NOT NULL
          AND allocating_organization_name IN (SELECT original_name FROM _original_org_names)
    ) OR EXISTS (
        SELECT 1 FROM final_supply_equipment
        WHERE organization_name IS NOT NULL
          AND organization_name IN (SELECT original_name FROM _original_org_names)
    ) THEN
        RAISE EXCEPTION 'Protected import masking verification failed: partner or site organization names remain.';
    END IF;

    IF EXISTS (
        SELECT 1 FROM charging_site
        WHERE site_name NOT LIKE 'Example Charging Site %'
           OR street_address NOT LIKE '%Example Street'
           OR city NOT IN ('Victoria','Vancouver','Kelowna','Nanaimo','Prince George')
           OR postal_code <> 'V0V 0V0'
    ) OR EXISTS (
        SELECT 1 FROM final_supply_equipment
        WHERE street_address <> '100 Example Street'
           OR city <> 'Victoria'
           OR postal_code <> 'V8V 1A1'
           OR latitude <> 48.4284
           OR longitude <> -123.3656
    ) THEN
        RAISE EXCEPTION 'Protected import masking verification failed: site locations remain.';
    END IF;

    IF EXISTS (
        SELECT 1 FROM document
        WHERE file_name IS NOT NULL
          AND file_name NOT LIKE 'document-%'
    ) THEN
        RAISE EXCEPTION 'Protected import masking verification failed: document names remain.';
    END IF;

    FOR u IN SELECT username FROM _audit_original_usernames LOOP
        IF upper(u.username) = 'ANONYMIZER'
           OR upper(u.username) LIKE 'ETL%'
           OR upper(u.username) LIKE 'SYSTEM%'
           OR upper(u.username) LIKE 'MIGRATION%'
           OR upper(u.username) LIKE 'SCHEDULER%'
           OR upper(u.username) LIKE 'AUTOMATION%'
           OR upper(u.username) LIKE 'BACKFILL%'
           OR upper(u.username) LIKE 'BATCH%'
           OR upper(u.username) LIKE 'SCRIPT%'
           OR upper(u.username) LIKE 'DATA_PATCH_%'
           OR upper(u.username) LIKE '%_ETL'
           OR lower(u.username) LIKE 'bceid-guid-%'
        THEN
            CONTINUE;
        END IF;

        found := false;
        FOR t IN
            SELECT c.table_name, c.column_name
            FROM information_schema.columns c
            JOIN information_schema.tables tb
              ON tb.table_schema = c.table_schema
             AND tb.table_name = c.table_name
             AND tb.table_type = 'BASE TABLE'
            WHERE c.table_schema = 'public'
              AND c.column_name IN ('create_user', 'update_user')
        LOOP
            EXECUTE format(
                'SELECT EXISTS (SELECT 1 FROM public.%I WHERE %I = %L)',
                t.table_name, t.column_name, u.username
            ) INTO found;
            IF found THEN
                RAISE EXCEPTION
                    'Protected import masking verification failed: audit username remains: %',
                    u.username;
            END IF;
        END LOOP;
    END LOOP;
END
$verify_masks$;

-- Execution summary for logs.
SELECT
    (SELECT COUNT(*) FROM organization) AS organizations_processed,
    (SELECT COUNT(*) FROM organization_address) AS organization_addresses_processed,
    (SELECT COUNT(*) FROM organization_attorney_address) AS attorney_addresses_processed,
    (SELECT COUNT(*) FROM user_profile) AS users_processed,
    (SELECT COUNT(*) FROM anonymizer_original_values) AS backup_values_stored;

\if :execute_changes
COMMIT;
\else
ROLLBACK;
\echo 'Dry run complete. Changes were rolled back.'
\endif
