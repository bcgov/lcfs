--
-- PostgreSQL database dump
--

\restrict b5rwBVLnt4opeZ6FIS7CayQavZvTqvZwr5qV5uoWMTbg7KMoBq9hxRLaUKOnOtO

-- Dumped from database version 17.12 (Debian 17.12-1.pgdg13+1)
-- Dumped by pg_dump version 17.12 (Debian 17.12-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: uuid-ossp; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA public;


--
-- Name: EXTENSION "uuid-ossp"; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION "uuid-ossp" IS 'generate universally unique identifiers (UUIDs)';


--
-- Name: actiontypeenum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.actiontypeenum AS ENUM (
    'CREATE',
    'UPDATE',
    'DELETE'
);


ALTER TYPE public.actiontypeenum OWNER TO lcfs;

--
-- Name: admin_adjustment_type_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.admin_adjustment_type_enum AS ENUM (
    'Draft',
    'Recommended',
    'Approved',
    'Deleted'
);


ALTER TYPE public.admin_adjustment_type_enum OWNER TO lcfs;

--
-- Name: audience_scope; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.audience_scope AS ENUM (
    'Director',
    'Analyst',
    'Compliance Manager'
);


ALTER TYPE public.audience_scope OWNER TO lcfs;

--
-- Name: channel_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.channel_enum AS ENUM (
    'EMAIL',
    'IN_APP'
);


ALTER TYPE public.channel_enum OWNER TO lcfs;

--
-- Name: comment_visibility; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.comment_visibility AS ENUM (
    'Internal',
    'Public'
);


ALTER TYPE public.comment_visibility OWNER TO lcfs;

--
-- Name: compliancereportstatusenum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.compliancereportstatusenum AS ENUM (
    'Draft',
    'Submitted',
    'Recommended_by_analyst',
    'Recommended_by_manager',
    'Assessed',
    'Reassessed',
    'Rejected',
    'Not_recommended_by_analyst',
    'Not_recommended_by_manager',
    'Analyst_adjustment',
    'Supplemental_requested',
    'Exempted'
);


ALTER TYPE public.compliancereportstatusenum OWNER TO lcfs;

--
-- Name: contravention_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.contravention_enum AS ENUM (
    'Single contravention',
    'Continuous contravention'
);


ALTER TYPE public.contravention_enum OWNER TO lcfs;

--
-- Name: document_scan_status_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.document_scan_status_enum AS ENUM (
    'legacy',
    'clean',
    'pending_approval',
    'approved',
    'rejected'
);


ALTER TYPE public.document_scan_status_enum OWNER TO lcfs;

--
-- Name: fuel_category_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.fuel_category_enum AS ENUM (
    'Gasoline',
    'Diesel',
    'Jet fuel'
);


ALTER TYPE public.fuel_category_enum OWNER TO lcfs;

--
-- Name: fuel_code_status_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.fuel_code_status_enum AS ENUM (
    'Draft',
    'Approved',
    'Deleted',
    'Recommended'
);


ALTER TYPE public.fuel_code_status_enum OWNER TO lcfs;

--
-- Name: initiative_agreement_type_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.initiative_agreement_type_enum AS ENUM (
    'Draft',
    'Recommended',
    'Approved',
    'Deleted'
);


ALTER TYPE public.initiative_agreement_type_enum OWNER TO lcfs;

--
-- Name: lcjfip_incentive_type_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.lcjfip_incentive_type_enum AS ENUM (
    'Cash',
    'Credit'
);


ALTER TYPE public.lcjfip_incentive_type_enum OWNER TO lcfs;

--
-- Name: notification_type_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.notification_type_enum AS ENUM (
    'Alert',
    'Outage',
    'Deadline',
    'General'
);


ALTER TYPE public.notification_type_enum OWNER TO lcfs;

--
-- Name: org_status_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.org_status_enum AS ENUM (
    'Unregistered',
    'Registered',
    'Suspended',
    'Canceled'
);


ALTER TYPE public.org_status_enum OWNER TO lcfs;

--
-- Name: ports_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.ports_enum AS ENUM (
    'Single port',
    'Dual port'
);


ALTER TYPE public.ports_enum OWNER TO lcfs;

--
-- Name: quantityunitsenum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.quantityunitsenum AS ENUM (
    'Litres',
    'Kilograms',
    'Kilowatt_hour',
    'Cubic_metres',
    'Gigajoules'
);


ALTER TYPE public.quantityunitsenum OWNER TO lcfs;

--
-- Name: quarter; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.quarter AS ENUM (
    'Q1',
    'Q2',
    'Q3',
    'Q4'
);


ALTER TYPE public.quarter OWNER TO lcfs;

--
-- Name: receivedortransferredenum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.receivedortransferredenum AS ENUM (
    'Received',
    'Transferred'
);


ALTER TYPE public.receivedortransferredenum OWNER TO lcfs;

--
-- Name: reportingfrequency; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.reportingfrequency AS ENUM (
    'ANNUAL',
    'QUARTERLY'
);


ALTER TYPE public.reportingfrequency OWNER TO lcfs;

--
-- Name: role_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.role_enum AS ENUM (
    'GOVERNMENT',
    'ADMINISTRATOR',
    'ANALYST',
    'COMPLIANCE_MANAGER',
    'DIRECTOR',
    'SUPPLIER',
    'MANAGE_USERS',
    'TRANSFER',
    'COMPLIANCE_REPORTING',
    'SIGNING_AUTHORITY',
    'READ_ONLY',
    'CI_APPLICANT',
    'IA_PROPONENT',
    'SYSTEM_ADMIN',
    'IA_ANALYST',
    'IA_MANAGER',
    'IA_SIGNER',
    'LCJFIP_APPLICANT',
    'LCJFIP_ADMINISTRATOR'
);


ALTER TYPE public.role_enum OWNER TO lcfs;

--
-- Name: supplementalinitiatortype; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.supplementalinitiatortype AS ENUM (
    'SUPPLIER_SUPPLEMENTAL',
    'GOVERNMENT_REASSESSMENT',
    'GOVERNMENT_INITIATED'
);


ALTER TYPE public.supplementalinitiatortype OWNER TO lcfs;

--
-- Name: transaction_action_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.transaction_action_enum AS ENUM (
    'Adjustment',
    'Reserved',
    'Released'
);


ALTER TYPE public.transaction_action_enum OWNER TO lcfs;

--
-- Name: transfer_comment_source_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.transfer_comment_source_enum AS ENUM (
    'FROM_ORG',
    'TO_ORG',
    'GOVERNMENT'
);


ALTER TYPE public.transfer_comment_source_enum OWNER TO lcfs;

--
-- Name: transfer_recommendation_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.transfer_recommendation_enum AS ENUM (
    'Record',
    'Refuse'
);


ALTER TYPE public.transfer_recommendation_enum OWNER TO lcfs;

--
-- Name: transfer_type_enum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.transfer_type_enum AS ENUM (
    'Draft',
    'Deleted',
    'Sent',
    'Submitted',
    'Recommended',
    'Recorded',
    'Refused',
    'Declined',
    'Rescinded'
);


ALTER TYPE public.transfer_type_enum OWNER TO lcfs;

--
-- Name: transfercategoryenum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.transfercategoryenum AS ENUM (
    'A',
    'B',
    'C',
    'D'
);


ALTER TYPE public.transfercategoryenum OWNER TO lcfs;

--
-- Name: usertypeenum; Type: TYPE; Schema: public; Owner: lcfs
--

CREATE TYPE public.usertypeenum AS ENUM (
    'SUPPLIER',
    'GOVERNMENT'
);


ALTER TYPE public.usertypeenum OWNER TO lcfs;

--
-- Name: audit_trigger_func(); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.audit_trigger_func() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
        DECLARE
            v_operation TEXT;
            v_table_name TEXT := TG_TABLE_NAME;
            v_row_id JSONB;
            v_old_values JSONB;
            v_new_values JSONB;
            v_delta JSONB;
            v_pk_col TEXT;
        BEGIN
            SELECT c.column_name INTO v_pk_col
            FROM information_schema.table_constraints tc
            JOIN information_schema.constraint_column_usage AS ccu USING (constraint_schema, constraint_name)
            JOIN information_schema.columns AS c ON c.table_schema = tc.constraint_schema
              AND tc.table_name = c.table_name AND ccu.column_name = c.column_name
            WHERE tc.constraint_type = 'PRIMARY KEY' AND tc.table_name = TG_TABLE_NAME
            LIMIT 1;

            IF (TG_OP = 'INSERT') THEN
                v_operation := 'INSERT';
                v_new_values := to_jsonb(NEW);
                v_row_id := v_new_values -> v_pk_col;
            ELSIF (TG_OP = 'UPDATE') THEN
                v_operation := 'UPDATE';
                v_old_values := to_jsonb(OLD);
                v_new_values := to_jsonb(NEW);
                v_delta := generate_json_delta(v_old_values, v_new_values);
                v_row_id := v_new_values -> v_pk_col;
            ELSIF (TG_OP = 'DELETE') THEN
                v_operation := 'DELETE';
                v_old_values := to_jsonb(OLD);
                v_row_id := v_old_values -> v_pk_col;
            END IF;

            INSERT INTO audit_log (
                create_user, update_user, table_name, operation, row_id,
                delta, old_values, new_values
            )
            VALUES (
                current_setting('app.username', true),
                current_setting('app.username', true),
                v_table_name, v_operation, v_row_id,
                v_delta, v_old_values, v_new_values
            );
            RETURN NULL;
        END;
        $$;


ALTER FUNCTION public.audit_trigger_func() OWNER TO lcfs;

--
-- Name: ensure_audit_triggers(); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.ensure_audit_triggers() RETURNS void
    LANGUAGE plpgsql
    AS $$
        DECLARE
            r              RECORD;
            v_trigger_name TEXT;
            v_func_oid     OID;
        BEGIN
            SELECT oid INTO v_func_oid
            FROM pg_proc
            WHERE proname = 'audit_trigger_func'
              AND pronamespace = 'public'::regnamespace;

            IF v_func_oid IS NULL THEN
                RETURN;
            END IF;

            FOR r IN
                SELECT pt.tablename
                FROM pg_tables pt
                WHERE pt.schemaname = 'public'
                  AND NOT (pt.tablename = ANY(ARRAY['audit_log','alembic_version','scheduled_job_lease']))
                  AND NOT EXISTS (
                      SELECT 1
                      FROM pg_trigger t
                      JOIN pg_class   c ON c.oid = t.tgrelid
                      WHERE c.relname      = pt.tablename
                        AND c.relnamespace = 'public'::regnamespace
                        AND t.tgfoid       = v_func_oid
                        AND NOT t.tgisinternal
                  )
            LOOP
                -- Truncate name explicitly so it is predictable (pg limit: 63 bytes).
                v_trigger_name := left(
                    'audit_' || r.tablename || '_insert_update_delete', 63
                );
                EXECUTE format(
                    'CREATE TRIGGER %I'
                    ' AFTER INSERT OR UPDATE OR DELETE ON %I'
                    ' FOR EACH ROW EXECUTE FUNCTION audit_trigger_func();',
                    v_trigger_name, r.tablename
                );
            END LOOP;
        END;
        $$;


ALTER FUNCTION public.ensure_audit_triggers() OWNER TO lcfs;

--
-- Name: generate_json_delta(jsonb, jsonb); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.generate_json_delta(old_row jsonb, new_row jsonb) RETURNS jsonb
    LANGUAGE plpgsql
    AS $$
        BEGIN
            RETURN jsonb_diff(old_row, new_row);
        END;
        $$;


ALTER FUNCTION public.generate_json_delta(old_row jsonb, new_row jsonb) OWNER TO lcfs;

--
-- Name: is_user_safe_to_remove(text); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.is_user_safe_to_remove(the_username text) RETURNS boolean
    LANGUAGE plpgsql
    AS $_$
        DECLARE
            rec RECORD;
            references_found BIGINT;
        BEGIN
            FOR rec IN
                SELECT table_name, column_name
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND column_name IN ('create_user', 'update_user')
            LOOP
                EXECUTE format(
                    'SELECT COUNT(*) FROM %I WHERE LOWER(%I) = LOWER($1)',
                    rec.table_name,
                    rec.column_name
                )
                INTO references_found
                USING the_username;

                IF references_found > 0 THEN
                    -- Found at least one reference, so it's not safe to remove
                    RETURN FALSE;
                END IF;
            END LOOP;

            -- If we found no references in any table/column, it's safe to remove
            RETURN TRUE;
        END;
        $_$;


ALTER FUNCTION public.is_user_safe_to_remove(the_username text) OWNER TO lcfs;

--
-- Name: jsonb_diff(jsonb, jsonb); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.jsonb_diff(old_row jsonb, new_row jsonb) RETURNS jsonb
    LANGUAGE plpgsql
    AS $$
        BEGIN
            RETURN (
                SELECT jsonb_object_agg(key, value)
                FROM (
                    SELECT key, value
                    FROM jsonb_each(new_row)
                    EXCEPT
                    SELECT key, value
                    FROM jsonb_each(old_row)
                ) diff
            );
        END;
        $$;


ALTER FUNCTION public.jsonb_diff(old_row jsonb, new_row jsonb) OWNER TO lcfs;

--
-- Name: refresh_fse_reporting_base_views(); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.refresh_fse_reporting_base_views() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
        BEGIN
            INSERT INTO fse_reporting_mv_refresh_state (
                id,
                dirty_generation,
                refreshed_generation,
                update_date
            )
            VALUES (1, 1, 0, now())
            ON CONFLICT (id) DO UPDATE
                SET dirty_generation =
                        fse_reporting_mv_refresh_state.dirty_generation + 1,
                    update_date = now();
            RETURN NULL;
        END;
        $$;


ALTER FUNCTION public.refresh_fse_reporting_base_views() OWNER TO lcfs;

--
-- Name: refresh_mv_compliance_report_count(); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.refresh_mv_compliance_report_count() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
            BEGIN
                REFRESH MATERIALIZED VIEW CONCURRENTLY mv_compliance_report_count;
                RETURN NULL;
            END;
            $$;


ALTER FUNCTION public.refresh_mv_compliance_report_count() OWNER TO lcfs;

--
-- Name: refresh_mv_director_review_transaction_count(); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.refresh_mv_director_review_transaction_count() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
        BEGIN
            REFRESH MATERIALIZED VIEW CONCURRENTLY mv_director_review_transaction_count;
            RETURN NULL;
        END;
        $$;


ALTER FUNCTION public.refresh_mv_director_review_transaction_count() OWNER TO lcfs;

--
-- Name: refresh_mv_fuel_code_count(); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.refresh_mv_fuel_code_count() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
        BEGIN
            REFRESH MATERIALIZED VIEW CONCURRENTLY mv_fuel_code_count;
            RETURN NULL;
        END;
        $$;


ALTER FUNCTION public.refresh_mv_fuel_code_count() OWNER TO lcfs;

--
-- Name: refresh_mv_org_compliance_report_count(); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.refresh_mv_org_compliance_report_count() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
            BEGIN
                REFRESH MATERIALIZED VIEW CONCURRENTLY mv_org_compliance_report_count;
                RETURN NULL;
            END;
            $$;


ALTER FUNCTION public.refresh_mv_org_compliance_report_count() OWNER TO lcfs;

--
-- Name: refresh_mv_transaction_count(); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.refresh_mv_transaction_count() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
        BEGIN
            REFRESH MATERIALIZED VIEW CONCURRENTLY mv_transaction_count;
            RETURN NULL;
        END;
        $$;


ALTER FUNCTION public.refresh_mv_transaction_count() OWNER TO lcfs;

--
-- Name: refresh_transaction_aggregate(); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.refresh_transaction_aggregate() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
        BEGIN
            REFRESH MATERIALIZED VIEW CONCURRENTLY mv_transaction_aggregate;
            -- Check if mv_credit_ledger exists before refreshing
            IF EXISTS (
                SELECT 1 FROM pg_matviews
                WHERE schemaname = 'public'
                AND matviewname = 'mv_credit_ledger'
            ) THEN
                REFRESH MATERIALIZED VIEW CONCURRENTLY mv_credit_ledger;
            END IF;
            RETURN NULL;
        END;
        $$;


ALTER FUNCTION public.refresh_transaction_aggregate() OWNER TO lcfs;

--
-- Name: update_count_transfers_in_progress(); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.update_count_transfers_in_progress() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
        BEGIN
            UPDATE organization o
            SET count_transfers_in_progress = (
                SELECT COUNT(DISTINCT t.transfer_id)
                FROM transfer t
                WHERE 
                    t.current_status_id IN (3, 4, 5) -- Sent, Submitted, Recommended
                    AND (
                        t.from_organization_id = o.organization_id
                        OR t.to_organization_id = o.organization_id
                    )
            )
            WHERE o.organization_id = COALESCE(NEW.from_organization_id,
                                              OLD.from_organization_id)
               OR o.organization_id = COALESCE(NEW.to_organization_id,
                                              OLD.to_organization_id);

            RETURN NEW;
        END;
        $$;


ALTER FUNCTION public.update_count_transfers_in_progress() OWNER TO lcfs;

--
-- Name: update_organization_balance(); Type: FUNCTION; Schema: public; Owner: lcfs
--

CREATE FUNCTION public.update_organization_balance() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
        DECLARE
            new_total_balance BIGINT;
            new_reserved_balance BIGINT;
            org_id INT := COALESCE(NEW.organization_id, OLD.organization_id);
        BEGIN
            SELECT COALESCE(SUM(compliance_units), 0)
            INTO new_total_balance
            FROM "transaction"
            WHERE organization_id = org_id
              AND transaction_action = 'Adjustment';

            SELECT COALESCE(SUM(compliance_units), 0)
            INTO new_reserved_balance
            FROM "transaction"
            WHERE organization_id = org_id
              AND transaction_action = 'Reserved'
              AND compliance_units < 0;

            UPDATE organization
            SET total_balance = new_total_balance,
                reserved_balance = new_reserved_balance
            WHERE organization_id = org_id;

            RETURN NEW;
        END;
        $$;


ALTER FUNCTION public.update_organization_balance() OWNER TO lcfs;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: additional_attribute; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.additional_attribute (
    additional_attribute_id integer NOT NULL,
    key character varying(100) NOT NULL,
    name character varying(255) NOT NULL,
    active boolean DEFAULT true NOT NULL,
    display_order integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.additional_attribute OWNER TO lcfs;

--
-- Name: TABLE additional_attribute; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.additional_attribute IS 'Lookup values for pathway and fuel-code additional attributes';


--
-- Name: additional_attribute_additional_attribute_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.additional_attribute_additional_attribute_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.additional_attribute_additional_attribute_id_seq OWNER TO lcfs;

--
-- Name: additional_attribute_additional_attribute_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.additional_attribute_additional_attribute_id_seq OWNED BY public.additional_attribute.additional_attribute_id;


--
-- Name: additional_carbon_intensity; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.additional_carbon_intensity (
    additional_uci_id integer NOT NULL,
    fuel_type_id integer,
    end_use_type_id integer,
    uom_id integer NOT NULL,
    intensity numeric(10,2) NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    compliance_period_id integer NOT NULL
);


ALTER TABLE public.additional_carbon_intensity OWNER TO lcfs;

--
-- Name: TABLE additional_carbon_intensity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.additional_carbon_intensity IS 'Additional carbon intensity attributable to the use of fuel. UCIs are added to the recorded carbon intensity of the fuel to account for additional carbon intensity attributed to the use of the fuel.';


--
-- Name: COLUMN additional_carbon_intensity.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.additional_carbon_intensity.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN additional_carbon_intensity.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.additional_carbon_intensity.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN additional_carbon_intensity.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.additional_carbon_intensity.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN additional_carbon_intensity.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.additional_carbon_intensity.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN additional_carbon_intensity.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.additional_carbon_intensity.display_order IS 'Relative rank in display sorting order';


--
-- Name: additional_carbon_intensity_additional_uci_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.additional_carbon_intensity_additional_uci_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.additional_carbon_intensity_additional_uci_id_seq OWNER TO lcfs;

--
-- Name: additional_carbon_intensity_additional_uci_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.additional_carbon_intensity_additional_uci_id_seq OWNED BY public.additional_carbon_intensity.additional_uci_id;


--
-- Name: admin_adjustment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.admin_adjustment (
    admin_adjustment_id integer NOT NULL,
    compliance_units bigint,
    transaction_effective_date timestamp without time zone,
    gov_comment character varying(1500),
    to_organization_id integer,
    transaction_id integer,
    current_status_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.admin_adjustment OWNER TO lcfs;

--
-- Name: TABLE admin_adjustment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.admin_adjustment IS 'Goverment to organization compliance units admin_adjustment';


--
-- Name: COLUMN admin_adjustment.admin_adjustment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment.admin_adjustment_id IS 'Unique identifier for the admin_adjustment';


--
-- Name: COLUMN admin_adjustment.compliance_units; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment.compliance_units IS 'Compliance Units';


--
-- Name: COLUMN admin_adjustment.transaction_effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment.transaction_effective_date IS 'Transaction effective date';


--
-- Name: COLUMN admin_adjustment.gov_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment.gov_comment IS 'Comment from the government to organization';


--
-- Name: COLUMN admin_adjustment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN admin_adjustment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN admin_adjustment.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN admin_adjustment.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN admin_adjustment.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN admin_adjustment.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN admin_adjustment.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: admin_adjustment_admin_adjustment_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.admin_adjustment_admin_adjustment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.admin_adjustment_admin_adjustment_id_seq OWNER TO lcfs;

--
-- Name: admin_adjustment_admin_adjustment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.admin_adjustment_admin_adjustment_id_seq OWNED BY public.admin_adjustment.admin_adjustment_id;


--
-- Name: admin_adjustment_document_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.admin_adjustment_document_association (
    admin_adjustment_id integer NOT NULL,
    document_id integer NOT NULL
);


ALTER TABLE public.admin_adjustment_document_association OWNER TO lcfs;

--
-- Name: admin_adjustment_history; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.admin_adjustment_history (
    admin_adjustment_history_id integer NOT NULL,
    admin_adjustment_id integer,
    admin_adjustment_status_id integer,
    user_profile_id integer,
    display_name character varying(255),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.admin_adjustment_history OWNER TO lcfs;

--
-- Name: TABLE admin_adjustment_history; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.admin_adjustment_history IS 'History record for admin_adjustment status change.';


--
-- Name: COLUMN admin_adjustment_history.admin_adjustment_history_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_history.admin_adjustment_history_id IS 'Unique identifier for the admin_adjustment history record';


--
-- Name: COLUMN admin_adjustment_history.user_profile_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_history.user_profile_id IS 'Foreign key to user_profile';


--
-- Name: COLUMN admin_adjustment_history.display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_history.display_name IS 'Display name for the admin_adjustment history record';


--
-- Name: COLUMN admin_adjustment_history.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_history.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN admin_adjustment_history.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_history.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN admin_adjustment_history.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_history.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN admin_adjustment_history.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_history.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN admin_adjustment_history.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_history.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN admin_adjustment_history.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_history.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN admin_adjustment_history.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_history.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: admin_adjustment_history_admin_adjustment_history_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.admin_adjustment_history_admin_adjustment_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.admin_adjustment_history_admin_adjustment_history_id_seq OWNER TO lcfs;

--
-- Name: admin_adjustment_history_admin_adjustment_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.admin_adjustment_history_admin_adjustment_history_id_seq OWNED BY public.admin_adjustment_history.admin_adjustment_history_id;


--
-- Name: admin_adjustment_internal_comment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.admin_adjustment_internal_comment (
    admin_adjustment_id integer NOT NULL,
    internal_comment_id integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.admin_adjustment_internal_comment OWNER TO lcfs;

--
-- Name: TABLE admin_adjustment_internal_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.admin_adjustment_internal_comment IS 'Associates internal comments with admin adjustments.';


--
-- Name: COLUMN admin_adjustment_internal_comment.admin_adjustment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_internal_comment.admin_adjustment_id IS 'Foreign key to admin_adjustment, part of the composite primary key.';


--
-- Name: COLUMN admin_adjustment_internal_comment.internal_comment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_internal_comment.internal_comment_id IS 'Foreign key to internal_comment, part of the composite primary key.';


--
-- Name: COLUMN admin_adjustment_internal_comment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_internal_comment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN admin_adjustment_internal_comment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_internal_comment.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: admin_adjustment_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.admin_adjustment_status (
    admin_adjustment_status_id integer NOT NULL,
    status public.admin_adjustment_type_enum,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer
);


ALTER TABLE public.admin_adjustment_status OWNER TO lcfs;

--
-- Name: TABLE admin_adjustment_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.admin_adjustment_status IS 'Represents a Admin Adjustment Status';


--
-- Name: COLUMN admin_adjustment_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_status.status IS 'Admin Adjustment Status';


--
-- Name: COLUMN admin_adjustment_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_status.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN admin_adjustment_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_status.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN admin_adjustment_status.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_status.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN admin_adjustment_status.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_status.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN admin_adjustment_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.admin_adjustment_status.display_order IS 'Relative rank in display sorting order';


--
-- Name: admin_adjustment_status_admin_adjustment_status_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.admin_adjustment_status_admin_adjustment_status_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.admin_adjustment_status_admin_adjustment_status_id_seq OWNER TO lcfs;

--
-- Name: admin_adjustment_status_admin_adjustment_status_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.admin_adjustment_status_admin_adjustment_status_id_seq OWNED BY public.admin_adjustment_status.admin_adjustment_status_id;


--
-- Name: aggregator_issuance; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.aggregator_issuance (
    aggregator_issuance_id integer NOT NULL,
    compliance_units bigint,
    transaction_effective_date timestamp without time zone,
    recorded_date timestamp without time zone,
    gov_comment character varying(1500),
    to_organization_id integer,
    transaction_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    effective_date date,
    effective_status boolean DEFAULT true NOT NULL,
    expiration_date date
);


ALTER TABLE public.aggregator_issuance OWNER TO lcfs;

--
-- Name: TABLE aggregator_issuance; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.aggregator_issuance IS 'Government to organization compliance unit issuance recorded for aggregator historical data entry; distinguishes these records from generic legacy / migrated standalone transactions.';


--
-- Name: COLUMN aggregator_issuance.aggregator_issuance_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.aggregator_issuance.aggregator_issuance_id IS 'Unique identifier for the aggregator issuance';


--
-- Name: COLUMN aggregator_issuance.compliance_units; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.aggregator_issuance.compliance_units IS 'Compliance Units';


--
-- Name: COLUMN aggregator_issuance.transaction_effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.aggregator_issuance.transaction_effective_date IS 'Agreement / effective date of the issuance; its year drives the compliance period surfaced in the transaction views.';


--
-- Name: COLUMN aggregator_issuance.recorded_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.aggregator_issuance.recorded_date IS 'Date the issuance was recorded, if applicable.';


--
-- Name: COLUMN aggregator_issuance.gov_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.aggregator_issuance.gov_comment IS 'Comment from the government to organization';


--
-- Name: COLUMN aggregator_issuance.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.aggregator_issuance.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN aggregator_issuance.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.aggregator_issuance.update_date IS 'Date and time (UTC) when the physical record was updated in the database.';


--
-- Name: COLUMN aggregator_issuance.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.aggregator_issuance.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN aggregator_issuance.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.aggregator_issuance.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN aggregator_issuance.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.aggregator_issuance.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN aggregator_issuance.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.aggregator_issuance.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN aggregator_issuance.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.aggregator_issuance.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: aggregator_issuance_aggregator_issuance_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.aggregator_issuance_aggregator_issuance_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.aggregator_issuance_aggregator_issuance_id_seq OWNER TO lcfs;

--
-- Name: aggregator_issuance_aggregator_issuance_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.aggregator_issuance_aggregator_issuance_id_seq OWNED BY public.aggregator_issuance.aggregator_issuance_id;


--
-- Name: allocation_agreement; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.allocation_agreement (
    allocation_agreement_id integer NOT NULL,
    transaction_partner character varying NOT NULL,
    postal_address character varying NOT NULL,
    transaction_partner_email character varying,
    transaction_partner_phone character varying,
    ci_of_fuel numeric(10,2),
    quantity bigint,
    units character varying NOT NULL,
    fuel_type_other character varying(1000),
    allocation_transaction_type_id integer NOT NULL,
    fuel_type_id integer NOT NULL,
    fuel_category_id integer,
    provision_of_the_act_id integer,
    fuel_code_id integer,
    compliance_report_id integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    group_uuid character varying(36) NOT NULL,
    version integer NOT NULL,
    action_type public.actiontypeenum NOT NULL,
    quantity_not_sold bigint,
    q1_quantity bigint,
    q2_quantity bigint,
    q3_quantity bigint,
    q4_quantity bigint,
    CONSTRAINT ck_allocation_agreement_quantities_non_negative CHECK (((quantity >= 0) AND (q1_quantity >= 0) AND (q2_quantity >= 0) AND (q3_quantity >= 0) AND (q4_quantity >= 0)))
);


ALTER TABLE public.allocation_agreement OWNER TO lcfs;

--
-- Name: TABLE allocation_agreement; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.allocation_agreement IS 'Records allocation agreements where the reporting obligation is passed from one party to another. Each party must report their end of the transaction.';


--
-- Name: COLUMN allocation_agreement.allocation_agreement_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.allocation_agreement_id IS 'Unique identifier for the allocation agreement';


--
-- Name: COLUMN allocation_agreement.transaction_partner; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.transaction_partner IS 'Partner involved in the transaction';


--
-- Name: COLUMN allocation_agreement.postal_address; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.postal_address IS 'Postal address of the transaction partner';


--
-- Name: COLUMN allocation_agreement.transaction_partner_email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.transaction_partner_email IS 'Transaction Partner email';


--
-- Name: COLUMN allocation_agreement.transaction_partner_phone; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.transaction_partner_phone IS 'Transaction Partner phone number';


--
-- Name: COLUMN allocation_agreement.ci_of_fuel; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.ci_of_fuel IS 'The Carbon intensity of fuel';


--
-- Name: COLUMN allocation_agreement.quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.quantity IS 'Quantity of fuel involved in the transaction';


--
-- Name: COLUMN allocation_agreement.units; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.units IS 'Units of the fuel quantity. Auto-selected, locked field.';


--
-- Name: COLUMN allocation_agreement.fuel_type_other; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.fuel_type_other IS 'Other fuel type if one provided';


--
-- Name: COLUMN allocation_agreement.allocation_transaction_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.allocation_transaction_type_id IS 'Foreign key to the transaction type';


--
-- Name: COLUMN allocation_agreement.fuel_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.fuel_type_id IS 'Foreign key to the fuel type';


--
-- Name: COLUMN allocation_agreement.fuel_category_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.fuel_category_id IS 'Foreign key to the fuel category';


--
-- Name: COLUMN allocation_agreement.provision_of_the_act_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.provision_of_the_act_id IS 'Foreign key to the provision of the act';


--
-- Name: COLUMN allocation_agreement.fuel_code_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.fuel_code_id IS 'Foreign key to the fuel code';


--
-- Name: COLUMN allocation_agreement.compliance_report_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.compliance_report_id IS 'Foreign key to the compliance report';


--
-- Name: COLUMN allocation_agreement.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN allocation_agreement.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN allocation_agreement.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN allocation_agreement.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN allocation_agreement.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN allocation_agreement.quantity_not_sold; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.quantity_not_sold IS 'Quantity not sold or supplied within the compliance period';


--
-- Name: COLUMN allocation_agreement.q1_quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.q1_quantity IS 'Quantity of fuel involved in Q1 (early issuance only)';


--
-- Name: COLUMN allocation_agreement.q2_quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.q2_quantity IS 'Quantity of fuel involved in Q2 (early issuance only)';


--
-- Name: COLUMN allocation_agreement.q3_quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.q3_quantity IS 'Quantity of fuel involved in Q3 (early issuance only)';


--
-- Name: COLUMN allocation_agreement.q4_quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_agreement.q4_quantity IS 'Quantity of fuel involved in Q4 (early issuance only)';


--
-- Name: allocation_agreement_allocation_agreement_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.allocation_agreement_allocation_agreement_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.allocation_agreement_allocation_agreement_id_seq OWNER TO lcfs;

--
-- Name: allocation_agreement_allocation_agreement_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.allocation_agreement_allocation_agreement_id_seq OWNED BY public.allocation_agreement.allocation_agreement_id;


--
-- Name: allocation_transaction_type; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.allocation_transaction_type (
    allocation_transaction_type_id integer NOT NULL,
    type character varying NOT NULL,
    description character varying,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date,
    display_order integer
);


ALTER TABLE public.allocation_transaction_type OWNER TO lcfs;

--
-- Name: TABLE allocation_transaction_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.allocation_transaction_type IS 'Lookup table for allocation transaction types.';


--
-- Name: COLUMN allocation_transaction_type.allocation_transaction_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_transaction_type.allocation_transaction_type_id IS 'Unique identifier for the allocation transaction type';


--
-- Name: COLUMN allocation_transaction_type.type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_transaction_type.type IS 'Type of the allocation transaction';


--
-- Name: COLUMN allocation_transaction_type.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_transaction_type.description IS 'Description of the allocation transaction type';


--
-- Name: COLUMN allocation_transaction_type.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_transaction_type.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN allocation_transaction_type.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_transaction_type.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN allocation_transaction_type.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_transaction_type.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN allocation_transaction_type.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_transaction_type.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN allocation_transaction_type.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_transaction_type.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: COLUMN allocation_transaction_type.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.allocation_transaction_type.display_order IS 'Relative rank in display sorting order';


--
-- Name: allocation_transaction_type_allocation_transaction_type_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.allocation_transaction_type_allocation_transaction_type_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.allocation_transaction_type_allocation_transaction_type_id_seq OWNER TO lcfs;

--
-- Name: allocation_transaction_type_allocation_transaction_type_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.allocation_transaction_type_allocation_transaction_type_id_seq OWNED BY public.allocation_transaction_type.allocation_transaction_type_id;


--
-- Name: audit_log; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.audit_log (
    audit_log_id integer NOT NULL,
    table_name text NOT NULL,
    operation text NOT NULL,
    row_id jsonb NOT NULL,
    old_values jsonb,
    new_values jsonb,
    delta jsonb,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.audit_log OWNER TO lcfs;

--
-- Name: TABLE audit_log; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.audit_log IS 'Track changes in defined tables.';


--
-- Name: COLUMN audit_log.audit_log_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.audit_log.audit_log_id IS 'Unique identifier for each audit log entry.';


--
-- Name: COLUMN audit_log.table_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.audit_log.table_name IS 'Name of the table where the action occurred.';


--
-- Name: COLUMN audit_log.operation; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.audit_log.operation IS 'Type of operation: ''INSERT'', ''UPDATE'', or ''DELETE''.';


--
-- Name: COLUMN audit_log.row_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.audit_log.row_id IS 'Primary key of the affected row, stored as JSONB to support composite keys.';


--
-- Name: COLUMN audit_log.old_values; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.audit_log.old_values IS 'Previous values before the operation.';


--
-- Name: COLUMN audit_log.new_values; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.audit_log.new_values IS 'New values after the operation.';


--
-- Name: COLUMN audit_log.delta; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.audit_log.delta IS 'JSONB delta of the changes.';


--
-- Name: COLUMN audit_log.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.audit_log.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN audit_log.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.audit_log.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN audit_log.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.audit_log.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN audit_log.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.audit_log.update_user IS 'The user who last updated this record in the database.';


--
-- Name: audit_log_audit_log_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.audit_log_audit_log_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.audit_log_audit_log_id_seq OWNER TO lcfs;

--
-- Name: audit_log_audit_log_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.audit_log_audit_log_id_seq OWNED BY public.audit_log.audit_log_id;


--
-- Name: category_carbon_intensity; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.category_carbon_intensity (
    category_carbon_intensity_id integer NOT NULL,
    compliance_period_id integer NOT NULL,
    fuel_category_id integer NOT NULL,
    category_carbon_intensity numeric(10,2) NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying(500),
    update_user character varying(500),
    effective_date date NOT NULL,
    effective_status boolean DEFAULT true NOT NULL,
    expiration_date date NOT NULL
);


ALTER TABLE public.category_carbon_intensity OWNER TO lcfs;

--
-- Name: COLUMN category_carbon_intensity.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.category_carbon_intensity.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN category_carbon_intensity.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.category_carbon_intensity.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN category_carbon_intensity.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.category_carbon_intensity.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: category_carbon_intensity_category_carbon_intensity_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.category_carbon_intensity_category_carbon_intensity_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.category_carbon_intensity_category_carbon_intensity_id_seq OWNER TO lcfs;

--
-- Name: category_carbon_intensity_category_carbon_intensity_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.category_carbon_intensity_category_carbon_intensity_id_seq OWNED BY public.category_carbon_intensity.category_carbon_intensity_id;


--
-- Name: charging_equipment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.charging_equipment (
    charging_equipment_id integer NOT NULL,
    charging_site_id integer NOT NULL,
    status_id integer NOT NULL,
    equipment_number character varying(3) NOT NULL,
    serial_number character varying(500) NOT NULL,
    manufacturer character varying(500) NOT NULL,
    model character varying(500),
    level_of_equipment_id integer NOT NULL,
    ports public.ports_enum,
    notes text,
    group_uuid character varying(36) NOT NULL,
    version integer DEFAULT 0 NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    latitude double precision,
    longitude double precision,
    CONSTRAINT ck_charging_equipment_ck_charging_equipment_equipment_n_bae0 CHECK (((equipment_number)::text ~ '^[0-9]{3}$'::text))
);


ALTER TABLE public.charging_equipment OWNER TO lcfs;

--
-- Name: TABLE charging_equipment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.charging_equipment IS 'Charging equipment';


--
-- Name: COLUMN charging_equipment.charging_equipment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.charging_equipment_id IS 'Unique identifier for the charging equipment';


--
-- Name: COLUMN charging_equipment.charging_site_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.charging_site_id IS 'Associated charging site';


--
-- Name: COLUMN charging_equipment.status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.status_id IS 'Current status of the charging equipment';


--
-- Name: COLUMN charging_equipment.equipment_number; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.equipment_number IS 'Auto-generated 3-digit equipment number (suffix for registration)';


--
-- Name: COLUMN charging_equipment.serial_number; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.serial_number IS 'Serial number of the equipment';


--
-- Name: COLUMN charging_equipment.manufacturer; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.manufacturer IS 'Manufacturer of the equipment';


--
-- Name: COLUMN charging_equipment.model; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.model IS 'Model of the equipment';


--
-- Name: COLUMN charging_equipment.level_of_equipment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.level_of_equipment_id IS 'Level/type of equipment';


--
-- Name: COLUMN charging_equipment.ports; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.ports IS 'Port configuration of the equipment';


--
-- Name: COLUMN charging_equipment.notes; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.notes IS 'Optional notes about the charging equipment';


--
-- Name: COLUMN charging_equipment.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN charging_equipment.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.version IS 'Version number of the record';


--
-- Name: COLUMN charging_equipment.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.action_type IS 'Action type for this record';


--
-- Name: COLUMN charging_equipment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.create_date IS 'Date and time (UTC) when the record was created in the database.';


--
-- Name: COLUMN charging_equipment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.update_date IS 'Date and time (UTC) when the record was updated in the database.';


--
-- Name: COLUMN charging_equipment.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN charging_equipment.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN charging_equipment.latitude; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.latitude IS 'Latitude coordinate of the charging equipment location';


--
-- Name: COLUMN charging_equipment.longitude; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment.longitude IS 'Longitude coordinate of the charging equipment location';


--
-- Name: charging_equipment_charging_equipment_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.charging_equipment_charging_equipment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.charging_equipment_charging_equipment_id_seq OWNER TO lcfs;

--
-- Name: charging_equipment_charging_equipment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.charging_equipment_charging_equipment_id_seq OWNED BY public.charging_equipment.charging_equipment_id;


--
-- Name: charging_equipment_intended_use_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.charging_equipment_intended_use_association (
    charging_equipment_id integer NOT NULL,
    end_use_type_id integer NOT NULL,
    charging_equipment_version integer NOT NULL
);


ALTER TABLE public.charging_equipment_intended_use_association OWNER TO lcfs;

--
-- Name: COLUMN charging_equipment_intended_use_association.charging_equipment_version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_intended_use_association.charging_equipment_version IS 'Version of the referenced charging equipment';


--
-- Name: charging_equipment_intended_user_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.charging_equipment_intended_user_association (
    charging_equipment_id integer NOT NULL,
    end_user_type_id integer NOT NULL,
    charging_equipment_version integer NOT NULL
);


ALTER TABLE public.charging_equipment_intended_user_association OWNER TO lcfs;

--
-- Name: TABLE charging_equipment_intended_user_association; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.charging_equipment_intended_user_association IS 'Association table linking charging equipment to their intended user types (MURB, Fleet, Public, Employee)';


--
-- Name: COLUMN charging_equipment_intended_user_association.charging_equipment_version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_intended_user_association.charging_equipment_version IS 'Version of the referenced charging equipment';


--
-- Name: charging_equipment_snapshot_c7e4d9a1b2f6; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.charging_equipment_snapshot_c7e4d9a1b2f6 (
    charging_equipment_id integer DEFAULT nextval('public.charging_equipment_charging_equipment_id_seq'::regclass) NOT NULL,
    charging_site_id integer NOT NULL,
    status_id integer NOT NULL,
    equipment_number character varying(3) NOT NULL,
    serial_number character varying(500) NOT NULL,
    manufacturer character varying(500) NOT NULL,
    model character varying(500),
    level_of_equipment_id integer NOT NULL,
    ports public.ports_enum,
    notes text,
    group_uuid character varying(36) NOT NULL,
    version integer DEFAULT 0 NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    latitude double precision,
    longitude double precision,
    CONSTRAINT ck_charging_equipment_ck_charging_equipment_equipment_n_bae0 CHECK (((equipment_number)::text ~ '^[0-9]{3}$'::text))
);


ALTER TABLE public.charging_equipment_snapshot_c7e4d9a1b2f6 OWNER TO lcfs;

--
-- Name: TABLE charging_equipment_snapshot_c7e4d9a1b2f6; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.charging_equipment_snapshot_c7e4d9a1b2f6 IS 'Temporary rollback snapshot for migration c7e4d9a1b2f6. Drop after 30 days.';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.charging_equipment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.charging_equipment_id IS 'Unique identifier for the charging equipment';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.charging_site_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.charging_site_id IS 'Associated charging site';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.status_id IS 'Current status of the charging equipment';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.equipment_number; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.equipment_number IS 'Auto-generated 3-digit equipment number (suffix for registration)';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.serial_number; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.serial_number IS 'Serial number of the equipment';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.manufacturer; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.manufacturer IS 'Manufacturer of the equipment';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.model; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.model IS 'Model of the equipment';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.level_of_equipment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.level_of_equipment_id IS 'Level/type of equipment';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.ports; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.ports IS 'Port configuration of the equipment';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.notes; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.notes IS 'Optional notes about the charging equipment';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.version IS 'Version number of the record';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.action_type IS 'Action type for this record';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.create_date IS 'Date and time (UTC) when the record was created in the database.';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.update_date IS 'Date and time (UTC) when the record was updated in the database.';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.latitude; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.latitude IS 'Latitude coordinate of the charging equipment location';


--
-- Name: COLUMN charging_equipment_snapshot_c7e4d9a1b2f6.longitude; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_snapshot_c7e4d9a1b2f6.longitude IS 'Longitude coordinate of the charging equipment location';


--
-- Name: charging_equipment_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.charging_equipment_status (
    charging_equipment_status_id integer NOT NULL,
    status character varying(50) NOT NULL,
    description character varying(500),
    display_order integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.charging_equipment_status OWNER TO lcfs;

--
-- Name: TABLE charging_equipment_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.charging_equipment_status IS 'Status values for charging equipment';


--
-- Name: COLUMN charging_equipment_status.charging_equipment_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_status.charging_equipment_status_id IS 'Unique identifier for the charging equipment status';


--
-- Name: COLUMN charging_equipment_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_status.status IS 'Charging equipment status';


--
-- Name: COLUMN charging_equipment_status.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_status.description IS 'Status description';


--
-- Name: COLUMN charging_equipment_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_status.display_order IS 'Display order for the status';


--
-- Name: COLUMN charging_equipment_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_status.create_date IS 'Date and time (UTC) when the record was created in the database.';


--
-- Name: COLUMN charging_equipment_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_status.update_date IS 'Date and time (UTC) when the record was updated in the database.';


--
-- Name: COLUMN charging_equipment_status.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_status.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN charging_equipment_status.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_equipment_status.update_user IS 'The user who last updated this record in the database.';


--
-- Name: charging_equipment_status_charging_equipment_status_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.charging_equipment_status_charging_equipment_status_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.charging_equipment_status_charging_equipment_status_id_seq OWNER TO lcfs;

--
-- Name: charging_equipment_status_charging_equipment_status_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.charging_equipment_status_charging_equipment_status_id_seq OWNED BY public.charging_equipment_status.charging_equipment_status_id;


--
-- Name: charging_power_output; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.charging_power_output (
    charging_power_output_id integer NOT NULL,
    end_use_type_id integer NOT NULL,
    end_user_type_id integer NOT NULL,
    level_of_equipment_id integer NOT NULL,
    display_order integer DEFAULT 0 NOT NULL,
    charger_power_output numeric(8,2) NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.charging_power_output OWNER TO lcfs;

--
-- Name: TABLE charging_power_output; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.charging_power_output IS 'Reference power output (kW) for a given end use, end user, and charging level';


--
-- Name: COLUMN charging_power_output.charging_power_output_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_power_output.charging_power_output_id IS 'Primary key';


--
-- Name: COLUMN charging_power_output.end_use_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_power_output.end_use_type_id IS 'Associated end use type';


--
-- Name: COLUMN charging_power_output.end_user_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_power_output.end_user_type_id IS 'Associated end user type';


--
-- Name: COLUMN charging_power_output.level_of_equipment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_power_output.level_of_equipment_id IS 'Associated charging level';


--
-- Name: COLUMN charging_power_output.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_power_output.display_order IS 'Priority for selecting among multiple matching rows';


--
-- Name: COLUMN charging_power_output.charger_power_output; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_power_output.charger_power_output IS 'Power output (kW) for this combination';


--
-- Name: COLUMN charging_power_output.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_power_output.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN charging_power_output.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_power_output.update_date IS 'Date and time (UTC) when the record was updated in the database.';


--
-- Name: COLUMN charging_power_output.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_power_output.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN charging_power_output.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_power_output.update_user IS 'The user who last updated this record in the database.';


--
-- Name: charging_power_output_charging_power_output_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.charging_power_output_charging_power_output_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.charging_power_output_charging_power_output_id_seq OWNER TO lcfs;

--
-- Name: charging_power_output_charging_power_output_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.charging_power_output_charging_power_output_id_seq OWNED BY public.charging_power_output.charging_power_output_id;


--
-- Name: charging_site; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.charging_site (
    charging_site_id integer NOT NULL,
    organization_id integer NOT NULL,
    status_id integer NOT NULL,
    site_code character varying(5) NOT NULL,
    site_name character varying(255) NOT NULL,
    street_address character varying(255) NOT NULL,
    city character varying(100) NOT NULL,
    postal_code character varying(10) NOT NULL,
    latitude double precision,
    longitude double precision,
    notes text,
    group_uuid character varying(36) NOT NULL,
    version integer DEFAULT 0 NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    allocating_organization_id integer,
    allocating_organization_name text
);


ALTER TABLE public.charging_site OWNER TO lcfs;

--
-- Name: TABLE charging_site; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.charging_site IS 'Charging sites';


--
-- Name: COLUMN charging_site.charging_site_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.charging_site_id IS 'Unique identifier for the charging site';


--
-- Name: COLUMN charging_site.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.organization_id IS 'Associated organization ID';


--
-- Name: COLUMN charging_site.status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.status_id IS 'Current status of the charging site';


--
-- Name: COLUMN charging_site.site_code; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.site_code IS 'Auto-generated 5-character alphanumeric site code';


--
-- Name: COLUMN charging_site.site_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.site_name IS 'Name of the charging site';


--
-- Name: COLUMN charging_site.street_address; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.street_address IS 'Street address of the charging site';


--
-- Name: COLUMN charging_site.city; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.city IS 'City where the charging site is located';


--
-- Name: COLUMN charging_site.postal_code; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.postal_code IS 'Postal code of the charging site';


--
-- Name: COLUMN charging_site.latitude; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.latitude IS 'Latitude coordinate of the charging site location';


--
-- Name: COLUMN charging_site.longitude; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.longitude IS 'Longitude coordinate of the charging site location';


--
-- Name: COLUMN charging_site.notes; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.notes IS 'Optional notes about the charging site';


--
-- Name: COLUMN charging_site.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN charging_site.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.version IS 'Version number of the record';


--
-- Name: COLUMN charging_site.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.action_type IS 'Action type for this record';


--
-- Name: COLUMN charging_site.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.create_date IS 'Date and time (UTC) when the record was created in the database.';


--
-- Name: COLUMN charging_site.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.update_date IS 'Date and time (UTC) when the record was updated in the database.';


--
-- Name: COLUMN charging_site.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN charging_site.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN charging_site.allocating_organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.allocating_organization_id IS 'FK to allocating organization (null if not matched)';


--
-- Name: COLUMN charging_site.allocating_organization_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site.allocating_organization_name IS 'Name of the allocating organization (text field, used when ID cannot be matched)';


--
-- Name: charging_site_charging_site_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.charging_site_charging_site_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.charging_site_charging_site_id_seq OWNER TO lcfs;

--
-- Name: charging_site_charging_site_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.charging_site_charging_site_id_seq OWNED BY public.charging_site.charging_site_id;


--
-- Name: charging_site_document_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.charging_site_document_association (
    charging_site_id integer NOT NULL,
    document_id integer NOT NULL
);


ALTER TABLE public.charging_site_document_association OWNER TO lcfs;

--
-- Name: charging_site_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.charging_site_status (
    charging_site_status_id integer NOT NULL,
    status character varying(50) NOT NULL,
    description character varying(500),
    display_order integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.charging_site_status OWNER TO lcfs;

--
-- Name: TABLE charging_site_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.charging_site_status IS 'Status values for charging sites';


--
-- Name: COLUMN charging_site_status.charging_site_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site_status.charging_site_status_id IS 'Unique identifier for the charging site status';


--
-- Name: COLUMN charging_site_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site_status.status IS 'Charging site status';


--
-- Name: COLUMN charging_site_status.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site_status.description IS 'Status description';


--
-- Name: COLUMN charging_site_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site_status.display_order IS 'Display order for the status';


--
-- Name: COLUMN charging_site_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site_status.create_date IS 'Date and time (UTC) when the record was created in the database.';


--
-- Name: COLUMN charging_site_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site_status.update_date IS 'Date and time (UTC) when the record was updated in the database.';


--
-- Name: COLUMN charging_site_status.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site_status.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN charging_site_status.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.charging_site_status.update_user IS 'The user who last updated this record in the database.';


--
-- Name: charging_site_status_charging_site_status_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.charging_site_status_charging_site_status_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.charging_site_status_charging_site_status_id_seq OWNER TO lcfs;

--
-- Name: charging_site_status_charging_site_status_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.charging_site_status_charging_site_status_id_seq OWNED BY public.charging_site_status.charging_site_status_id;


--
-- Name: ci_application; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.ci_application (
    ci_application_id integer NOT NULL,
    status_id integer NOT NULL,
    organization_id integer NOT NULL,
    facility_city character varying(500),
    facility_province_state character varying(500),
    facility_country character varying(500) NOT NULL,
    facility_iso character varying(10),
    facility_nameplate_capacity integer NOT NULL,
    proposed_fuel_code_effective_date date,
    pathway_description text,
    supporting_document_other character varying(1000),
    consultant_name character varying(500),
    consultant_company character varying(500),
    consultant_email character varying(500),
    signature_user character varying(500),
    signature_date_time timestamp with time zone,
    group_uuid character varying(36) NOT NULL,
    version integer DEFAULT 0 NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    assigned_analyst_id integer,
    priority_score integer,
    verification_level character varying(50),
    preliminary_risk_assessment character varying(20),
    verification_1_user_id integer,
    verification_1_date timestamp with time zone,
    verification_2_user_id integer,
    verification_2_date timestamp with time zone,
    verification_2_risk_assessment character varying(20),
    verification_2_priority_score integer,
    recommendation_user_id integer,
    recommendation_date timestamp with time zone,
    approval_user_id integer,
    approval_date timestamp with time zone,
    generated_fuel_codes jsonb,
    pathway_changes_requested_at timestamp with time zone,
    pathway_changes_requested_by character varying(500),
    facility_nameplate_capacity_unit public.quantityunitsenum,
    pathway_supplemental_edit_enabled boolean DEFAULT false NOT NULL,
    document_upload_enabled boolean DEFAULT false NOT NULL,
    document_changes_requested_at timestamp with time zone,
    document_changes_requested_by character varying(500),
    fuel_production_facility_id integer
);


ALTER TABLE public.ci_application OWNER TO lcfs;

--
-- Name: TABLE ci_application; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.ci_application IS 'Carbon Intensity application submitted by an organization, containing facility details, consultant contact, and signature.';


--
-- Name: COLUMN ci_application.ci_application_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.ci_application_id IS 'Unique identifier for the CI application';


--
-- Name: COLUMN ci_application.status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.status_id IS 'Current workflow status of the CI application (Draft, Submitted, Completed, Withdrawn)';


--
-- Name: COLUMN ci_application.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.organization_id IS 'Organization submitting the CI application';


--
-- Name: COLUMN ci_application.facility_city; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.facility_city IS 'City of the fuel production facility';


--
-- Name: COLUMN ci_application.facility_province_state; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.facility_province_state IS 'Province or state of the fuel production facility';


--
-- Name: COLUMN ci_application.facility_country; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.facility_country IS 'Country of the fuel production facility';


--
-- Name: COLUMN ci_application.facility_iso; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.facility_iso IS 'ISO country or region code for the facility location';


--
-- Name: COLUMN ci_application.facility_nameplate_capacity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.facility_nameplate_capacity IS 'Annual nameplate capacity of the fuel production facility';


--
-- Name: COLUMN ci_application.proposed_fuel_code_effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.proposed_fuel_code_effective_date IS 'Proposed date from which the fuel code becomes effective';


--
-- Name: COLUMN ci_application.pathway_description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.pathway_description IS 'Free-text description of the CI pathway';


--
-- Name: COLUMN ci_application.supporting_document_other; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.supporting_document_other IS 'Description of any other supporting documents provided';


--
-- Name: COLUMN ci_application.consultant_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.consultant_name IS 'Full name of the third-party consultant (if applicable)';


--
-- Name: COLUMN ci_application.consultant_company; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.consultant_company IS 'Company of the third-party consultant (if applicable)';


--
-- Name: COLUMN ci_application.consultant_email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.consultant_email IS 'Email address of the third-party consultant (if applicable)';


--
-- Name: COLUMN ci_application.signature_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.signature_user IS 'Username or full name of the signatory';


--
-- Name: COLUMN ci_application.signature_date_time; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.signature_date_time IS 'UTC date and time at which the application was electronically signed';


--
-- Name: COLUMN ci_application.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN ci_application.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.version IS 'Version number of the record';


--
-- Name: COLUMN ci_application.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.action_type IS 'Action type for this record';


--
-- Name: COLUMN ci_application.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.create_date IS 'Date and time (UTC) when the physical record was created.';


--
-- Name: COLUMN ci_application.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.update_date IS 'Date and time (UTC) when the physical record was updated.';


--
-- Name: COLUMN ci_application.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.create_user IS 'The user who created this record.';


--
-- Name: COLUMN ci_application.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.update_user IS 'The user who last updated this record.';


--
-- Name: COLUMN ci_application.assigned_analyst_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.assigned_analyst_id IS 'IDIR Analyst assigned to review this CI application.';


--
-- Name: COLUMN ci_application.priority_score; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.priority_score IS 'Analyst-facing triage score for the IDIR CI applications inbox.';


--
-- Name: COLUMN ci_application.verification_level; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.verification_level IS 'Verification level label (e.g. ''VX1 - Low'', ''VX2 - High'').';


--
-- Name: COLUMN ci_application.preliminary_risk_assessment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.preliminary_risk_assessment IS 'Preliminary risk assessment: Low, Medium, or High';


--
-- Name: COLUMN ci_application.verification_1_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.verification_1_user_id IS 'User who completed Verification 1';


--
-- Name: COLUMN ci_application.verification_1_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.verification_1_date IS 'UTC date and time Verification 1 was completed';


--
-- Name: COLUMN ci_application.verification_2_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.verification_2_user_id IS 'User who completed Verification 2';


--
-- Name: COLUMN ci_application.verification_2_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.verification_2_date IS 'UTC date and time Verification 2 was completed';


--
-- Name: COLUMN ci_application.verification_2_risk_assessment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.verification_2_risk_assessment IS 'Risk assessment recorded during Verification 2';


--
-- Name: COLUMN ci_application.verification_2_priority_score; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.verification_2_priority_score IS 'Priority score recorded during Verification 2';


--
-- Name: COLUMN ci_application.recommendation_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.recommendation_user_id IS 'User who recommended the application to the director';


--
-- Name: COLUMN ci_application.recommendation_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.recommendation_date IS 'UTC date and time the application was recommended to director';


--
-- Name: COLUMN ci_application.approval_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.approval_user_id IS 'User who approved the application';


--
-- Name: COLUMN ci_application.approval_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.approval_date IS 'UTC date and time the application was approved';


--
-- Name: COLUMN ci_application.generated_fuel_codes; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.generated_fuel_codes IS 'Draft fuel code rows generated from CI pathways for internal review.';


--
-- Name: COLUMN ci_application.pathway_changes_requested_at; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.pathway_changes_requested_at IS 'UTC date and time supplemental pathway editing was enabled.';


--
-- Name: COLUMN ci_application.pathway_changes_requested_by; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.pathway_changes_requested_by IS 'Username of the IDIR user who requested pathway changes.';


--
-- Name: COLUMN ci_application.facility_nameplate_capacity_unit; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.facility_nameplate_capacity_unit IS 'Unit of measure for the facility nameplate capacity';


--
-- Name: COLUMN ci_application.pathway_supplemental_edit_enabled; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.pathway_supplemental_edit_enabled IS 'True when supplemental edits are enabled for CI pathway records.';


--
-- Name: COLUMN ci_application.document_upload_enabled; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.document_upload_enabled IS 'True when the supplier may upload additional documents after a request for further documentation on a submitted application.';


--
-- Name: COLUMN ci_application.document_changes_requested_at; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.document_changes_requested_at IS 'UTC date and time additional documentation was requested.';


--
-- Name: COLUMN ci_application.document_changes_requested_by; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application.document_changes_requested_by IS 'Username of the IDIR user who requested additional documentation.';


--
-- Name: ci_application_ci_application_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.ci_application_ci_application_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.ci_application_ci_application_id_seq OWNER TO lcfs;

--
-- Name: ci_application_ci_application_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.ci_application_ci_application_id_seq OWNED BY public.ci_application.ci_application_id;


--
-- Name: ci_application_document_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.ci_application_document_association (
    ci_application_id integer NOT NULL,
    document_id integer NOT NULL,
    document_category character varying(50) NOT NULL
);


ALTER TABLE public.ci_application_document_association OWNER TO lcfs;

--
-- Name: COLUMN ci_application_document_association.ci_application_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_document_association.ci_application_id IS 'Foreign key to ci_application';


--
-- Name: COLUMN ci_application_document_association.document_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_document_association.document_id IS 'Foreign key to document';


--
-- Name: COLUMN ci_application_document_association.document_category; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_document_association.document_category IS 'Category of the upload in the context of the parent CI application: ''technical_report'', ''ghgenius_model'', or ''supporting''.';


--
-- Name: ci_application_fuel_code_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.ci_application_fuel_code_association (
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    ci_application_fuel_code_association_id integer NOT NULL,
    ci_application_id integer NOT NULL,
    fuel_code_id integer NOT NULL,
    pathway_id integer,
    display_order integer NOT NULL
);


ALTER TABLE public.ci_application_fuel_code_association OWNER TO lcfs;

--
-- Name: TABLE ci_application_fuel_code_association; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.ci_application_fuel_code_association IS 'Associates CI applications with draft fuel codes generated from their pathway data.';


--
-- Name: COLUMN ci_application_fuel_code_association.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_fuel_code_association.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN ci_application_fuel_code_association.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_fuel_code_association.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN ci_application_fuel_code_association.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_fuel_code_association.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN ci_application_fuel_code_association.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_fuel_code_association.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN ci_application_fuel_code_association.ci_application_fuel_code_association_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_fuel_code_association.ci_application_fuel_code_association_id IS 'Unique identifier for the CI application fuel code association';


--
-- Name: COLUMN ci_application_fuel_code_association.ci_application_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_fuel_code_association.ci_application_id IS 'CI application that generated this fuel code';


--
-- Name: COLUMN ci_application_fuel_code_association.fuel_code_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_fuel_code_association.fuel_code_id IS 'Draft fuel code generated for the CI application';


--
-- Name: COLUMN ci_application_fuel_code_association.pathway_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_fuel_code_association.pathway_id IS 'Pathway that produced this draft fuel code';


--
-- Name: COLUMN ci_application_fuel_code_association.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_fuel_code_association.display_order IS 'Display order for generated fuel code rows';


--
-- Name: ci_application_fuel_code_asso_ci_application_fuel_code_asso_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.ci_application_fuel_code_asso_ci_application_fuel_code_asso_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.ci_application_fuel_code_asso_ci_application_fuel_code_asso_seq OWNER TO lcfs;

--
-- Name: ci_application_fuel_code_asso_ci_application_fuel_code_asso_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.ci_application_fuel_code_asso_ci_application_fuel_code_asso_seq OWNED BY public.ci_application_fuel_code_association.ci_application_fuel_code_association_id;


--
-- Name: ci_application_history; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.ci_application_history (
    ci_application_history_id integer NOT NULL,
    ci_application_id integer NOT NULL,
    status_id integer,
    ci_application_snapshot jsonb,
    group_uuid character varying(36) NOT NULL,
    version integer DEFAULT 0 NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.ci_application_history OWNER TO lcfs;

--
-- Name: TABLE ci_application_history; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.ci_application_history IS 'Audit trail capturing snapshots of CI application state at each change';


--
-- Name: COLUMN ci_application_history.ci_application_history_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_history.ci_application_history_id IS 'Unique identifier for the history record';


--
-- Name: COLUMN ci_application_history.ci_application_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_history.ci_application_id IS 'CI application this history record belongs to';


--
-- Name: COLUMN ci_application_history.status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_history.status_id IS 'Status of the CI application at the time this history record was created';


--
-- Name: COLUMN ci_application_history.ci_application_snapshot; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_history.ci_application_snapshot IS 'Complete snapshot of the CI application at the time of change';


--
-- Name: COLUMN ci_application_history.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_history.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN ci_application_history.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_history.version IS 'Version number of the record';


--
-- Name: COLUMN ci_application_history.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_history.action_type IS 'Action type for this record';


--
-- Name: COLUMN ci_application_history.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_history.create_date IS 'Date and time (UTC) when the physical record was created.';


--
-- Name: COLUMN ci_application_history.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_history.update_date IS 'Date and time (UTC) when the physical record was updated.';


--
-- Name: COLUMN ci_application_history.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_history.create_user IS 'The user who created this record.';


--
-- Name: COLUMN ci_application_history.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_history.update_user IS 'The user who last updated this record.';


--
-- Name: ci_application_history_ci_application_history_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.ci_application_history_ci_application_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.ci_application_history_ci_application_history_id_seq OWNER TO lcfs;

--
-- Name: ci_application_history_ci_application_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.ci_application_history_ci_application_history_id_seq OWNED BY public.ci_application_history.ci_application_history_id;


--
-- Name: ci_application_internal_comment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.ci_application_internal_comment (
    ci_application_id integer NOT NULL,
    internal_comment_id integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.ci_application_internal_comment OWNER TO lcfs;

--
-- Name: TABLE ci_application_internal_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.ci_application_internal_comment IS 'Associates internal comments with a CI application.';


--
-- Name: COLUMN ci_application_internal_comment.ci_application_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_internal_comment.ci_application_id IS 'Foreign key to ci_application, part of the composite primary key.';


--
-- Name: COLUMN ci_application_internal_comment.internal_comment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_internal_comment.internal_comment_id IS 'Foreign key to internal_comment, part of the composite primary key.';


--
-- Name: COLUMN ci_application_internal_comment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_internal_comment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN ci_application_internal_comment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_internal_comment.update_date IS 'Date and time (UTC) when the physical record was updated in the database.';


--
-- Name: ci_application_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.ci_application_status (
    ci_application_status_id integer NOT NULL,
    status character varying(100) NOT NULL,
    description character varying(500),
    display_order integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.ci_application_status OWNER TO lcfs;

--
-- Name: TABLE ci_application_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.ci_application_status IS 'Lookup table for CI application workflow statuses';


--
-- Name: COLUMN ci_application_status.ci_application_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_status.ci_application_status_id IS 'Unique identifier for the CI application status';


--
-- Name: COLUMN ci_application_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_status.status IS 'Status value (e.g. Draft, Submitted, Completed, Withdrawn)';


--
-- Name: COLUMN ci_application_status.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_status.description IS 'Optional description of the status';


--
-- Name: COLUMN ci_application_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_status.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN ci_application_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_status.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN ci_application_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_status.update_date IS 'Date and time (UTC) when the physical record was updated in the database.';


--
-- Name: COLUMN ci_application_status.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_status.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN ci_application_status.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.ci_application_status.update_user IS 'The user who last updated this record in the database.';


--
-- Name: ci_application_status_ci_application_status_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.ci_application_status_ci_application_status_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.ci_application_status_ci_application_status_id_seq OWNER TO lcfs;

--
-- Name: ci_application_status_ci_application_status_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.ci_application_status_ci_application_status_id_seq OWNED BY public.ci_application_status.ci_application_status_id;


--
-- Name: comment_category; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.comment_category (
    comment_category_id integer NOT NULL,
    display_name character varying(100) NOT NULL,
    display_order integer DEFAULT 0 NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.comment_category OWNER TO lcfs;

--
-- Name: TABLE comment_category; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.comment_category IS 'Lookup table for Comment Log categories.';


--
-- Name: COLUMN comment_category.comment_category_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.comment_category.comment_category_id IS 'Primary key.';


--
-- Name: COLUMN comment_category.display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.comment_category.display_name IS 'Display label for Comment Log UI.';


--
-- Name: COLUMN comment_category.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.comment_category.display_order IS 'Display sort order.';


--
-- Name: comment_category_comment_category_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.comment_category_comment_category_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.comment_category_comment_category_id_seq OWNER TO lcfs;

--
-- Name: comment_category_comment_category_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.comment_category_comment_category_id_seq OWNED BY public.comment_category.comment_category_id;


--
-- Name: compliance_period; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.compliance_period (
    compliance_period_id integer NOT NULL,
    description character varying NOT NULL,
    display_order integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.compliance_period OWNER TO lcfs;

--
-- Name: TABLE compliance_period; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.compliance_period IS 'The compliance year associated with compliance reports and other related tables. The description field should be the year.';


--
-- Name: COLUMN compliance_period.compliance_period_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_period.compliance_period_id IS 'Unique identifier for the compliance period';


--
-- Name: COLUMN compliance_period.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_period.description IS 'Year description for the compliance period';


--
-- Name: COLUMN compliance_period.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_period.display_order IS 'Display order for the compliance period';


--
-- Name: COLUMN compliance_period.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_period.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN compliance_period.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_period.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN compliance_period.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_period.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN compliance_period.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_period.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN compliance_period.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_period.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: compliance_period_compliance_period_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.compliance_period_compliance_period_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.compliance_period_compliance_period_id_seq OWNER TO lcfs;

--
-- Name: compliance_period_compliance_period_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.compliance_period_compliance_period_id_seq OWNED BY public.compliance_period.compliance_period_id;


--
-- Name: compliance_report; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.compliance_report (
    compliance_report_id integer NOT NULL,
    compliance_period_id integer NOT NULL,
    organization_id integer NOT NULL,
    current_status_id integer,
    transaction_id integer,
    compliance_report_group_uuid character varying(36) NOT NULL,
    legacy_id integer,
    version integer NOT NULL,
    supplemental_initiator public.supplementalinitiatortype,
    reporting_frequency public.reportingfrequency NOT NULL,
    nickname character varying,
    supplemental_note character varying,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    assessment_statement character varying,
    assigned_analyst_id integer,
    is_non_assessment boolean DEFAULT false NOT NULL,
    is_renewable_fuel_exempted boolean DEFAULT false NOT NULL,
    is_low_carbon_fuel_exempted boolean DEFAULT false NOT NULL
);


ALTER TABLE public.compliance_report OWNER TO lcfs;

--
-- Name: TABLE compliance_report; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.compliance_report IS 'Main tracking table for all the sub-tables associated with a supplier''s compliance report';


--
-- Name: COLUMN compliance_report.compliance_report_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.compliance_report_id IS 'Unique identifier for the compliance report version';


--
-- Name: COLUMN compliance_report.compliance_period_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.compliance_period_id IS 'Foreign key to the compliance period';


--
-- Name: COLUMN compliance_report.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.organization_id IS 'Identifier for the organization';


--
-- Name: COLUMN compliance_report.current_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.current_status_id IS 'Identifier for the current compliance report status';


--
-- Name: COLUMN compliance_report.transaction_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.transaction_id IS 'Identifier for the transaction';


--
-- Name: COLUMN compliance_report.compliance_report_group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.compliance_report_group_uuid IS 'UUID that groups all versions of a compliance report';


--
-- Name: COLUMN compliance_report.legacy_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.legacy_id IS 'ID from TFRS if this is a transferred application, NULL otherwise';


--
-- Name: COLUMN compliance_report.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.version IS 'Version number of the compliance report';


--
-- Name: COLUMN compliance_report.supplemental_initiator; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.supplemental_initiator IS 'Indicates whether supplier or government initiated the supplemental';


--
-- Name: COLUMN compliance_report.reporting_frequency; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.reporting_frequency IS 'Reporting frequency';


--
-- Name: COLUMN compliance_report.nickname; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.nickname IS 'Nickname for the compliance report';


--
-- Name: COLUMN compliance_report.supplemental_note; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.supplemental_note IS 'Supplemental note for the compliance report';


--
-- Name: COLUMN compliance_report.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN compliance_report.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN compliance_report.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN compliance_report.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN compliance_report.assessment_statement; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.assessment_statement IS 'Assessment statement for the compliance report';


--
-- Name: COLUMN compliance_report.assigned_analyst_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.assigned_analyst_id IS 'Foreign key to user_profile for assigned analyst';


--
-- Name: COLUMN compliance_report.is_non_assessment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.is_non_assessment IS 'Flag indicating if report is not subject to assessment under the Low Carbon Fuels Act';


--
-- Name: COLUMN compliance_report.is_renewable_fuel_exempted; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.is_renewable_fuel_exempted IS 'Flag indicating exemption from the renewable fuel requirement';


--
-- Name: COLUMN compliance_report.is_low_carbon_fuel_exempted; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report.is_low_carbon_fuel_exempted IS 'Flag indicating exemption from the low carbon fuel requirement';


--
-- Name: compliance_report_charging_equipment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.compliance_report_charging_equipment (
    charging_equipment_compliance_id integer NOT NULL,
    charging_equipment_id integer NOT NULL,
    compliance_report_id integer NOT NULL,
    organization_id integer NOT NULL,
    kwh_usage double precision,
    compliance_notes text,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    supply_from_date timestamp without time zone NOT NULL,
    supply_to_date timestamp without time zone NOT NULL,
    compliance_report_group_uuid character varying(36) NOT NULL,
    charging_equipment_version integer NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    version integer DEFAULT 0 NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL
);


ALTER TABLE public.compliance_report_charging_equipment OWNER TO lcfs;

--
-- Name: TABLE compliance_report_charging_equipment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.compliance_report_charging_equipment IS 'Association between Charging Equipment, Compliance Report, and Organization with supply data';


--
-- Name: COLUMN compliance_report_charging_equipment.charging_equipment_compliance_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.charging_equipment_compliance_id IS 'Unique identifier for the charging equipment compliance association';


--
-- Name: COLUMN compliance_report_charging_equipment.charging_equipment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.charging_equipment_id IS 'Reference to charging equipment';


--
-- Name: COLUMN compliance_report_charging_equipment.compliance_report_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.compliance_report_id IS 'Reference to compliance report';


--
-- Name: COLUMN compliance_report_charging_equipment.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.organization_id IS 'Reference to organization';


--
-- Name: COLUMN compliance_report_charging_equipment.kwh_usage; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.kwh_usage IS 'kWh usage during the supply period (optional)';


--
-- Name: COLUMN compliance_report_charging_equipment.compliance_notes; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.compliance_notes IS 'Optional notes about compliance for this association';


--
-- Name: COLUMN compliance_report_charging_equipment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN compliance_report_charging_equipment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN compliance_report_charging_equipment.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN compliance_report_charging_equipment.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN compliance_report_charging_equipment.supply_from_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.supply_from_date IS 'Start date of the supply period';


--
-- Name: COLUMN compliance_report_charging_equipment.supply_to_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.supply_to_date IS 'End date of the supply period';


--
-- Name: COLUMN compliance_report_charging_equipment.compliance_report_group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.compliance_report_group_uuid IS 'UUID that groups all versions of a compliance report';


--
-- Name: COLUMN compliance_report_charging_equipment.charging_equipment_version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.charging_equipment_version IS 'Version of the referenced charging equipment when this record was created';


--
-- Name: COLUMN compliance_report_charging_equipment.is_active; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.is_active IS 'Indicates whether the reporting row is active for compliance';


--
-- Name: COLUMN compliance_report_charging_equipment.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.version IS 'Version number for this report-equipment association within its reporting group';


--
-- Name: COLUMN compliance_report_charging_equipment.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_charging_equipment.action_type IS 'Action type for this report-equipment association version';


--
-- Name: compliance_report_charging_eq_charging_equipment_compliance_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.compliance_report_charging_eq_charging_equipment_compliance_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.compliance_report_charging_eq_charging_equipment_compliance_seq OWNER TO lcfs;

--
-- Name: compliance_report_charging_eq_charging_equipment_compliance_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.compliance_report_charging_eq_charging_equipment_compliance_seq OWNED BY public.compliance_report_charging_equipment.charging_equipment_compliance_id;


--
-- Name: compliance_report_compliance_report_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.compliance_report_compliance_report_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.compliance_report_compliance_report_id_seq OWNER TO lcfs;

--
-- Name: compliance_report_compliance_report_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.compliance_report_compliance_report_id_seq OWNED BY public.compliance_report.compliance_report_id;


--
-- Name: compliance_report_document_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.compliance_report_document_association (
    compliance_report_id integer NOT NULL,
    document_id integer NOT NULL
);


ALTER TABLE public.compliance_report_document_association OWNER TO lcfs;

--
-- Name: compliance_report_history; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.compliance_report_history (
    compliance_report_history_id integer NOT NULL,
    compliance_report_id integer NOT NULL,
    status_id integer NOT NULL,
    user_profile_id integer,
    display_name character varying(255),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    is_return boolean DEFAULT false NOT NULL
);


ALTER TABLE public.compliance_report_history OWNER TO lcfs;

--
-- Name: TABLE compliance_report_history; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.compliance_report_history IS 'Tracks status changes of compliance reports';


--
-- Name: COLUMN compliance_report_history.compliance_report_history_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_history.compliance_report_history_id IS 'Unique identifier for the compliance report history';


--
-- Name: COLUMN compliance_report_history.compliance_report_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_history.compliance_report_id IS 'Foreign key to the compliance report';


--
-- Name: COLUMN compliance_report_history.status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_history.status_id IS 'Foreign key to the compliance report status';


--
-- Name: COLUMN compliance_report_history.user_profile_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_history.user_profile_id IS 'Identifier for the user associated with the status change';


--
-- Name: COLUMN compliance_report_history.display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_history.display_name IS 'Display name for the compliance report history';


--
-- Name: COLUMN compliance_report_history.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_history.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN compliance_report_history.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_history.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN compliance_report_history.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_history.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN compliance_report_history.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_history.update_user IS 'The user who last updated this record in the database.';


--
-- Name: compliance_report_history_compliance_report_history_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.compliance_report_history_compliance_report_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.compliance_report_history_compliance_report_history_id_seq OWNER TO lcfs;

--
-- Name: compliance_report_history_compliance_report_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.compliance_report_history_compliance_report_history_id_seq OWNED BY public.compliance_report_history.compliance_report_history_id;


--
-- Name: compliance_report_internal_comment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.compliance_report_internal_comment (
    compliance_report_id integer NOT NULL,
    internal_comment_id integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    compliance_report_group_uuid character varying(36)
);


ALTER TABLE public.compliance_report_internal_comment OWNER TO lcfs;

--
-- Name: TABLE compliance_report_internal_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.compliance_report_internal_comment IS 'Associates internal comments with compliance report.';


--
-- Name: COLUMN compliance_report_internal_comment.compliance_report_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_internal_comment.compliance_report_id IS 'Foreign key to compliance_report, part of the composite primary key.';


--
-- Name: COLUMN compliance_report_internal_comment.internal_comment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_internal_comment.internal_comment_id IS 'Foreign key to internal_comment, part of the composite primary key.';


--
-- Name: COLUMN compliance_report_internal_comment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_internal_comment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN compliance_report_internal_comment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_internal_comment.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN compliance_report_internal_comment.compliance_report_group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_internal_comment.compliance_report_group_uuid IS 'Denormalized for grouping comments across report versions.';


--
-- Name: compliance_report_organization_snapshot; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.compliance_report_organization_snapshot (
    organization_snapshot_id integer NOT NULL,
    compliance_report_id integer,
    name character varying(500),
    operating_name character varying(500),
    email character varying(255),
    phone character varying(50),
    service_address character varying(500),
    head_office_address character varying(500),
    is_edited boolean NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    records_address character varying(500),
    latitude double precision,
    longitude double precision,
    contact_name character varying(500)
);


ALTER TABLE public.compliance_report_organization_snapshot OWNER TO lcfs;

--
-- Name: TABLE compliance_report_organization_snapshot; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.compliance_report_organization_snapshot IS 'Contains organization snapshots that are attached to each compliance report for audit purposes.';


--
-- Name: COLUMN compliance_report_organization_snapshot.organization_snapshot_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.organization_snapshot_id IS 'Unique identifier for the organization';


--
-- Name: COLUMN compliance_report_organization_snapshot.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.name IS 'Organization''s legal name';


--
-- Name: COLUMN compliance_report_organization_snapshot.operating_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.operating_name IS 'Organization''s Operating name';


--
-- Name: COLUMN compliance_report_organization_snapshot.email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.email IS 'Organization''s email address';


--
-- Name: COLUMN compliance_report_organization_snapshot.phone; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.phone IS 'Organization''s phone number';


--
-- Name: COLUMN compliance_report_organization_snapshot.service_address; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.service_address IS 'Organization''s address in BC';


--
-- Name: COLUMN compliance_report_organization_snapshot.head_office_address; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.head_office_address IS 'Organization''s address in BC';


--
-- Name: COLUMN compliance_report_organization_snapshot.is_edited; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.is_edited IS 'Organization''s address for Postal Service';


--
-- Name: COLUMN compliance_report_organization_snapshot.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN compliance_report_organization_snapshot.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN compliance_report_organization_snapshot.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN compliance_report_organization_snapshot.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN compliance_report_organization_snapshot.records_address; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.records_address IS 'Organization''s address in BC where records are maintained.';


--
-- Name: COLUMN compliance_report_organization_snapshot.latitude; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.latitude IS 'Latitude coordinate for mapping (from records_address, service_address, or head_office_address)';


--
-- Name: COLUMN compliance_report_organization_snapshot.longitude; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.longitude IS 'Longitude coordinate for mapping (from records_address, service_address, or head_office_address)';


--
-- Name: COLUMN compliance_report_organization_snapshot.contact_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_organization_snapshot.contact_name IS 'Organization''s contact name';


--
-- Name: compliance_report_organization_sna_organization_snapshot_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.compliance_report_organization_sna_organization_snapshot_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.compliance_report_organization_sna_organization_snapshot_id_seq OWNER TO lcfs;

--
-- Name: compliance_report_organization_sna_organization_snapshot_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.compliance_report_organization_sna_organization_snapshot_id_seq OWNED BY public.compliance_report_organization_snapshot.organization_snapshot_id;


--
-- Name: compliance_report_penalty_status_history; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.compliance_report_penalty_status_history (
    penalty_status_history_id integer NOT NULL,
    summary_id integer NOT NULL,
    compliance_report_group_uuid character varying(36) NOT NULL,
    version integer NOT NULL,
    line integer NOT NULL,
    field_name character varying(50) NOT NULL,
    previous_value boolean,
    new_value boolean,
    user_profile_id integer,
    display_name character varying(255),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.compliance_report_penalty_status_history OWNER TO lcfs;

--
-- Name: TABLE compliance_report_penalty_status_history; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.compliance_report_penalty_status_history IS 'Tracks invoice and payment status changes for compliance report penalties.';


--
-- Name: COLUMN compliance_report_penalty_status_history.penalty_status_history_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.penalty_status_history_id IS 'Unique identifier for the penalty status history record.';


--
-- Name: COLUMN compliance_report_penalty_status_history.summary_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.summary_id IS 'Summary row group where the penalty status changed.';


--
-- Name: COLUMN compliance_report_penalty_status_history.compliance_report_group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.compliance_report_group_uuid IS 'Compliance report group UUID where the penalty status changed.';


--
-- Name: COLUMN compliance_report_penalty_status_history.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.version IS 'Compliance report version where the penalty status changed.';


--
-- Name: COLUMN compliance_report_penalty_status_history.line; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.line IS 'Penalty summary line updated. Expected values are 11 or 21.';


--
-- Name: COLUMN compliance_report_penalty_status_history.field_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.field_name IS 'Status field updated, such as invoice_sent or payment_received.';


--
-- Name: COLUMN compliance_report_penalty_status_history.previous_value; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.previous_value IS 'Status value before the update.';


--
-- Name: COLUMN compliance_report_penalty_status_history.new_value; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.new_value IS 'Status value after the update.';


--
-- Name: COLUMN compliance_report_penalty_status_history.user_profile_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.user_profile_id IS 'User who changed the penalty status.';


--
-- Name: COLUMN compliance_report_penalty_status_history.display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.display_name IS 'Display name for the user who changed the penalty status.';


--
-- Name: COLUMN compliance_report_penalty_status_history.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN compliance_report_penalty_status_history.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.update_date IS 'Date and time (UTC) when the physical record was updated in the database.';


--
-- Name: COLUMN compliance_report_penalty_status_history.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN compliance_report_penalty_status_history.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_penalty_status_history.update_user IS 'The user who last updated this record in the database.';


--
-- Name: compliance_report_penalty_status__penalty_status_history_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.compliance_report_penalty_status__penalty_status_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.compliance_report_penalty_status__penalty_status_history_id_seq OWNER TO lcfs;

--
-- Name: compliance_report_penalty_status__penalty_status_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.compliance_report_penalty_status__penalty_status_history_id_seq OWNED BY public.compliance_report_penalty_status_history.penalty_status_history_id;


--
-- Name: compliance_report_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.compliance_report_status (
    compliance_report_status_id integer NOT NULL,
    display_order integer,
    status public.compliancereportstatusenum NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.compliance_report_status OWNER TO lcfs;

--
-- Name: TABLE compliance_report_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.compliance_report_status IS 'Lookup table for compliance reports status';


--
-- Name: COLUMN compliance_report_status.compliance_report_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_status.compliance_report_status_id IS 'Unique identifier for the compliance report status';


--
-- Name: COLUMN compliance_report_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_status.display_order IS 'Display order for the compliance report status';


--
-- Name: COLUMN compliance_report_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_status.status IS 'Status of the compliance report';


--
-- Name: COLUMN compliance_report_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_status.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN compliance_report_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_status.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN compliance_report_status.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_status.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN compliance_report_status.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_status.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN compliance_report_status.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_status.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: compliance_report_status_compliance_report_status_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.compliance_report_status_compliance_report_status_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.compliance_report_status_compliance_report_status_id_seq OWNER TO lcfs;

--
-- Name: compliance_report_status_compliance_report_status_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.compliance_report_status_compliance_report_status_id_seq OWNED BY public.compliance_report_status.compliance_report_status_id;


--
-- Name: compliance_report_summary; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.compliance_report_summary (
    summary_id integer NOT NULL,
    compliance_report_id integer,
    quarter integer,
    is_locked boolean,
    line_1_fossil_derived_base_fuel_gasoline double precision NOT NULL,
    line_1_fossil_derived_base_fuel_diesel double precision NOT NULL,
    line_1_fossil_derived_base_fuel_jet_fuel double precision NOT NULL,
    line_2_eligible_renewable_fuel_supplied_gasoline double precision NOT NULL,
    line_2_eligible_renewable_fuel_supplied_diesel double precision NOT NULL,
    line_2_eligible_renewable_fuel_supplied_jet_fuel double precision NOT NULL,
    line_3_total_tracked_fuel_supplied_gasoline double precision NOT NULL,
    line_3_total_tracked_fuel_supplied_diesel double precision NOT NULL,
    line_3_total_tracked_fuel_supplied_jet_fuel double precision NOT NULL,
    line_4_eligible_renewable_fuel_required_gasoline double precision NOT NULL,
    line_4_eligible_renewable_fuel_required_diesel double precision NOT NULL,
    line_4_eligible_renewable_fuel_required_jet_fuel double precision NOT NULL,
    line_5_net_notionally_transferred_gasoline double precision NOT NULL,
    line_5_net_notionally_transferred_diesel double precision NOT NULL,
    line_5_net_notionally_transferred_jet_fuel double precision NOT NULL,
    line_6_renewable_fuel_retained_gasoline double precision NOT NULL,
    line_6_renewable_fuel_retained_diesel double precision NOT NULL,
    line_6_renewable_fuel_retained_jet_fuel double precision NOT NULL,
    line_7_previously_retained_gasoline double precision NOT NULL,
    line_7_previously_retained_diesel double precision NOT NULL,
    line_7_previously_retained_jet_fuel double precision NOT NULL,
    line_8_obligation_deferred_gasoline double precision NOT NULL,
    line_8_obligation_deferred_diesel double precision NOT NULL,
    line_8_obligation_deferred_jet_fuel double precision NOT NULL,
    line_9_obligation_added_gasoline double precision NOT NULL,
    line_9_obligation_added_diesel double precision NOT NULL,
    line_9_obligation_added_jet_fuel double precision NOT NULL,
    line_10_net_renewable_fuel_supplied_gasoline double precision NOT NULL,
    line_10_net_renewable_fuel_supplied_diesel double precision NOT NULL,
    line_10_net_renewable_fuel_supplied_jet_fuel double precision NOT NULL,
    line_11_non_compliance_penalty_gasoline double precision,
    line_11_non_compliance_penalty_diesel double precision,
    line_11_non_compliance_penalty_jet_fuel double precision,
    line_12_low_carbon_fuel_required double precision NOT NULL,
    line_13_low_carbon_fuel_supplied double precision NOT NULL,
    line_14_low_carbon_fuel_surplus double precision NOT NULL,
    line_15_banked_units_used double precision NOT NULL,
    line_16_banked_units_remaining double precision NOT NULL,
    line_17_non_banked_units_used double precision NOT NULL,
    line_18_units_to_be_banked double precision NOT NULL,
    line_19_units_to_be_exported double precision NOT NULL,
    line_20_surplus_deficit_units double precision NOT NULL,
    line_21_surplus_deficit_ratio double precision NOT NULL,
    line_22_compliance_units_issued double precision NOT NULL,
    line_11_fossil_derived_base_fuel_gasoline double precision NOT NULL,
    line_11_fossil_derived_base_fuel_diesel double precision NOT NULL,
    line_11_fossil_derived_base_fuel_jet_fuel double precision NOT NULL,
    line_11_fossil_derived_base_fuel_total double precision NOT NULL,
    line_21_non_compliance_penalty_payable double precision NOT NULL,
    total_non_compliance_penalty_payable double precision NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    early_issuance_credits_q1 integer,
    early_issuance_credits_q2 integer,
    early_issuance_credits_q3 integer,
    early_issuance_credits_q4 integer,
    penalty_override_enabled boolean DEFAULT false NOT NULL,
    renewable_penalty_override double precision,
    low_carbon_penalty_override double precision,
    penalty_override_date timestamp with time zone,
    penalty_override_user integer,
    historical_snapshot jsonb,
    line_11_invoice_sent boolean DEFAULT false NOT NULL,
    line_11_payment_received boolean DEFAULT false NOT NULL,
    line_21_invoice_sent boolean DEFAULT false NOT NULL,
    line_21_payment_received boolean DEFAULT false NOT NULL,
    supplemental_renewable_initialized boolean DEFAULT false NOT NULL
);


ALTER TABLE public.compliance_report_summary OWNER TO lcfs;

--
-- Name: TABLE compliance_report_summary; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.compliance_report_summary IS 'Summary of all compliance calculations displaying the compliance units over a compliance period';


--
-- Name: COLUMN compliance_report_summary.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN compliance_report_summary.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN compliance_report_summary.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN compliance_report_summary.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN compliance_report_summary.penalty_override_enabled; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.penalty_override_enabled IS 'Whether penalty override is enabled (checkbox state)';


--
-- Name: COLUMN compliance_report_summary.renewable_penalty_override; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.renewable_penalty_override IS 'Director override value for Line 11 renewable fuel penalty';


--
-- Name: COLUMN compliance_report_summary.low_carbon_penalty_override; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.low_carbon_penalty_override IS 'Director override value for Line 21 low carbon fuel penalty';


--
-- Name: COLUMN compliance_report_summary.penalty_override_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.penalty_override_date IS 'Timestamp when penalty was last overridden';


--
-- Name: COLUMN compliance_report_summary.penalty_override_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.penalty_override_user IS 'User who made the penalty override';


--
-- Name: COLUMN compliance_report_summary.historical_snapshot; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.historical_snapshot IS 'Contains historical data from pre-2024 TFRS system for data retention and analysis purposes.';


--
-- Name: COLUMN compliance_report_summary.line_11_invoice_sent; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.line_11_invoice_sent IS 'Invoice sent status for renewable fuel target non-compliance penalty.';


--
-- Name: COLUMN compliance_report_summary.line_11_payment_received; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.line_11_payment_received IS 'Payment received status for renewable fuel target non-compliance penalty.';


--
-- Name: COLUMN compliance_report_summary.line_21_invoice_sent; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.line_21_invoice_sent IS 'Invoice sent status for low carbon fuel target non-compliance penalty.';


--
-- Name: COLUMN compliance_report_summary.line_21_payment_received; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.compliance_report_summary.line_21_payment_received IS 'Payment received status for low carbon fuel target non-compliance penalty.';


--
-- Name: compliance_report_summary_summary_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.compliance_report_summary_summary_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.compliance_report_summary_summary_id_seq OWNER TO lcfs;

--
-- Name: compliance_report_summary_summary_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.compliance_report_summary_summary_id_seq OWNED BY public.compliance_report_summary.summary_id;


--
-- Name: credit_market_audit_log; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.credit_market_audit_log (
    credit_market_audit_log_id integer NOT NULL,
    organization_id integer NOT NULL,
    credits_to_sell integer DEFAULT 0 NOT NULL,
    credit_market_is_seller boolean DEFAULT false NOT NULL,
    credit_market_is_buyer boolean DEFAULT false NOT NULL,
    contact_person character varying(500),
    phone character varying(50),
    email character varying(255),
    changed_by character varying(255),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    display_in_credit_market boolean DEFAULT false NOT NULL,
    action character varying(20),
    changes jsonb
);


ALTER TABLE public.credit_market_audit_log OWNER TO lcfs;

--
-- Name: TABLE credit_market_audit_log; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.credit_market_audit_log IS 'Captures historical snapshots of credit trading market listings after each change.';


--
-- Name: COLUMN credit_market_audit_log.credit_market_audit_log_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.credit_market_audit_log_id IS 'Unique identifier for each credit market audit log entry.';


--
-- Name: COLUMN credit_market_audit_log.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.organization_id IS 'Organization associated with the credit market listing change.';


--
-- Name: COLUMN credit_market_audit_log.credits_to_sell; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.credits_to_sell IS 'Credits to sell at the time of the change.';


--
-- Name: COLUMN credit_market_audit_log.credit_market_is_seller; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.credit_market_is_seller IS 'Whether the organization was marked as seller.';


--
-- Name: COLUMN credit_market_audit_log.credit_market_is_buyer; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.credit_market_is_buyer IS 'Whether the organization was marked as buyer.';


--
-- Name: COLUMN credit_market_audit_log.contact_person; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.contact_person IS 'Credit market contact person name.';


--
-- Name: COLUMN credit_market_audit_log.phone; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.phone IS 'Credit market contact phone.';


--
-- Name: COLUMN credit_market_audit_log.email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.email IS 'Credit market contact email.';


--
-- Name: COLUMN credit_market_audit_log.changed_by; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.changed_by IS 'BCeID/IDIR username that performed the listing change.';


--
-- Name: COLUMN credit_market_audit_log.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN credit_market_audit_log.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN credit_market_audit_log.display_in_credit_market; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.display_in_credit_market IS 'Whether the listing was displayed in the credit market after the change.';


--
-- Name: COLUMN credit_market_audit_log.action; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.action IS 'Type of listing change: Added, Updated or Removed.';


--
-- Name: COLUMN credit_market_audit_log.changes; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.credit_market_audit_log.changes IS 'Field-level diff of the change: {field: {from, to}}.';


--
-- Name: credit_market_audit_log_credit_market_audit_log_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.credit_market_audit_log_credit_market_audit_log_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.credit_market_audit_log_credit_market_audit_log_id_seq OWNER TO lcfs;

--
-- Name: credit_market_audit_log_credit_market_audit_log_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.credit_market_audit_log_credit_market_audit_log_id_seq OWNED BY public.credit_market_audit_log.credit_market_audit_log_id;


--
-- Name: da_eoc_information_request; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.da_eoc_information_request (
    da_eoc_information_request_id integer NOT NULL,
    da_eoc_submission_id integer NOT NULL,
    evidence_requirement_id integer NOT NULL,
    status character varying(50) DEFAULT 'Requested'::character varying NOT NULL,
    missing_information text NOT NULL,
    requested_by_user_id integer NOT NULL,
    requested_at timestamp with time zone DEFAULT now() NOT NULL,
    review_snapshot jsonb,
    previous_response jsonb,
    response jsonb,
    submitted_by_user_id integer,
    submitted_at timestamp with time zone,
    documents jsonb,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    CONSTRAINT ck_da_eoc_information_request_status CHECK (((status)::text = ANY ((ARRAY['Requested'::character varying, 'Submitted'::character varying, 'Superseded'::character varying, 'Withdrawn'::character varying])::text[])))
);


ALTER TABLE public.da_eoc_information_request OWNER TO lcfs;

--
-- Name: TABLE da_eoc_information_request; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.da_eoc_information_request IS 'Requests for additional information on one EOC of a DA/EOC submission, with the proponent''s answers (#5545).';


--
-- Name: COLUMN da_eoc_information_request.da_eoc_submission_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_information_request.da_eoc_submission_id IS 'The submitted DA/EOC submission the request was raised on';


--
-- Name: COLUMN da_eoc_information_request.evidence_requirement_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_information_request.evidence_requirement_id IS 'The EOC the request is for';


--
-- Name: COLUMN da_eoc_information_request.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_information_request.status IS 'Requested | Submitted | Superseded | Withdrawn';


--
-- Name: COLUMN da_eoc_information_request.missing_information; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_information_request.missing_information IS 'The analyst''s Missing information text, as sent';


--
-- Name: COLUMN da_eoc_information_request.requested_by_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_information_request.requested_by_user_id IS 'The analyst who requested the information';


--
-- Name: COLUMN da_eoc_information_request.requested_at; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_information_request.requested_at IS 'When the information was requested';


--
-- Name: COLUMN da_eoc_information_request.review_snapshot; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_information_request.review_snapshot IS 'The EOC''s analyst review when the request was made';


--
-- Name: COLUMN da_eoc_information_request.previous_response; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_information_request.previous_response IS 'The EOC''s response before this cycle';


--
-- Name: COLUMN da_eoc_information_request.response; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_information_request.response IS 'The proponent''s response: a working copy while Requested, then final';


--
-- Name: COLUMN da_eoc_information_request.submitted_by_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_information_request.submitted_by_user_id IS 'The proponent who submitted the additional information';


--
-- Name: COLUMN da_eoc_information_request.submitted_at; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_information_request.submitted_at IS 'When the additional information was submitted';


--
-- Name: COLUMN da_eoc_information_request.documents; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_information_request.documents IS 'The files submitted with the additional information';


--
-- Name: da_eoc_information_request_da_eoc_information_request_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.da_eoc_information_request_da_eoc_information_request_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.da_eoc_information_request_da_eoc_information_request_id_seq OWNER TO lcfs;

--
-- Name: da_eoc_information_request_da_eoc_information_request_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.da_eoc_information_request_da_eoc_information_request_id_seq OWNED BY public.da_eoc_information_request.da_eoc_information_request_id;


--
-- Name: da_eoc_information_request_document_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.da_eoc_information_request_document_association (
    da_eoc_information_request_id integer NOT NULL,
    document_id integer NOT NULL
);


ALTER TABLE public.da_eoc_information_request_document_association OWNER TO lcfs;

--
-- Name: da_eoc_submission; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.da_eoc_submission (
    da_eoc_submission_id integer NOT NULL,
    designated_action_id integer NOT NULL,
    organization_id integer NOT NULL,
    status character varying(50) DEFAULT 'Draft'::character varying NOT NULL,
    summary_of_work_completed text,
    how_evidence_meets_agreement_requirements text,
    exceptions_limitations_and_context text,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    evidence_responses jsonb,
    CONSTRAINT ck_da_eoc_submission_status CHECK (((status)::text = ANY ((ARRAY['Draft'::character varying, 'Submitted'::character varying, 'Recommended by analyst'::character varying, 'Recommended by manager'::character varying, 'Approved'::character varying, 'Rejected'::character varying])::text[])))
);


ALTER TABLE public.da_eoc_submission OWNER TO lcfs;

--
-- Name: TABLE da_eoc_submission; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.da_eoc_submission IS 'Independent DA/EOC submissions; the IA is reached through the designated action.';


--
-- Name: da_eoc_submission_da_eoc_submission_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.da_eoc_submission_da_eoc_submission_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.da_eoc_submission_da_eoc_submission_id_seq OWNER TO lcfs;

--
-- Name: da_eoc_submission_da_eoc_submission_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.da_eoc_submission_da_eoc_submission_id_seq OWNED BY public.da_eoc_submission.da_eoc_submission_id;


--
-- Name: da_eoc_submission_document_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.da_eoc_submission_document_association (
    da_eoc_submission_id integer NOT NULL,
    document_id integer NOT NULL
);


ALTER TABLE public.da_eoc_submission_document_association OWNER TO lcfs;

--
-- Name: da_eoc_submission_history; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.da_eoc_submission_history (
    da_eoc_submission_history_id integer NOT NULL,
    da_eoc_submission_id integer NOT NULL,
    event character varying(100) NOT NULL,
    status character varying(50),
    sub_status character varying(100),
    user_profile_id integer,
    snapshot jsonb,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    CONSTRAINT ck_da_eoc_submission_history_sub_status CHECK (((sub_status IS NULL) OR (((event)::text = 'SUB_STATUS_CHANGE'::text) AND ((sub_status)::text = ANY ((ARRAY['Assigned'::character varying, 'Under Review'::character varying, 'Information requested'::character varying, 'Information updated'::character varying])::text[])))))
);


ALTER TABLE public.da_eoc_submission_history OWNER TO lcfs;

--
-- Name: COLUMN da_eoc_submission_history.sub_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_submission_history.sub_status IS 'For SUB_STATUS_CHANGE events: new internal state, or NULL to clear it';


--
-- Name: COLUMN da_eoc_submission_history.snapshot; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.da_eoc_submission_history.snapshot IS 'Event details or submission content snapshot';


--
-- Name: da_eoc_submission_history_da_eoc_submission_history_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.da_eoc_submission_history_da_eoc_submission_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.da_eoc_submission_history_da_eoc_submission_history_id_seq OWNER TO lcfs;

--
-- Name: da_eoc_submission_history_da_eoc_submission_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.da_eoc_submission_history_da_eoc_submission_history_id_seq OWNED BY public.da_eoc_submission_history.da_eoc_submission_history_id;


--
-- Name: default_carbon_intensity; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.default_carbon_intensity (
    default_carbon_intensity_id integer NOT NULL,
    compliance_period_id integer NOT NULL,
    fuel_type_id integer NOT NULL,
    default_carbon_intensity numeric(10,2) NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying(500),
    update_user character varying(500),
    effective_date date NOT NULL,
    effective_status boolean DEFAULT true NOT NULL,
    expiration_date date NOT NULL
);


ALTER TABLE public.default_carbon_intensity OWNER TO lcfs;

--
-- Name: COLUMN default_carbon_intensity.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.default_carbon_intensity.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN default_carbon_intensity.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.default_carbon_intensity.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN default_carbon_intensity.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.default_carbon_intensity.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: default_carbon_intensity_default_carbon_intensity_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.default_carbon_intensity_default_carbon_intensity_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.default_carbon_intensity_default_carbon_intensity_id_seq OWNER TO lcfs;

--
-- Name: default_carbon_intensity_default_carbon_intensity_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.default_carbon_intensity_default_carbon_intensity_id_seq OWNED BY public.default_carbon_intensity.default_carbon_intensity_id;


--
-- Name: designated_action; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.designated_action (
    designated_action_id integer NOT NULL,
    initiative_agreement_id integer NOT NULL,
    action_number integer NOT NULL,
    name character varying(500) NOT NULL,
    description text,
    specified_date date,
    completed_date date,
    determination_date date,
    credit_allocation bigint DEFAULT 0 NOT NULL,
    recommended_credits bigint,
    current_status_id integer NOT NULL,
    determination character varying(100),
    assigned_analyst_id integer,
    transaction_id integer,
    group_uuid character varying(36) DEFAULT (gen_random_uuid())::text NOT NULL,
    version integer DEFAULT 0 NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    pending_change_order_id integer
);


ALTER TABLE public.designated_action OWNER TO lcfs;

--
-- Name: TABLE designated_action; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.designated_action IS 'Designated actions defined in Schedule B of an initiative agreement: milestones with credit allocations, completion and determination tracking.';


--
-- Name: COLUMN designated_action.designated_action_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.designated_action_id IS 'Unique identifier for the designated action';


--
-- Name: COLUMN designated_action.initiative_agreement_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.initiative_agreement_id IS 'Parent initiative agreement';


--
-- Name: COLUMN designated_action.action_number; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.action_number IS 'Action number within the agreement; displayed as DA{n}-IA{agreement id}';


--
-- Name: COLUMN designated_action.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.name IS 'Designated action name/title';


--
-- Name: COLUMN designated_action.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.description IS 'Detailed description of the designated action';


--
-- Name: COLUMN designated_action.specified_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.specified_date IS 'Specified completion date from Schedule B';


--
-- Name: COLUMN designated_action.completed_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.completed_date IS 'Actual completion date';


--
-- Name: COLUMN designated_action.determination_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.determination_date IS 'Date the determination was made';


--
-- Name: COLUMN designated_action.credit_allocation; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.credit_allocation IS 'Compliance units allocated to this action (''up to'' amount)';


--
-- Name: COLUMN designated_action.recommended_credits; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.recommended_credits IS 'Compliance units the analyst recommends issuing for this action. NULL until a recommendation is made — 0 is itself a meaningful recommendation. Bounded by credit_allocation at the API layer.';


--
-- Name: COLUMN designated_action.current_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.current_status_id IS 'Current workflow status';


--
-- Name: COLUMN designated_action.determination; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.determination IS 'Determination result (e.g. Compliant, Non-Compliant, Waived); validated at the API layer';


--
-- Name: COLUMN designated_action.assigned_analyst_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.assigned_analyst_id IS 'IDIR analyst assigned to this designated action';


--
-- Name: COLUMN designated_action.transaction_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.transaction_id IS 'Ledger transaction created when credits were issued for this action; set by consolidation of legacy award records and by future issuance on director approval';


--
-- Name: COLUMN designated_action.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN designated_action.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.version IS 'Version number of the record';


--
-- Name: COLUMN designated_action.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.action_type IS 'Action type for this record';


--
-- Name: COLUMN designated_action.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN designated_action.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN designated_action.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN designated_action.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN designated_action.pending_change_order_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action.pending_change_order_id IS 'Change order that added this designated action, while it is not part of the accepted package. NULL for every accepted designated action; acceptance clears it (#5555).';


--
-- Name: designated_action_designated_action_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.designated_action_designated_action_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.designated_action_designated_action_id_seq OWNER TO lcfs;

--
-- Name: designated_action_designated_action_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.designated_action_designated_action_id_seq OWNED BY public.designated_action.designated_action_id;


--
-- Name: designated_action_document_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.designated_action_document_association (
    designated_action_id integer NOT NULL,
    document_id integer NOT NULL
);


ALTER TABLE public.designated_action_document_association OWNER TO lcfs;

--
-- Name: TABLE designated_action_document_association; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.designated_action_document_association IS 'Associates documents with designated actions; documents attach to a concrete action row and follow the group across change orders in queries.';


--
-- Name: designated_action_history; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.designated_action_history (
    designated_action_history_id integer NOT NULL,
    designated_action_id integer NOT NULL,
    designated_action_group_uuid character varying(36),
    event character varying(100) NOT NULL,
    status_id integer,
    user_profile_id integer,
    display_name character varying(255),
    snapshot jsonb,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.designated_action_history OWNER TO lcfs;

--
-- Name: TABLE designated_action_history; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.designated_action_history IS 'Append-only history of designated action events: status changes, analyst assignment, recommendations, reviews, change orders and credit issuance.';


--
-- Name: COLUMN designated_action_history.designated_action_history_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_history.designated_action_history_id IS 'Unique identifier for the history record';


--
-- Name: COLUMN designated_action_history.designated_action_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_history.designated_action_id IS 'Designated action this event belongs to';


--
-- Name: COLUMN designated_action_history.designated_action_group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_history.designated_action_group_uuid IS 'Denormalized designated_action.group_uuid so history survives change-order version rows. Populated by the writer.';


--
-- Name: COLUMN designated_action_history.event; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_history.event IS 'What happened, e.g. STATUS_CHANGE, ANALYST_ASSIGNED, CREDITS_RECOMMENDED, CREDITS_ISSUED';


--
-- Name: COLUMN designated_action_history.status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_history.status_id IS 'Status the action moved into, for STATUS_CHANGE events. Nullable so non-status events need no status.';


--
-- Name: COLUMN designated_action_history.user_profile_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_history.user_profile_id IS 'User who caused the event; NULL for system events';


--
-- Name: COLUMN designated_action_history.display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_history.display_name IS 'Denormalized actor name for display';


--
-- Name: COLUMN designated_action_history.snapshot; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_history.snapshot IS 'Event-specific payload (e.g. credits recommended, reason)';


--
-- Name: COLUMN designated_action_history.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_history.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN designated_action_history.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_history.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN designated_action_history.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_history.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN designated_action_history.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_history.update_user IS 'The user who last updated this record in the database.';


--
-- Name: designated_action_history_designated_action_history_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.designated_action_history_designated_action_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.designated_action_history_designated_action_history_id_seq OWNER TO lcfs;

--
-- Name: designated_action_history_designated_action_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.designated_action_history_designated_action_history_id_seq OWNED BY public.designated_action_history.designated_action_history_id;


--
-- Name: designated_action_internal_comment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.designated_action_internal_comment (
    designated_action_id integer NOT NULL,
    internal_comment_id integer NOT NULL,
    designated_action_group_uuid character varying(36),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.designated_action_internal_comment OWNER TO lcfs;

--
-- Name: TABLE designated_action_internal_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.designated_action_internal_comment IS 'Associates internal comments with a designated action.';


--
-- Name: COLUMN designated_action_internal_comment.designated_action_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_internal_comment.designated_action_id IS 'Foreign key to designated_action, part of the composite primary key.';


--
-- Name: COLUMN designated_action_internal_comment.internal_comment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_internal_comment.internal_comment_id IS 'Foreign key to internal_comment, part of the composite primary key.';


--
-- Name: COLUMN designated_action_internal_comment.designated_action_group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_internal_comment.designated_action_group_uuid IS 'Denormalized designated_action.group_uuid so comments stay grouped across change-order versions.';


--
-- Name: COLUMN designated_action_internal_comment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_internal_comment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN designated_action_internal_comment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_internal_comment.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: designated_action_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.designated_action_status (
    designated_action_status_id integer NOT NULL,
    status character varying(100) NOT NULL,
    description character varying(500),
    display_order integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.designated_action_status OWNER TO lcfs;

--
-- Name: TABLE designated_action_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.designated_action_status IS 'Lookup table for designated action workflow statuses';


--
-- Name: COLUMN designated_action_status.designated_action_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_status.designated_action_status_id IS 'Unique identifier for the designated action status';


--
-- Name: COLUMN designated_action_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_status.status IS 'Status value (e.g. Not started, Underway, Approved)';


--
-- Name: COLUMN designated_action_status.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_status.description IS 'Optional description of the status';


--
-- Name: COLUMN designated_action_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_status.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN designated_action_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_status.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN designated_action_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_status.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN designated_action_status.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_status.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN designated_action_status.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_status.update_user IS 'The user who last updated this record in the database.';


--
-- Name: designated_action_status_designated_action_status_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.designated_action_status_designated_action_status_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.designated_action_status_designated_action_status_id_seq OWNER TO lcfs;

--
-- Name: designated_action_status_designated_action_status_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.designated_action_status_designated_action_status_id_seq OWNED BY public.designated_action_status.designated_action_status_id;


--
-- Name: designated_action_version; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.designated_action_version (
    designated_action_version_id integer NOT NULL,
    designated_action_id integer NOT NULL,
    name character varying(500) NOT NULL,
    description text,
    specified_date date,
    credit_allocation bigint NOT NULL,
    version integer NOT NULL,
    action_type public.actiontypeenum NOT NULL,
    change_order_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.designated_action_version OWNER TO lcfs;

--
-- Name: TABLE designated_action_version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.designated_action_version IS 'Versions of a designated action''s terms, written only when a change order changes them (#5555). Workflow state is not versioned.';


--
-- Name: COLUMN designated_action_version.designated_action_version_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.designated_action_version_id IS 'Unique identifier for the version';


--
-- Name: COLUMN designated_action_version.designated_action_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.designated_action_id IS 'Record this is a version of';


--
-- Name: COLUMN designated_action_version.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.name IS 'Designated action name';


--
-- Name: COLUMN designated_action_version.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.description IS 'Description';


--
-- Name: COLUMN designated_action_version.specified_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.specified_date IS 'Date for completion';


--
-- Name: COLUMN designated_action_version.credit_allocation; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.credit_allocation IS 'Compliance units to be issued';


--
-- Name: COLUMN designated_action_version.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.version IS 'Version number of the record: 0 is the record before its first change order, each change order that touches it adds one';


--
-- Name: COLUMN designated_action_version.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.action_type IS 'CREATE, UPDATE or DELETE: what this version did to the record';


--
-- Name: COLUMN designated_action_version.change_order_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.change_order_id IS 'Change order that produced this version; NULL for the record as it stood before its first change order';


--
-- Name: COLUMN designated_action_version.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN designated_action_version.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN designated_action_version.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN designated_action_version.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.designated_action_version.update_user IS 'The user who last updated this record in the database.';


--
-- Name: designated_action_version_designated_action_version_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.designated_action_version_designated_action_version_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.designated_action_version_designated_action_version_id_seq OWNER TO lcfs;

--
-- Name: designated_action_version_designated_action_version_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.designated_action_version_designated_action_version_id_seq OWNED BY public.designated_action_version.designated_action_version_id;


--
-- Name: document; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.document (
    document_id integer NOT NULL,
    file_key character varying NOT NULL,
    file_name character varying NOT NULL,
    file_size integer NOT NULL,
    mime_type character varying NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_name character varying,
    deleted_date timestamp with time zone,
    deleted_by character varying(500),
    deleted_group_uuid character varying(36),
    scan_status public.document_scan_status_enum DEFAULT 'legacy'::public.document_scan_status_enum NOT NULL,
    scan_findings jsonb,
    scan_reviewed_by character varying(500),
    scan_reviewed_date timestamp with time zone
);


ALTER TABLE public.document OWNER TO lcfs;

--
-- Name: TABLE document; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.document IS 'Main document table for storing base document information';


--
-- Name: COLUMN document.document_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.document_id IS 'Unique identifier for the document';


--
-- Name: COLUMN document.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN document.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN document.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN document.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN document.display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.display_name IS 'User-editable display name shown in place of file_name; original file_name/extension are preserved';


--
-- Name: COLUMN document.deleted_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.deleted_date IS 'When the document was removed from its parent''s tree. NULL means it is live; documents are never hard-deleted for folder-enabled parents.';


--
-- Name: COLUMN document.deleted_by; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.deleted_by IS 'Username of whoever removed it, matching create_user';


--
-- Name: COLUMN document.deleted_group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.deleted_group_uuid IS 'Set when the document went to the bin as part of a folder delete; NULL when it was deleted on its own.';


--
-- Name: COLUMN document.scan_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.scan_status IS 'Macro review state; pending_approval and rejected files can''t be downloaded';


--
-- Name: COLUMN document.scan_findings; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.scan_findings IS 'Plain-language macro analysis findings shown to staff';


--
-- Name: COLUMN document.scan_reviewed_by; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.scan_reviewed_by IS 'Username of the administrator who approved or rejected the file';


--
-- Name: COLUMN document.scan_reviewed_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document.scan_reviewed_date IS 'When the file was approved or rejected';


--
-- Name: document_document_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.document_document_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.document_document_id_seq OWNER TO lcfs;

--
-- Name: document_document_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.document_document_id_seq OWNED BY public.document.document_id;


--
-- Name: document_folder; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.document_folder (
    folder_id integer NOT NULL,
    parent_type character varying(50) NOT NULL,
    parent_id integer NOT NULL,
    parent_folder_id integer,
    name character varying(255) NOT NULL,
    sort_order integer DEFAULT 0 NOT NULL,
    is_system boolean DEFAULT false NOT NULL,
    create_date timestamp with time zone,
    update_date timestamp with time zone,
    create_user character varying,
    update_user character varying,
    deleted_date timestamp with time zone,
    deleted_by character varying(255),
    deleted_group_uuid character varying(36)
);


ALTER TABLE public.document_folder OWNER TO lcfs;

--
-- Name: TABLE document_folder; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.document_folder IS 'Folder tree for parent-scoped document organisation; documents place into folders via document_folder_item.';


--
-- Name: COLUMN document_folder.deleted_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document_folder.deleted_date IS 'When the folder was sent to the bin; NULL while it is live';


--
-- Name: COLUMN document_folder.deleted_by; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document_folder.deleted_by IS 'Username that sent the folder to the bin';


--
-- Name: COLUMN document_folder.deleted_group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.document_folder.deleted_group_uuid IS 'Groups every row removed by one delete action, so a restore can un-delete exactly what went together and not rows that were removed separately beforehand.';


--
-- Name: document_folder_folder_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.document_folder_folder_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.document_folder_folder_id_seq OWNER TO lcfs;

--
-- Name: document_folder_folder_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.document_folder_folder_id_seq OWNED BY public.document_folder.folder_id;


--
-- Name: document_folder_item; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.document_folder_item (
    document_id integer NOT NULL,
    folder_id integer NOT NULL,
    create_date timestamp with time zone,
    update_date timestamp with time zone,
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.document_folder_item OWNER TO lcfs;

--
-- Name: TABLE document_folder_item; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.document_folder_item IS 'Places a document in a document_folder; absence means root.';


--
-- Name: end_use_type; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.end_use_type (
    end_use_type_id integer NOT NULL,
    type text NOT NULL,
    sub_type text,
    intended_use boolean NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer
);


ALTER TABLE public.end_use_type OWNER TO lcfs;

--
-- Name: TABLE end_use_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.end_use_type IS 'Represents a end use types for various fuel types and categories';


--
-- Name: COLUMN end_use_type.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.end_use_type.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN end_use_type.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.end_use_type.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN end_use_type.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.end_use_type.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN end_use_type.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.end_use_type.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN end_use_type.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.end_use_type.display_order IS 'Relative rank in display sorting order';


--
-- Name: end_use_type_end_use_type_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.end_use_type_end_use_type_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.end_use_type_end_use_type_id_seq OWNER TO lcfs;

--
-- Name: end_use_type_end_use_type_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.end_use_type_end_use_type_id_seq OWNED BY public.end_use_type.end_use_type_id;


--
-- Name: end_user_type; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.end_user_type (
    end_user_type_id integer NOT NULL,
    type_name character varying NOT NULL,
    intended_use boolean NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.end_user_type OWNER TO lcfs;

--
-- Name: TABLE end_user_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.end_user_type IS 'Types of intended users for supply equipment';


--
-- Name: COLUMN end_user_type.end_user_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.end_user_type.end_user_type_id IS 'The unique identifier for the end user type.';


--
-- Name: COLUMN end_user_type.type_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.end_user_type.type_name IS 'The name of the end user type.';


--
-- Name: COLUMN end_user_type.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.end_user_type.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN end_user_type.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.end_user_type.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: end_user_type_end_user_type_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.end_user_type_end_user_type_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.end_user_type_end_user_type_id_seq OWNER TO lcfs;

--
-- Name: end_user_type_end_user_type_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.end_user_type_end_user_type_id_seq OWNED BY public.end_user_type.end_user_type_id;


--
-- Name: energy_density; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.energy_density (
    energy_density_id integer NOT NULL,
    fuel_type_id integer NOT NULL,
    density numeric(10,2) NOT NULL,
    uom_id integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    compliance_period_id integer NOT NULL
);


ALTER TABLE public.energy_density OWNER TO lcfs;

--
-- Name: TABLE energy_density; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.energy_density IS 'Represents Energy Density data table';


--
-- Name: COLUMN energy_density.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_density.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN energy_density.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_density.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN energy_density.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_density.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN energy_density.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_density.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN energy_density.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_density.display_order IS 'Relative rank in display sorting order';


--
-- Name: energy_density_energy_density_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.energy_density_energy_density_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.energy_density_energy_density_id_seq OWNER TO lcfs;

--
-- Name: energy_density_energy_density_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.energy_density_energy_density_id_seq OWNED BY public.energy_density.energy_density_id;


--
-- Name: energy_effectiveness_ratio; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.energy_effectiveness_ratio (
    eer_id integer NOT NULL,
    fuel_category_id integer NOT NULL,
    fuel_type_id integer,
    end_use_type_id integer,
    ratio real NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date,
    compliance_period_id integer NOT NULL
);


ALTER TABLE public.energy_effectiveness_ratio OWNER TO lcfs;

--
-- Name: TABLE energy_effectiveness_ratio; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.energy_effectiveness_ratio IS 'Energy effectiveness ratio (EERs)';


--
-- Name: COLUMN energy_effectiveness_ratio.fuel_category_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_effectiveness_ratio.fuel_category_id IS 'Fuel category';


--
-- Name: COLUMN energy_effectiveness_ratio.fuel_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_effectiveness_ratio.fuel_type_id IS 'Fuel type';


--
-- Name: COLUMN energy_effectiveness_ratio.end_use_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_effectiveness_ratio.end_use_type_id IS 'End use type';


--
-- Name: COLUMN energy_effectiveness_ratio.ratio; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_effectiveness_ratio.ratio IS 'Energy effectiveness ratio constant';


--
-- Name: COLUMN energy_effectiveness_ratio.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_effectiveness_ratio.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN energy_effectiveness_ratio.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_effectiveness_ratio.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN energy_effectiveness_ratio.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_effectiveness_ratio.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN energy_effectiveness_ratio.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_effectiveness_ratio.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN energy_effectiveness_ratio.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_effectiveness_ratio.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN energy_effectiveness_ratio.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_effectiveness_ratio.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN energy_effectiveness_ratio.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_effectiveness_ratio.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN energy_effectiveness_ratio.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.energy_effectiveness_ratio.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: energy_effectiveness_ratio_eer_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.energy_effectiveness_ratio_eer_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.energy_effectiveness_ratio_eer_id_seq OWNER TO lcfs;

--
-- Name: energy_effectiveness_ratio_eer_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.energy_effectiveness_ratio_eer_id_seq OWNED BY public.energy_effectiveness_ratio.eer_id;


--
-- Name: evidence_requirement; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.evidence_requirement (
    evidence_requirement_id integer NOT NULL,
    designated_action_id integer NOT NULL,
    requirement_number integer NOT NULL,
    description text NOT NULL,
    evidence_type character varying(100),
    is_active boolean DEFAULT true NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    analyst_review text,
    review_outcome character varying(100),
    review_notes text,
    reviewed_by_user_id integer,
    reviewed_date timestamp with time zone,
    title character varying(500),
    missing_information text,
    pending_change_order_id integer
);


ALTER TABLE public.evidence_requirement OWNER TO lcfs;

--
-- Name: TABLE evidence_requirement; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.evidence_requirement IS 'Evidence requirements a proponent must satisfy for a designated action.';


--
-- Name: COLUMN evidence_requirement.evidence_requirement_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.evidence_requirement_id IS 'Unique identifier for the evidence requirement';


--
-- Name: COLUMN evidence_requirement.designated_action_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.designated_action_id IS 'Parent designated action';


--
-- Name: COLUMN evidence_requirement.requirement_number; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.requirement_number IS 'Business number of the requirement; also the display order';


--
-- Name: COLUMN evidence_requirement.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.description IS 'Description of the evidence requirement';


--
-- Name: COLUMN evidence_requirement.evidence_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.evidence_type IS 'Type of evidence expected (vocabulary defined by the business)';


--
-- Name: COLUMN evidence_requirement.is_active; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.is_active IS 'Soft-delete flag: inactive requirements are hidden but retained. Also the amendment mechanism — a change order deactivates the old requirement and inserts a replacement.';


--
-- Name: COLUMN evidence_requirement.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN evidence_requirement.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN evidence_requirement.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN evidence_requirement.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN evidence_requirement.analyst_review; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.analyst_review IS 'Analyst''s long-form record of the evidence for this requirement';


--
-- Name: COLUMN evidence_requirement.review_outcome; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.review_outcome IS 'Assessment result (Satisfactory | Information requested); NULL until the requirement has been reviewed';


--
-- Name: COLUMN evidence_requirement.review_notes; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.review_notes IS 'Optional analyst notes accompanying the assessment';


--
-- Name: COLUMN evidence_requirement.reviewed_by_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.reviewed_by_user_id IS 'User who recorded the current assessment';


--
-- Name: COLUMN evidence_requirement.reviewed_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.reviewed_date IS 'When the current assessment was recorded';


--
-- Name: COLUMN evidence_requirement.title; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.title IS 'Short heading for the requirement; NULL for requirements created before titles existed, which display their description instead.';


--
-- Name: COLUMN evidence_requirement.missing_information; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.missing_information IS 'Information requested from the proponent for this evidence requirement';


--
-- Name: COLUMN evidence_requirement.pending_change_order_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement.pending_change_order_id IS 'Change order that added this evidence requirement, while it is not part of the accepted package. NULL for every accepted evidence requirement; acceptance clears it (#5555).';


--
-- Name: evidence_requirement_evidence_requirement_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.evidence_requirement_evidence_requirement_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.evidence_requirement_evidence_requirement_id_seq OWNER TO lcfs;

--
-- Name: evidence_requirement_evidence_requirement_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.evidence_requirement_evidence_requirement_id_seq OWNED BY public.evidence_requirement.evidence_requirement_id;


--
-- Name: evidence_requirement_version; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.evidence_requirement_version (
    evidence_requirement_version_id integer NOT NULL,
    evidence_requirement_id integer NOT NULL,
    requirement_number integer NOT NULL,
    title character varying(500),
    description text NOT NULL,
    evidence_type character varying(100),
    version integer NOT NULL,
    action_type public.actiontypeenum NOT NULL,
    change_order_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.evidence_requirement_version OWNER TO lcfs;

--
-- Name: TABLE evidence_requirement_version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.evidence_requirement_version IS 'Versions of an evidence requirement''s definition, written only when a change order changes it (#5555). The analyst''s review is not versioned.';


--
-- Name: COLUMN evidence_requirement_version.evidence_requirement_version_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.evidence_requirement_version_id IS 'Unique identifier for the version';


--
-- Name: COLUMN evidence_requirement_version.evidence_requirement_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.evidence_requirement_id IS 'Record this is a version of';


--
-- Name: COLUMN evidence_requirement_version.requirement_number; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.requirement_number IS 'Requirement number';


--
-- Name: COLUMN evidence_requirement_version.title; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.title IS 'Requirement title';


--
-- Name: COLUMN evidence_requirement_version.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.description IS 'Requirement description';


--
-- Name: COLUMN evidence_requirement_version.evidence_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.evidence_type IS 'Evidence type';


--
-- Name: COLUMN evidence_requirement_version.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.version IS 'Version number of the record: 0 is the record before its first change order, each change order that touches it adds one';


--
-- Name: COLUMN evidence_requirement_version.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.action_type IS 'CREATE, UPDATE or DELETE: what this version did to the record';


--
-- Name: COLUMN evidence_requirement_version.change_order_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.change_order_id IS 'Change order that produced this version; NULL for the record as it stood before its first change order';


--
-- Name: COLUMN evidence_requirement_version.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN evidence_requirement_version.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN evidence_requirement_version.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN evidence_requirement_version.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_requirement_version.update_user IS 'The user who last updated this record in the database.';


--
-- Name: evidence_requirement_version_evidence_requirement_version_i_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.evidence_requirement_version_evidence_requirement_version_i_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.evidence_requirement_version_evidence_requirement_version_i_seq OWNER TO lcfs;

--
-- Name: evidence_requirement_version_evidence_requirement_version_i_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.evidence_requirement_version_evidence_requirement_version_i_seq OWNED BY public.evidence_requirement_version.evidence_requirement_version_id;


--
-- Name: evidence_submission; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.evidence_submission (
    evidence_submission_id integer NOT NULL,
    designated_action_id integer NOT NULL,
    submission_date date,
    current_status_id integer NOT NULL,
    submission_method character varying(100),
    cover_letter_received boolean DEFAULT false NOT NULL,
    comments text,
    submitted_by_user_id integer,
    submitted_by character varying(500),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.evidence_submission OWNER TO lcfs;

--
-- Name: TABLE evidence_submission; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.evidence_submission IS 'Evidence packages submitted by proponents in support of a designated action; append-only submission history.';


--
-- Name: COLUMN evidence_submission.evidence_submission_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.evidence_submission_id IS 'Unique identifier for the evidence submission';


--
-- Name: COLUMN evidence_submission.designated_action_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.designated_action_id IS 'Designated action the evidence was submitted against';


--
-- Name: COLUMN evidence_submission.submission_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.submission_date IS 'Date the evidence was submitted';


--
-- Name: COLUMN evidence_submission.current_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.current_status_id IS 'Current review status of the submission';


--
-- Name: COLUMN evidence_submission.submission_method; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.submission_method IS 'How the evidence was submitted (e.g. email, portal)';


--
-- Name: COLUMN evidence_submission.cover_letter_received; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.cover_letter_received IS 'Whether a signed cover letter was received with the submission';


--
-- Name: COLUMN evidence_submission.comments; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.comments IS 'Comments recorded against the submission';


--
-- Name: COLUMN evidence_submission.submitted_by_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.submitted_by_user_id IS 'Submitting user when submitted through the application';


--
-- Name: COLUMN evidence_submission.submitted_by; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.submitted_by IS 'Display name of the submitter when not a system user (legacy/email submissions)';


--
-- Name: COLUMN evidence_submission.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN evidence_submission.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN evidence_submission.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN evidence_submission.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission.update_user IS 'The user who last updated this record in the database.';


--
-- Name: evidence_submission_evidence_submission_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.evidence_submission_evidence_submission_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.evidence_submission_evidence_submission_id_seq OWNER TO lcfs;

--
-- Name: evidence_submission_evidence_submission_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.evidence_submission_evidence_submission_id_seq OWNED BY public.evidence_submission.evidence_submission_id;


--
-- Name: evidence_submission_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.evidence_submission_status (
    evidence_submission_status_id integer NOT NULL,
    status character varying(100) NOT NULL,
    description character varying(500),
    display_order integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.evidence_submission_status OWNER TO lcfs;

--
-- Name: TABLE evidence_submission_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.evidence_submission_status IS 'Lookup table for evidence submission review statuses';


--
-- Name: COLUMN evidence_submission_status.evidence_submission_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission_status.evidence_submission_status_id IS 'Unique identifier for the evidence submission status';


--
-- Name: COLUMN evidence_submission_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission_status.status IS 'Status value (e.g. Submitted, Under review, Accepted, Rejected)';


--
-- Name: COLUMN evidence_submission_status.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission_status.description IS 'Optional description of the status';


--
-- Name: COLUMN evidence_submission_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission_status.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN evidence_submission_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission_status.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN evidence_submission_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission_status.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN evidence_submission_status.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission_status.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN evidence_submission_status.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.evidence_submission_status.update_user IS 'The user who last updated this record in the database.';


--
-- Name: evidence_submission_status_evidence_submission_status_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.evidence_submission_status_evidence_submission_status_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.evidence_submission_status_evidence_submission_status_id_seq OWNER TO lcfs;

--
-- Name: evidence_submission_status_evidence_submission_status_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.evidence_submission_status_evidence_submission_status_id_seq OWNED BY public.evidence_submission_status.evidence_submission_status_id;


--
-- Name: expected_use_type; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.expected_use_type (
    expected_use_type_id integer NOT NULL,
    name text NOT NULL,
    description text,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.expected_use_type OWNER TO lcfs;

--
-- Name: TABLE expected_use_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.expected_use_type IS 'Represents an expected use type for other fuels';


--
-- Name: COLUMN expected_use_type.expected_use_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.expected_use_type.expected_use_type_id IS 'Unique identifier for the expected use type';


--
-- Name: COLUMN expected_use_type.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.expected_use_type.name IS 'Name of the expected use type';


--
-- Name: COLUMN expected_use_type.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.expected_use_type.description IS 'Description of the expected use type';


--
-- Name: COLUMN expected_use_type.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.expected_use_type.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN expected_use_type.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.expected_use_type.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN expected_use_type.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.expected_use_type.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN expected_use_type.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.expected_use_type.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN expected_use_type.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.expected_use_type.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN expected_use_type.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.expected_use_type.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN expected_use_type.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.expected_use_type.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN expected_use_type.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.expected_use_type.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: expected_use_type_expected_use_type_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.expected_use_type_expected_use_type_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.expected_use_type_expected_use_type_id_seq OWNER TO lcfs;

--
-- Name: expected_use_type_expected_use_type_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.expected_use_type_expected_use_type_id_seq OWNED BY public.expected_use_type.expected_use_type_id;


--
-- Name: feedstock_fuel_transport_mode; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.feedstock_fuel_transport_mode (
    feedstock_fuel_transport_mode_id integer NOT NULL,
    fuel_code_id integer,
    transport_mode_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    distance integer
);


ALTER TABLE public.feedstock_fuel_transport_mode OWNER TO lcfs;

--
-- Name: TABLE feedstock_fuel_transport_mode; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.feedstock_fuel_transport_mode IS 'Contains a list of transport modes associated with feedstock fuel';


--
-- Name: COLUMN feedstock_fuel_transport_mode.feedstock_fuel_transport_mode_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.feedstock_fuel_transport_mode.feedstock_fuel_transport_mode_id IS 'Unique identifier';


--
-- Name: COLUMN feedstock_fuel_transport_mode.fuel_code_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.feedstock_fuel_transport_mode.fuel_code_id IS 'Fuel code identifier';


--
-- Name: COLUMN feedstock_fuel_transport_mode.transport_mode_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.feedstock_fuel_transport_mode.transport_mode_id IS 'Transport mode identifier';


--
-- Name: COLUMN feedstock_fuel_transport_mode.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.feedstock_fuel_transport_mode.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN feedstock_fuel_transport_mode.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.feedstock_fuel_transport_mode.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN feedstock_fuel_transport_mode.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.feedstock_fuel_transport_mode.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN feedstock_fuel_transport_mode.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.feedstock_fuel_transport_mode.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN feedstock_fuel_transport_mode.distance; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.feedstock_fuel_transport_mode.distance IS 'Distance in kilometres for this feedstock fuel transport mode';


--
-- Name: feedstock_fuel_transport_mode_feedstock_fuel_transport_mode_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.feedstock_fuel_transport_mode_feedstock_fuel_transport_mode_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.feedstock_fuel_transport_mode_feedstock_fuel_transport_mode_seq OWNER TO lcfs;

--
-- Name: feedstock_fuel_transport_mode_feedstock_fuel_transport_mode_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.feedstock_fuel_transport_mode_feedstock_fuel_transport_mode_seq OWNED BY public.feedstock_fuel_transport_mode.feedstock_fuel_transport_mode_id;


--
-- Name: final_supply_equipment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.final_supply_equipment (
    final_supply_equipment_id integer NOT NULL,
    compliance_report_id integer NOT NULL,
    supply_from_date date NOT NULL,
    supply_to_date date NOT NULL,
    kwh_usage double precision,
    registration_nbr character varying,
    serial_nbr character varying NOT NULL,
    manufacturer character varying NOT NULL,
    model character varying,
    level_of_equipment_id integer NOT NULL,
    ports public.ports_enum,
    street_address character varying NOT NULL,
    city character varying NOT NULL,
    postal_code character varying NOT NULL,
    latitude double precision NOT NULL,
    longitude double precision NOT NULL,
    notes text,
    organization_name text,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.final_supply_equipment OWNER TO lcfs;

--
-- Name: TABLE final_supply_equipment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.final_supply_equipment IS 'Final Supply Equipment';


--
-- Name: COLUMN final_supply_equipment.final_supply_equipment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.final_supply_equipment_id IS 'The unique identifier for the final supply equipment.';


--
-- Name: COLUMN final_supply_equipment.compliance_report_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.compliance_report_id IS 'The foreign key referencing the compliance report.';


--
-- Name: COLUMN final_supply_equipment.supply_from_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.supply_from_date IS 'The date from which the equipment is supplied.';


--
-- Name: COLUMN final_supply_equipment.supply_to_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.supply_to_date IS 'The date until which the equipment is supplied.';


--
-- Name: COLUMN final_supply_equipment.kwh_usage; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.kwh_usage IS 'Optional kWh usage with up to 2 decimal places.';


--
-- Name: COLUMN final_supply_equipment.registration_nbr; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.registration_nbr IS 'Unique registration number in format ORGCODE-POSTAL-SEQ (e.g., AB55-V3B0G2-001)';


--
-- Name: COLUMN final_supply_equipment.serial_nbr; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.serial_nbr IS 'The serial number of the equipment.';


--
-- Name: COLUMN final_supply_equipment.manufacturer; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.manufacturer IS 'The manufacturer of the equipment.';


--
-- Name: COLUMN final_supply_equipment.model; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.model IS 'Optional model of the equipment, following ''Make'' field.';


--
-- Name: COLUMN final_supply_equipment.level_of_equipment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.level_of_equipment_id IS 'The foreign key referencing the level of equipment.';


--
-- Name: COLUMN final_supply_equipment.ports; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.ports IS 'Port type with options ''Single port'' and ''Dual port.''';


--
-- Name: COLUMN final_supply_equipment.street_address; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.street_address IS 'The street address of the equipment location.';


--
-- Name: COLUMN final_supply_equipment.city; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.city IS 'The city of the equipment location.';


--
-- Name: COLUMN final_supply_equipment.postal_code; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.postal_code IS 'The postcode of the equipment location.';


--
-- Name: COLUMN final_supply_equipment.latitude; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.latitude IS 'The latitude of the equipment location.';


--
-- Name: COLUMN final_supply_equipment.longitude; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.longitude IS 'The longitude of the equipment location.';


--
-- Name: COLUMN final_supply_equipment.notes; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.notes IS 'Any additional notes related to the equipment.';


--
-- Name: COLUMN final_supply_equipment.organization_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.organization_name IS 'External organization name.';


--
-- Name: COLUMN final_supply_equipment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN final_supply_equipment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN final_supply_equipment.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN final_supply_equipment.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment.update_user IS 'The user who last updated this record in the database.';


--
-- Name: final_supply_equipment_final_supply_equipment_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.final_supply_equipment_final_supply_equipment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.final_supply_equipment_final_supply_equipment_id_seq OWNER TO lcfs;

--
-- Name: final_supply_equipment_final_supply_equipment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.final_supply_equipment_final_supply_equipment_id_seq OWNED BY public.final_supply_equipment.final_supply_equipment_id;


--
-- Name: final_supply_equipment_reg_number; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.final_supply_equipment_reg_number (
    organization_code character varying NOT NULL,
    postal_code character varying NOT NULL,
    current_sequence_number integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.final_supply_equipment_reg_number OWNER TO lcfs;

--
-- Name: TABLE final_supply_equipment_reg_number; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.final_supply_equipment_reg_number IS 'Tracks the highest sequence numbers for final supply equipment registration numbers by postal code and organization code.';


--
-- Name: COLUMN final_supply_equipment_reg_number.organization_code; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment_reg_number.organization_code IS 'The organization code for the final supply equipment.';


--
-- Name: COLUMN final_supply_equipment_reg_number.postal_code; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment_reg_number.postal_code IS 'The postal code for the final supply equipment.';


--
-- Name: COLUMN final_supply_equipment_reg_number.current_sequence_number; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment_reg_number.current_sequence_number IS 'Current sequence number used for the postal code.';


--
-- Name: COLUMN final_supply_equipment_reg_number.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment_reg_number.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN final_supply_equipment_reg_number.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.final_supply_equipment_reg_number.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: final_supply_intended_use_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.final_supply_intended_use_association (
    final_supply_equipment_id integer NOT NULL,
    end_use_type_id integer NOT NULL
);


ALTER TABLE public.final_supply_intended_use_association OWNER TO lcfs;

--
-- Name: final_supply_intended_user_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.final_supply_intended_user_association (
    final_supply_equipment_id integer NOT NULL,
    end_user_type_id integer NOT NULL
);


ALTER TABLE public.final_supply_intended_user_association OWNER TO lcfs;

--
-- Name: finished_fuel_transport_mode; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.finished_fuel_transport_mode (
    finished_fuel_transport_mode_id integer NOT NULL,
    fuel_code_id integer,
    transport_mode_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    distance integer
);


ALTER TABLE public.finished_fuel_transport_mode OWNER TO lcfs;

--
-- Name: TABLE finished_fuel_transport_mode; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.finished_fuel_transport_mode IS 'Contains a list of transport modes associated with finished fuel';


--
-- Name: COLUMN finished_fuel_transport_mode.finished_fuel_transport_mode_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.finished_fuel_transport_mode.finished_fuel_transport_mode_id IS 'Unique identifier';


--
-- Name: COLUMN finished_fuel_transport_mode.fuel_code_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.finished_fuel_transport_mode.fuel_code_id IS 'Fuel code identifier';


--
-- Name: COLUMN finished_fuel_transport_mode.transport_mode_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.finished_fuel_transport_mode.transport_mode_id IS 'Transport mode identifier';


--
-- Name: COLUMN finished_fuel_transport_mode.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.finished_fuel_transport_mode.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN finished_fuel_transport_mode.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.finished_fuel_transport_mode.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN finished_fuel_transport_mode.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.finished_fuel_transport_mode.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN finished_fuel_transport_mode.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.finished_fuel_transport_mode.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN finished_fuel_transport_mode.distance; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.finished_fuel_transport_mode.distance IS 'Distance in kilometres for this finished fuel transport mode';


--
-- Name: finished_fuel_transport_mode_finished_fuel_transport_mode_i_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.finished_fuel_transport_mode_finished_fuel_transport_mode_i_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.finished_fuel_transport_mode_finished_fuel_transport_mode_i_seq OWNER TO lcfs;

--
-- Name: finished_fuel_transport_mode_finished_fuel_transport_mode_i_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.finished_fuel_transport_mode_finished_fuel_transport_mode_i_seq OWNED BY public.finished_fuel_transport_mode.finished_fuel_transport_mode_id;


--
-- Name: forms; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.forms (
    form_id integer NOT NULL,
    name character varying(100) NOT NULL,
    slug character varying(50) NOT NULL,
    description text,
    allows_anonymous boolean DEFAULT true NOT NULL,
    create_date timestamp without time zone DEFAULT now() NOT NULL,
    update_date timestamp without time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.forms OWNER TO lcfs;

--
-- Name: TABLE forms; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.forms IS 'Stores dynamic form definitions and configurations';


--
-- Name: COLUMN forms.form_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.forms.form_id IS 'Unique identifier for the form';


--
-- Name: COLUMN forms.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.forms.name IS 'Name of the form';


--
-- Name: COLUMN forms.slug; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.forms.slug IS 'URL-friendly identifier for the form';


--
-- Name: COLUMN forms.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.forms.description IS 'Detailed description of the form''s purpose';


--
-- Name: COLUMN forms.allows_anonymous; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.forms.allows_anonymous IS 'Whether the form allows anonymous access via link key';


--
-- Name: COLUMN forms.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.forms.create_date IS 'Date and time the record was created';


--
-- Name: COLUMN forms.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.forms.update_date IS 'Date and time the record was last updated';


--
-- Name: forms_form_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.forms_form_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.forms_form_id_seq OWNER TO lcfs;

--
-- Name: forms_form_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.forms_form_id_seq OWNED BY public.forms.form_id;


--
-- Name: fse_reporting_mv_refresh_state; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fse_reporting_mv_refresh_state (
    id integer DEFAULT 1 NOT NULL,
    dirty_generation bigint DEFAULT 0 NOT NULL,
    refreshed_generation bigint DEFAULT 0 NOT NULL,
    create_date timestamp with time zone DEFAULT now() NOT NULL,
    update_date timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT ck_fse_reporting_mv_refresh_state_singleton CHECK ((id = 1))
);


ALTER TABLE public.fse_reporting_mv_refresh_state OWNER TO lcfs;

--
-- Name: fuel_category; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fuel_category (
    fuel_category_id integer NOT NULL,
    category public.fuel_category_enum NOT NULL,
    description text,
    default_carbon_intensity numeric(10,2) NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.fuel_category OWNER TO lcfs;

--
-- Name: TABLE fuel_category; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.fuel_category IS 'Represents a static table for fuel categories';


--
-- Name: COLUMN fuel_category.fuel_category_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_category.fuel_category_id IS 'Unique identifier for the fuel category';


--
-- Name: COLUMN fuel_category.category; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_category.category IS 'Name of the fuel category';


--
-- Name: COLUMN fuel_category.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_category.description IS 'Description of the fuel category';


--
-- Name: COLUMN fuel_category.default_carbon_intensity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_category.default_carbon_intensity IS 'Default carbon intensity of the fuel category';


--
-- Name: COLUMN fuel_category.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_category.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN fuel_category.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_category.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN fuel_category.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_category.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN fuel_category.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_category.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN fuel_category.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_category.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN fuel_category.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_category.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN fuel_category.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_category.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN fuel_category.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_category.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: fuel_category_fuel_category_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.fuel_category_fuel_category_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fuel_category_fuel_category_id_seq OWNER TO lcfs;

--
-- Name: fuel_category_fuel_category_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.fuel_category_fuel_category_id_seq OWNED BY public.fuel_category.fuel_category_id;


--
-- Name: fuel_code; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fuel_code (
    fuel_code_id integer NOT NULL,
    fuel_status_id integer,
    prefix_id integer NOT NULL,
    fuel_suffix character varying(20) NOT NULL,
    company character varying(500) NOT NULL,
    contact_name character varying(500),
    contact_email character varying(500),
    carbon_intensity numeric(10,2) NOT NULL,
    edrms character varying(255) NOT NULL,
    last_updated timestamp with time zone DEFAULT now() NOT NULL,
    application_date date NOT NULL,
    approval_date date,
    fuel_type_id integer NOT NULL,
    feedstock character varying(255) NOT NULL,
    feedstock_location character varying(1000) NOT NULL,
    feedstock_misc character varying(500),
    fuel_production_facility_city character varying(1000),
    fuel_production_facility_province_state character varying(1000),
    fuel_production_facility_country character varying(1000),
    facility_nameplate_capacity integer,
    facility_nameplate_capacity_unit public.quantityunitsenum,
    former_company character varying(500),
    notes character varying(1000),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date,
    group_uuid character varying(36),
    version integer DEFAULT 0,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum,
    expiry_notification_sent_at timestamp with time zone,
    co_processed character varying(50) DEFAULT 'No'::character varying NOT NULL,
    organization_id integer,
    fuel_production_facility_id integer
);


ALTER TABLE public.fuel_code OWNER TO lcfs;

--
-- Name: TABLE fuel_code; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.fuel_code IS 'Contains a list of all of fuel codes';


--
-- Name: COLUMN fuel_code.fuel_code_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.fuel_code_id IS 'Unique identifier for the fuel code';


--
-- Name: COLUMN fuel_code.fuel_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.fuel_status_id IS 'Fuel code status';


--
-- Name: COLUMN fuel_code.prefix_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.prefix_id IS 'Prefix ID';


--
-- Name: COLUMN fuel_code.fuel_suffix; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.fuel_suffix IS 'Fuel suffix';


--
-- Name: COLUMN fuel_code.company; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.company IS 'Company name';


--
-- Name: COLUMN fuel_code.contact_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.contact_name IS 'Contact name';


--
-- Name: COLUMN fuel_code.contact_email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.contact_email IS 'Contact email';


--
-- Name: COLUMN fuel_code.edrms; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.edrms IS 'EDRMS #';


--
-- Name: COLUMN fuel_code.last_updated; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.last_updated IS 'Date at which the record was last updated.';


--
-- Name: COLUMN fuel_code.application_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.application_date IS 'application recorded date.';


--
-- Name: COLUMN fuel_code.approval_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.approval_date IS 'Date at which the record was approved.';


--
-- Name: COLUMN fuel_code.fuel_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.fuel_type_id IS 'Fuel type ID';


--
-- Name: COLUMN fuel_code.feedstock; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.feedstock IS 'Feedstock';


--
-- Name: COLUMN fuel_code.feedstock_location; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.feedstock_location IS 'Feedstock location';


--
-- Name: COLUMN fuel_code.feedstock_misc; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.feedstock_misc IS 'Feedstock misc';


--
-- Name: COLUMN fuel_code.fuel_production_facility_city; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.fuel_production_facility_city IS 'City of the fuel production';


--
-- Name: COLUMN fuel_code.fuel_production_facility_province_state; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.fuel_production_facility_province_state IS 'Province or state of the fuel production';


--
-- Name: COLUMN fuel_code.fuel_production_facility_country; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.fuel_production_facility_country IS 'Country of the fuel production';


--
-- Name: COLUMN fuel_code.facility_nameplate_capacity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.facility_nameplate_capacity IS 'Nameplate capacity';


--
-- Name: COLUMN fuel_code.facility_nameplate_capacity_unit; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.facility_nameplate_capacity_unit IS 'Units of fuel quantity';


--
-- Name: COLUMN fuel_code.former_company; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.former_company IS 'Former company';


--
-- Name: COLUMN fuel_code.notes; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.notes IS 'Notes';


--
-- Name: COLUMN fuel_code.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN fuel_code.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN fuel_code.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN fuel_code.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN fuel_code.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN fuel_code.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN fuel_code.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: COLUMN fuel_code.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN fuel_code.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.version IS 'Version number of the record';


--
-- Name: COLUMN fuel_code.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.action_type IS 'Action type for this record';


--
-- Name: COLUMN fuel_code.expiry_notification_sent_at; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.expiry_notification_sent_at IS 'Timestamp when expiry notification email was sent. Used to prevent duplicate notifications.';


--
-- Name: COLUMN fuel_code.co_processed; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.co_processed IS 'Whether the fuel is co-processed';


--
-- Name: COLUMN fuel_code.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code.organization_id IS 'Owning organisation; NULL for non-registered producers.';


--
-- Name: fuel_code_additional_attribute; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fuel_code_additional_attribute (
    fuel_code_additional_attribute_id integer NOT NULL,
    fuel_code_id integer NOT NULL,
    additional_attribute_id integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.fuel_code_additional_attribute OWNER TO lcfs;

--
-- Name: TABLE fuel_code_additional_attribute; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.fuel_code_additional_attribute IS 'Additional attributes associated with a fuel code';


--
-- Name: fuel_code_additional_attribut_fuel_code_additional_attribut_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.fuel_code_additional_attribut_fuel_code_additional_attribut_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fuel_code_additional_attribut_fuel_code_additional_attribut_seq OWNER TO lcfs;

--
-- Name: fuel_code_additional_attribut_fuel_code_additional_attribut_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.fuel_code_additional_attribut_fuel_code_additional_attribut_seq OWNED BY public.fuel_code_additional_attribute.fuel_code_additional_attribute_id;


--
-- Name: fuel_code_fuel_code_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.fuel_code_fuel_code_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fuel_code_fuel_code_id_seq OWNER TO lcfs;

--
-- Name: fuel_code_fuel_code_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.fuel_code_fuel_code_id_seq OWNED BY public.fuel_code.fuel_code_id;


--
-- Name: fuel_code_history; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fuel_code_history (
    fuel_code_history_id integer NOT NULL,
    fuel_code_id integer NOT NULL,
    fuel_status_id integer,
    fuel_code_snapshot json,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    group_uuid character varying(36) NOT NULL,
    version integer NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL
);


ALTER TABLE public.fuel_code_history OWNER TO lcfs;

--
-- Name: TABLE fuel_code_history; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.fuel_code_history IS 'Audit trail for all fuel code changes';


--
-- Name: COLUMN fuel_code_history.fuel_code_history_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_history.fuel_code_history_id IS 'Unique identifier for the history record';


--
-- Name: COLUMN fuel_code_history.fuel_code_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_history.fuel_code_id IS 'Reference to the fuel code';


--
-- Name: COLUMN fuel_code_history.fuel_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_history.fuel_status_id IS 'Fuel code status';


--
-- Name: COLUMN fuel_code_history.fuel_code_snapshot; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_history.fuel_code_snapshot IS 'Complete snapshot of fuel code data at time of change';


--
-- Name: COLUMN fuel_code_history.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_history.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN fuel_code_history.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_history.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN fuel_code_history.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_history.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN fuel_code_history.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_history.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN fuel_code_history.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_history.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN fuel_code_history.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_history.version IS 'Version number of the record';


--
-- Name: COLUMN fuel_code_history.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_history.action_type IS 'Action type for this record';


--
-- Name: fuel_code_history_fuel_code_history_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.fuel_code_history_fuel_code_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fuel_code_history_fuel_code_history_id_seq OWNER TO lcfs;

--
-- Name: fuel_code_history_fuel_code_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.fuel_code_history_fuel_code_history_id_seq OWNED BY public.fuel_code_history.fuel_code_history_id;


--
-- Name: fuel_code_prefix; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fuel_code_prefix (
    fuel_code_prefix_id integer NOT NULL,
    prefix text NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer
);


ALTER TABLE public.fuel_code_prefix OWNER TO lcfs;

--
-- Name: TABLE fuel_code_prefix; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.fuel_code_prefix IS 'Represents a Fuel code prefix';


--
-- Name: COLUMN fuel_code_prefix.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_prefix.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN fuel_code_prefix.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_prefix.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN fuel_code_prefix.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_prefix.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN fuel_code_prefix.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_prefix.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN fuel_code_prefix.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_prefix.display_order IS 'Relative rank in display sorting order';


--
-- Name: fuel_code_prefix_fuel_code_prefix_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.fuel_code_prefix_fuel_code_prefix_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fuel_code_prefix_fuel_code_prefix_id_seq OWNER TO lcfs;

--
-- Name: fuel_code_prefix_fuel_code_prefix_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.fuel_code_prefix_fuel_code_prefix_id_seq OWNED BY public.fuel_code_prefix.fuel_code_prefix_id;


--
-- Name: fuel_code_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fuel_code_status (
    fuel_code_status_id integer NOT NULL,
    status public.fuel_code_status_enum,
    description character varying(500),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer
);


ALTER TABLE public.fuel_code_status OWNER TO lcfs;

--
-- Name: TABLE fuel_code_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.fuel_code_status IS 'Represents fuel code status';


--
-- Name: COLUMN fuel_code_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_status.status IS 'Fuel code status';


--
-- Name: COLUMN fuel_code_status.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_status.description IS 'Organization description';


--
-- Name: COLUMN fuel_code_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_status.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN fuel_code_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_status.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN fuel_code_status.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_status.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN fuel_code_status.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_status.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN fuel_code_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_code_status.display_order IS 'Relative rank in display sorting order';


--
-- Name: fuel_code_status_fuel_code_status_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.fuel_code_status_fuel_code_status_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fuel_code_status_fuel_code_status_id_seq OWNER TO lcfs;

--
-- Name: fuel_code_status_fuel_code_status_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.fuel_code_status_fuel_code_status_id_seq OWNED BY public.fuel_code_status.fuel_code_status_id;


--
-- Name: fuel_export; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fuel_export (
    fuel_export_id integer NOT NULL,
    compliance_report_id integer NOT NULL,
    export_date date,
    quarter public.quarter,
    quantity bigint NOT NULL,
    units public.quantityunitsenum NOT NULL,
    compliance_units numeric(13,5),
    target_ci numeric(13,5),
    ci_of_fuel numeric(10,2),
    uci numeric(10,2),
    energy_density numeric(10,2),
    eer numeric(10,2),
    energy numeric(12,2),
    fuel_category_id integer NOT NULL,
    fuel_code_id integer,
    fuel_type_id integer NOT NULL,
    provision_of_the_act_id integer NOT NULL,
    end_use_id integer,
    fuel_type_other character varying(1000),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    group_uuid character varying(36) NOT NULL,
    version integer NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL,
    CONSTRAINT ck_fuel_export_quantities_non_negative CHECK ((quantity >= 0))
);


ALTER TABLE public.fuel_export OWNER TO lcfs;

--
-- Name: TABLE fuel_export; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.fuel_export IS 'Records the supply of fuel for compliance purposes, including changes in supplemental reports';


--
-- Name: COLUMN fuel_export.fuel_export_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.fuel_export_id IS 'Unique identifier for the fuel supply';


--
-- Name: COLUMN fuel_export.compliance_report_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.compliance_report_id IS 'Foreign key to the compliance report';


--
-- Name: COLUMN fuel_export.export_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.export_date IS 'Date of fuel supply';


--
-- Name: COLUMN fuel_export.quarter; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.quarter IS 'Quarter for quarterly reports';


--
-- Name: COLUMN fuel_export.quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.quantity IS 'Quantity of fuel supplied';


--
-- Name: COLUMN fuel_export.units; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.units IS 'Units of fuel quantity';


--
-- Name: COLUMN fuel_export.compliance_units; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.compliance_units IS 'Compliance units for the fuel supply';


--
-- Name: COLUMN fuel_export.target_ci; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.target_ci IS 'CI limit for the fuel supply';


--
-- Name: COLUMN fuel_export.ci_of_fuel; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.ci_of_fuel IS 'CI of fuel for the fuel supply';


--
-- Name: COLUMN fuel_export.uci; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.uci IS 'Additional Carbon Intensity';


--
-- Name: COLUMN fuel_export.energy_density; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.energy_density IS 'Energy density of the fuel supplied';


--
-- Name: COLUMN fuel_export.eer; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.eer IS 'Energy effectiveness ratio of the fuel supplied';


--
-- Name: COLUMN fuel_export.energy; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.energy IS 'Energy content of the fuel supplied';


--
-- Name: COLUMN fuel_export.fuel_category_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.fuel_category_id IS 'Foreign key to the fuel category';


--
-- Name: COLUMN fuel_export.fuel_code_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.fuel_code_id IS 'Foreign key to the fuel code';


--
-- Name: COLUMN fuel_export.fuel_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.fuel_type_id IS 'Foreign key to the fuel type';


--
-- Name: COLUMN fuel_export.provision_of_the_act_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.provision_of_the_act_id IS 'Foreign key to the provision of the act';


--
-- Name: COLUMN fuel_export.end_use_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.end_use_id IS 'Foreign key to the end use type';


--
-- Name: COLUMN fuel_export.fuel_type_other; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.fuel_type_other IS 'Other fuel type if one provided';


--
-- Name: COLUMN fuel_export.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN fuel_export.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN fuel_export.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN fuel_export.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN fuel_export.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN fuel_export.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.version IS 'Version number of the record';


--
-- Name: COLUMN fuel_export.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_export.action_type IS 'Action type for this record';


--
-- Name: fuel_export_fuel_export_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.fuel_export_fuel_export_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fuel_export_fuel_export_id_seq OWNER TO lcfs;

--
-- Name: fuel_export_fuel_export_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.fuel_export_fuel_export_id_seq OWNED BY public.fuel_export.fuel_export_id;


--
-- Name: fuel_instance; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fuel_instance (
    fuel_instance_id integer NOT NULL,
    fuel_type_id integer NOT NULL,
    fuel_category_id integer NOT NULL,
    create_user character varying,
    update_user character varying,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.fuel_instance OWNER TO lcfs;

--
-- Name: TABLE fuel_instance; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.fuel_instance IS 'Table linking fuel types and fuel categories';


--
-- Name: COLUMN fuel_instance.fuel_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_instance.fuel_type_id IS 'ID of the fuel type';


--
-- Name: COLUMN fuel_instance.fuel_category_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_instance.fuel_category_id IS 'ID of the fuel category';


--
-- Name: COLUMN fuel_instance.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_instance.create_user IS 'User who created this record in the database';


--
-- Name: COLUMN fuel_instance.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_instance.update_user IS 'User who last updated this record in the database';


--
-- Name: COLUMN fuel_instance.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_instance.create_date IS 'Date and time (UTC) when the record was created';


--
-- Name: COLUMN fuel_instance.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_instance.update_date IS 'Date and time (UTC) when the record was last updated';


--
-- Name: fuel_instance_fuel_instance_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.fuel_instance_fuel_instance_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fuel_instance_fuel_instance_id_seq OWNER TO lcfs;

--
-- Name: fuel_instance_fuel_instance_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.fuel_instance_fuel_instance_id_seq OWNED BY public.fuel_instance.fuel_instance_id;


--
-- Name: fuel_production_facility; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fuel_production_facility (
    fuel_production_facility_id integer NOT NULL,
    organization_id integer,
    name character varying(500),
    city character varying(1000),
    province_state character varying(1000),
    country character varying(1000),
    iso character varying(10),
    nameplate_capacity integer,
    nameplate_capacity_unit public.quantityunitsenum,
    contact_name character varying(500),
    contact_email character varying(500),
    create_date timestamp with time zone DEFAULT now() NOT NULL,
    create_user character varying(500),
    update_date timestamp with time zone DEFAULT now() NOT NULL,
    update_user character varying(500)
);


ALTER TABLE public.fuel_production_facility OWNER TO lcfs;

--
-- Name: TABLE fuel_production_facility; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.fuel_production_facility IS 'Production facilities associated with organizations and fuel codes';


--
-- Name: fuel_production_facility_document_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fuel_production_facility_document_association (
    fuel_production_facility_id integer NOT NULL,
    document_id integer NOT NULL
);


ALTER TABLE public.fuel_production_facility_document_association OWNER TO lcfs;

--
-- Name: fuel_production_facility_fuel_production_facility_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.fuel_production_facility_fuel_production_facility_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fuel_production_facility_fuel_production_facility_id_seq OWNER TO lcfs;

--
-- Name: fuel_production_facility_fuel_production_facility_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.fuel_production_facility_fuel_production_facility_id_seq OWNED BY public.fuel_production_facility.fuel_production_facility_id;


--
-- Name: fuel_supply; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fuel_supply (
    fuel_supply_id integer NOT NULL,
    compliance_report_id integer NOT NULL,
    quantity bigint,
    units public.quantityunitsenum NOT NULL,
    compliance_units numeric(13,5),
    target_ci numeric(13,5),
    ci_of_fuel numeric(10,2),
    energy_density numeric(10,2),
    eer numeric(10,2),
    uci numeric(10,2),
    energy numeric(20,2),
    fuel_type_other character varying(1000),
    fuel_category_id integer NOT NULL,
    fuel_code_id integer,
    fuel_type_id integer NOT NULL,
    provision_of_the_act_id integer NOT NULL,
    end_use_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    group_uuid character varying(36) NOT NULL,
    version integer NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL,
    q1_quantity bigint,
    q2_quantity bigint,
    q3_quantity bigint,
    q4_quantity bigint,
    is_canada_produced boolean DEFAULT false,
    is_q1_supplied boolean DEFAULT false,
    CONSTRAINT ck_fuel_supply_quantities_non_negative CHECK (((quantity >= 0) AND (q1_quantity >= 0) AND (q2_quantity >= 0) AND (q3_quantity >= 0) AND (q4_quantity >= 0)))
);


ALTER TABLE public.fuel_supply OWNER TO lcfs;

--
-- Name: TABLE fuel_supply; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.fuel_supply IS 'Records the supply of fuel for compliance purposes, including changes in supplemental reports';


--
-- Name: COLUMN fuel_supply.fuel_supply_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.fuel_supply_id IS 'Unique identifier for the fuel supply version';


--
-- Name: COLUMN fuel_supply.compliance_report_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.compliance_report_id IS 'Foreign key to the compliance report';


--
-- Name: COLUMN fuel_supply.quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.quantity IS 'Quantity of fuel supplied (no early issuance)';


--
-- Name: COLUMN fuel_supply.units; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.units IS 'Units of fuel quantity';


--
-- Name: COLUMN fuel_supply.compliance_units; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.compliance_units IS 'Compliance units';


--
-- Name: COLUMN fuel_supply.target_ci; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.target_ci IS 'Target Carbon Intensity';


--
-- Name: COLUMN fuel_supply.ci_of_fuel; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.ci_of_fuel IS 'CI of the fuel';


--
-- Name: COLUMN fuel_supply.energy_density; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.energy_density IS 'Energy density';


--
-- Name: COLUMN fuel_supply.eer; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.eer IS 'Energy Effectiveness Ratio';


--
-- Name: COLUMN fuel_supply.uci; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.uci IS 'Additional Carbon Intensity';


--
-- Name: COLUMN fuel_supply.energy; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.energy IS 'Energy content';


--
-- Name: COLUMN fuel_supply.fuel_type_other; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.fuel_type_other IS 'Other fuel type if one provided';


--
-- Name: COLUMN fuel_supply.fuel_category_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.fuel_category_id IS 'Foreign key to the fuel category';


--
-- Name: COLUMN fuel_supply.fuel_code_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.fuel_code_id IS 'Foreign key to the fuel code';


--
-- Name: COLUMN fuel_supply.fuel_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.fuel_type_id IS 'Foreign key to the fuel type';


--
-- Name: COLUMN fuel_supply.provision_of_the_act_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.provision_of_the_act_id IS 'Foreign key to the provision of the act';


--
-- Name: COLUMN fuel_supply.end_use_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.end_use_id IS 'Foreign key to the end use type';


--
-- Name: COLUMN fuel_supply.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN fuel_supply.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN fuel_supply.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN fuel_supply.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN fuel_supply.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN fuel_supply.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.version IS 'Version number of the record';


--
-- Name: COLUMN fuel_supply.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.action_type IS 'Action type for this record';


--
-- Name: COLUMN fuel_supply.q1_quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.q1_quantity IS 'Quantity of fuel supplied in Q1 (early issuance only)';


--
-- Name: COLUMN fuel_supply.q2_quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.q2_quantity IS 'Quantity of fuel supplied in Q2 (early issuance only)';


--
-- Name: COLUMN fuel_supply.q3_quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.q3_quantity IS 'Quantity of fuel supplied in Q3 (early issuance only)';


--
-- Name: COLUMN fuel_supply.q4_quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.q4_quantity IS 'Quantity of fuel supplied in Q4 (early issuance only)';


--
-- Name: COLUMN fuel_supply.is_canada_produced; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.is_canada_produced IS 'Flag for Canada production fuels';


--
-- Name: COLUMN fuel_supply.is_q1_supplied; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_supply.is_q1_supplied IS 'Flag for Q1 supply of fuel';


--
-- Name: fuel_supply_fuel_supply_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.fuel_supply_fuel_supply_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fuel_supply_fuel_supply_id_seq OWNER TO lcfs;

--
-- Name: fuel_supply_fuel_supply_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.fuel_supply_fuel_supply_id_seq OWNED BY public.fuel_supply.fuel_supply_id;


--
-- Name: fuel_type; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.fuel_type (
    fuel_type_id integer NOT NULL,
    fuel_type text NOT NULL,
    fossil_derived boolean,
    provision_1_id integer,
    provision_2_id integer,
    default_carbon_intensity numeric(10,2),
    units public.quantityunitsenum NOT NULL,
    unrecognized boolean NOT NULL,
    is_legacy boolean DEFAULT false NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    renewable boolean DEFAULT false NOT NULL
);


ALTER TABLE public.fuel_type OWNER TO lcfs;

--
-- Name: TABLE fuel_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.fuel_type IS 'Represents a Fuel Type';


--
-- Name: COLUMN fuel_type.fossil_derived; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_type.fossil_derived IS 'Indicates whether the fuel is fossil-derived';


--
-- Name: COLUMN fuel_type.default_carbon_intensity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_type.default_carbon_intensity IS 'Carbon intensities: default & prescribed (gCO2e/MJ)';


--
-- Name: COLUMN fuel_type.units; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_type.units IS 'Units of fuel quantity';


--
-- Name: COLUMN fuel_type.unrecognized; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_type.unrecognized IS 'Indicates if the fuel type is unrecognized';


--
-- Name: COLUMN fuel_type.is_legacy; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_type.is_legacy IS 'Indicates if the fuel type is legacy and should not be used for new reports';


--
-- Name: COLUMN fuel_type.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_type.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN fuel_type.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_type.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN fuel_type.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_type.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN fuel_type.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_type.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN fuel_type.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_type.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN fuel_type.renewable; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.fuel_type.renewable IS 'Indicates whether the fuel should be categorized as renewable';


--
-- Name: fuel_type_fuel_type_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.fuel_type_fuel_type_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.fuel_type_fuel_type_id_seq OWNER TO lcfs;

--
-- Name: fuel_type_fuel_type_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.fuel_type_fuel_type_id_seq OWNED BY public.fuel_type.fuel_type_id;


--
-- Name: government_notification; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.government_notification (
    government_notification_id integer NOT NULL,
    notification_title character varying(200) NOT NULL,
    notification_text text NOT NULL,
    link_url character varying(500),
    notification_type public.notification_type_enum DEFAULT 'General'::public.notification_type_enum NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.government_notification OWNER TO lcfs;

--
-- Name: TABLE government_notification; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.government_notification IS 'Stores government notifications displayed on dashboards for all users';


--
-- Name: COLUMN government_notification.government_notification_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.government_notification.government_notification_id IS 'Unique identifier for the government notification';


--
-- Name: COLUMN government_notification.notification_title; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.government_notification.notification_title IS 'Title of the notification';


--
-- Name: COLUMN government_notification.notification_text; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.government_notification.notification_text IS 'Body of the notification, supports HTML markup';


--
-- Name: COLUMN government_notification.link_url; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.government_notification.link_url IS 'Optional URL link to apply to the title';


--
-- Name: COLUMN government_notification.notification_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.government_notification.notification_type IS 'Type of notification that determines card styling and presentation';


--
-- Name: COLUMN government_notification.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.government_notification.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN government_notification.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.government_notification.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN government_notification.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.government_notification.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN government_notification.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.government_notification.update_user IS 'The user who last updated this record in the database.';


--
-- Name: government_notification_government_notification_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.government_notification_government_notification_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.government_notification_government_notification_id_seq OWNER TO lcfs;

--
-- Name: government_notification_government_notification_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.government_notification_government_notification_id_seq OWNED BY public.government_notification.government_notification_id;


--
-- Name: initiative_agreement; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.initiative_agreement (
    initiative_agreement_id integer NOT NULL,
    compliance_units bigint,
    transaction_effective_date timestamp without time zone,
    gov_comment character varying(1500),
    to_organization_id integer,
    transaction_id integer,
    current_status_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date,
    ia_code character varying(50),
    record_kind character varying(50) DEFAULT 'legacy_award'::character varying NOT NULL,
    lifecycle_status_id integer,
    title character varying(500),
    project_description text,
    contact_name character varying(500),
    contact_email character varying(255),
    contact_phone character varying(50),
    entry_date date,
    agreement_start_date date,
    agreement_end_date date,
    total_credits_allocated bigint DEFAULT 0 NOT NULL,
    total_credits_issued bigint DEFAULT 0 NOT NULL,
    project_location text
);


ALTER TABLE public.initiative_agreement OWNER TO lcfs;

--
-- Name: TABLE initiative_agreement; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.initiative_agreement IS 'Initiative agreements (s.15 Low Carbon Fuels Act): parent record for designated actions and evidence tracking. Also holds legacy credit-award records until the transaction-flow cutover; see record_kind.';


--
-- Name: COLUMN initiative_agreement.initiative_agreement_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.initiative_agreement_id IS 'Unique identifier for the initiative_agreement';


--
-- Name: COLUMN initiative_agreement.compliance_units; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.compliance_units IS 'Compliance Units';


--
-- Name: COLUMN initiative_agreement.transaction_effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.transaction_effective_date IS 'Transaction effective date';


--
-- Name: COLUMN initiative_agreement.gov_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.gov_comment IS 'Comment from the government to organization';


--
-- Name: COLUMN initiative_agreement.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN initiative_agreement.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN initiative_agreement.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN initiative_agreement.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN initiative_agreement.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN initiative_agreement.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN initiative_agreement.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: COLUMN initiative_agreement.ia_code; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.ia_code IS 'Agreement code, e.g. IA-25AZU1; unique when set. Backfilled for migrated legacy records at cutover.';


--
-- Name: COLUMN initiative_agreement.record_kind; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.record_kind IS '''agreement'' for agreement-management records, ''legacy_award'' for the pre-existing one-row-per-credit-award records that share this table until the transaction-flow cutover. Agreement grids and APIs filter on ''agreement''.';


--
-- Name: COLUMN initiative_agreement.lifecycle_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.lifecycle_status_id IS 'Agreement lifecycle status. Nullable: legacy award records have no lifecycle.';


--
-- Name: COLUMN initiative_agreement.title; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.title IS 'Project title of the agreement';


--
-- Name: COLUMN initiative_agreement.project_description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.project_description IS 'Agreement brief / project summary';


--
-- Name: COLUMN initiative_agreement.contact_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.contact_name IS 'Agreement contact person name';


--
-- Name: COLUMN initiative_agreement.contact_email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.contact_email IS 'Agreement contact email';


--
-- Name: COLUMN initiative_agreement.contact_phone; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.contact_phone IS 'Agreement contact phone';


--
-- Name: COLUMN initiative_agreement.entry_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.entry_date IS 'Date the agreement was entered into the tracker';


--
-- Name: COLUMN initiative_agreement.agreement_start_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.agreement_start_date IS 'Agreement start date';


--
-- Name: COLUMN initiative_agreement.agreement_end_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.agreement_end_date IS 'Agreement end date';


--
-- Name: COLUMN initiative_agreement.total_credits_allocated; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.total_credits_allocated IS 'Denormalized cache of the agreement''s total allocation; reconciles against sum(designated_action.credit_allocation) where actions exist. Never read for balance calculations.';


--
-- Name: COLUMN initiative_agreement.total_credits_issued; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.total_credits_issued IS 'Denormalized cache of sum(transaction.compliance_units) over this agreement''s designated actions; reconciled by test, never read for balance. transaction.compliance_units is the only authority for issued credits.';


--
-- Name: COLUMN initiative_agreement.project_location; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement.project_location IS 'Project location';


--
-- Name: initiative_agreement_change_order; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.initiative_agreement_change_order (
    initiative_agreement_change_order_id integer NOT NULL,
    initiative_agreement_id integer NOT NULL,
    change_order_number integer NOT NULL,
    status character varying(20) DEFAULT 'Draft'::character varying NOT NULL,
    origin character varying(20) DEFAULT 'IDIR'::character varying NOT NULL,
    started_by_user_id integer,
    started_by_display_name character varying(255),
    accepted_date date,
    accepted_at timestamp with time zone,
    accepted_by_user_id integer,
    accepted_by_display_name character varying(255),
    discarded_at timestamp with time zone,
    discarded_by_user_id integer,
    discarded_by_display_name character varying(255),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    CONSTRAINT ck_initiative_agreement_change_order_accepted_fields CHECK ((((status)::text <> 'Accepted'::text) OR ((accepted_date IS NOT NULL) AND (accepted_at IS NOT NULL)))),
    CONSTRAINT ck_initiative_agreement_change_order_origin CHECK (((origin)::text = ANY ((ARRAY['IDIR'::character varying, 'BCeID'::character varying])::text[]))),
    CONSTRAINT ck_initiative_agreement_change_order_status CHECK (((status)::text = ANY ((ARRAY['Draft'::character varying, 'Accepted'::character varying, 'Discarded'::character varying])::text[])))
);


ALTER TABLE public.initiative_agreement_change_order OWNER TO lcfs;

--
-- Name: TABLE initiative_agreement_change_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.initiative_agreement_change_order IS 'Change orders against initiative agreement packages: who started each one, and the Director''s acceptance with its effective date.';


--
-- Name: COLUMN initiative_agreement_change_order.initiative_agreement_change_order_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.initiative_agreement_change_order_id IS 'Unique identifier for the change order';


--
-- Name: COLUMN initiative_agreement_change_order.initiative_agreement_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.initiative_agreement_id IS 'Agreement the change order amends';


--
-- Name: COLUMN initiative_agreement_change_order.change_order_number; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.change_order_number IS 'Sequence number of the change order within its agreement';


--
-- Name: COLUMN initiative_agreement_change_order.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.status IS 'Draft, Accepted or Discarded';


--
-- Name: COLUMN initiative_agreement_change_order.origin; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.origin IS 'Who prepared the change order: IDIR (government) or BCeID';


--
-- Name: COLUMN initiative_agreement_change_order.started_by_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.started_by_user_id IS 'User who started the change order';


--
-- Name: COLUMN initiative_agreement_change_order.started_by_display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.started_by_display_name IS 'Name of that user when it was started';


--
-- Name: COLUMN initiative_agreement_change_order.accepted_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.accepted_date IS 'Effective date of the change order, entered by the Director. Can differ from accepted_at, the day it was recorded.';


--
-- Name: COLUMN initiative_agreement_change_order.accepted_at; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.accepted_at IS 'System date and time the acceptance was recorded';


--
-- Name: COLUMN initiative_agreement_change_order.accepted_by_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.accepted_by_user_id IS 'Director who accepted the change order';


--
-- Name: COLUMN initiative_agreement_change_order.accepted_by_display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.accepted_by_display_name IS 'Name of that Director when it was accepted';


--
-- Name: COLUMN initiative_agreement_change_order.discarded_at; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.discarded_at IS 'System date and time the change order was discarded';


--
-- Name: COLUMN initiative_agreement_change_order.discarded_by_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.discarded_by_user_id IS 'User who discarded the change order';


--
-- Name: COLUMN initiative_agreement_change_order.discarded_by_display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.discarded_by_display_name IS 'Name of that user when it was discarded';


--
-- Name: COLUMN initiative_agreement_change_order.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN initiative_agreement_change_order.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN initiative_agreement_change_order.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN initiative_agreement_change_order.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_change_order.update_user IS 'The user who last updated this record in the database.';


--
-- Name: initiative_agreement_change_o_initiative_agreement_change_o_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.initiative_agreement_change_o_initiative_agreement_change_o_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.initiative_agreement_change_o_initiative_agreement_change_o_seq OWNER TO lcfs;

--
-- Name: initiative_agreement_change_o_initiative_agreement_change_o_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.initiative_agreement_change_o_initiative_agreement_change_o_seq OWNED BY public.initiative_agreement_change_order.initiative_agreement_change_order_id;


--
-- Name: initiative_agreement_document_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.initiative_agreement_document_association (
    initiative_agreement_id integer NOT NULL,
    document_id integer NOT NULL
);


ALTER TABLE public.initiative_agreement_document_association OWNER TO lcfs;

--
-- Name: initiative_agreement_history; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.initiative_agreement_history (
    initiative_agreement_history_id integer NOT NULL,
    initiative_agreement_id integer,
    initiative_agreement_status_id integer,
    user_profile_id integer,
    display_name character varying(255),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.initiative_agreement_history OWNER TO lcfs;

--
-- Name: TABLE initiative_agreement_history; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.initiative_agreement_history IS 'History record for initiative agreement status change.';


--
-- Name: COLUMN initiative_agreement_history.initiative_agreement_history_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_history.initiative_agreement_history_id IS 'Unique identifier for the initiative agreement history record';


--
-- Name: COLUMN initiative_agreement_history.user_profile_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_history.user_profile_id IS 'Foreign key to user_profile';


--
-- Name: COLUMN initiative_agreement_history.display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_history.display_name IS 'Display name for the initiative agreement history record';


--
-- Name: COLUMN initiative_agreement_history.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_history.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN initiative_agreement_history.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_history.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN initiative_agreement_history.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_history.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN initiative_agreement_history.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_history.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN initiative_agreement_history.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_history.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN initiative_agreement_history.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_history.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN initiative_agreement_history.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_history.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: initiative_agreement_history_initiative_agreement_history_i_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.initiative_agreement_history_initiative_agreement_history_i_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.initiative_agreement_history_initiative_agreement_history_i_seq OWNER TO lcfs;

--
-- Name: initiative_agreement_history_initiative_agreement_history_i_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.initiative_agreement_history_initiative_agreement_history_i_seq OWNED BY public.initiative_agreement_history.initiative_agreement_history_id;


--
-- Name: initiative_agreement_initiative_agreement_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.initiative_agreement_initiative_agreement_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.initiative_agreement_initiative_agreement_id_seq OWNER TO lcfs;

--
-- Name: initiative_agreement_initiative_agreement_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.initiative_agreement_initiative_agreement_id_seq OWNED BY public.initiative_agreement.initiative_agreement_id;


--
-- Name: initiative_agreement_internal_comment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.initiative_agreement_internal_comment (
    initiative_agreement_id integer NOT NULL,
    internal_comment_id integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.initiative_agreement_internal_comment OWNER TO lcfs;

--
-- Name: TABLE initiative_agreement_internal_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.initiative_agreement_internal_comment IS 'Associates internal comments with initiative agreements.';


--
-- Name: COLUMN initiative_agreement_internal_comment.initiative_agreement_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_internal_comment.initiative_agreement_id IS 'Foreign key to initiative_agreement, part of the composite primary key.';


--
-- Name: COLUMN initiative_agreement_internal_comment.internal_comment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_internal_comment.internal_comment_id IS 'Foreign key to internal_comment, part of the composite primary key.';


--
-- Name: COLUMN initiative_agreement_internal_comment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_internal_comment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN initiative_agreement_internal_comment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_internal_comment.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: initiative_agreement_lifecycle_history; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.initiative_agreement_lifecycle_history (
    initiative_agreement_lifecycle_history_id integer NOT NULL,
    initiative_agreement_id integer NOT NULL,
    lifecycle_status_id integer NOT NULL,
    user_profile_id integer,
    display_name character varying(255),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.initiative_agreement_lifecycle_history OWNER TO lcfs;

--
-- Name: TABLE initiative_agreement_lifecycle_history; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.initiative_agreement_lifecycle_history IS 'Append-only history of the lifecycle statuses an initiative agreement has entered, beginning with its initial status.';


--
-- Name: COLUMN initiative_agreement_lifecycle_history.initiative_agreement_lifecycle_history_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_history.initiative_agreement_lifecycle_history_id IS 'Unique identifier for the history record';


--
-- Name: COLUMN initiative_agreement_lifecycle_history.initiative_agreement_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_history.initiative_agreement_id IS 'Agreement whose status this records';


--
-- Name: COLUMN initiative_agreement_lifecycle_history.lifecycle_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_history.lifecycle_status_id IS 'Lifecycle status the agreement entered';


--
-- Name: COLUMN initiative_agreement_lifecycle_history.user_profile_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_history.user_profile_id IS 'User whose action set the status; null for system changes';


--
-- Name: COLUMN initiative_agreement_lifecycle_history.display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_history.display_name IS 'Name of that user when the status was set';


--
-- Name: COLUMN initiative_agreement_lifecycle_history.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_history.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN initiative_agreement_lifecycle_history.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_history.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN initiative_agreement_lifecycle_history.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_history.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN initiative_agreement_lifecycle_history.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_history.update_user IS 'The user who last updated this record in the database.';


--
-- Name: initiative_agreement_lifecycl_initiative_agreement_lifecyc_seq1; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.initiative_agreement_lifecycl_initiative_agreement_lifecyc_seq1
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.initiative_agreement_lifecycl_initiative_agreement_lifecyc_seq1 OWNER TO lcfs;

--
-- Name: initiative_agreement_lifecycl_initiative_agreement_lifecyc_seq1; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.initiative_agreement_lifecycl_initiative_agreement_lifecyc_seq1 OWNED BY public.initiative_agreement_lifecycle_history.initiative_agreement_lifecycle_history_id;


--
-- Name: initiative_agreement_lifecycle_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.initiative_agreement_lifecycle_status (
    initiative_agreement_lifecycle_status_id integer NOT NULL,
    status character varying(100) NOT NULL,
    description character varying(500),
    display_order integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.initiative_agreement_lifecycle_status OWNER TO lcfs;

--
-- Name: TABLE initiative_agreement_lifecycle_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.initiative_agreement_lifecycle_status IS 'Lookup for initiative agreement lifecycle statuses. Separate from initiative_agreement_status, which feeds transaction_status_view and the transaction materialized views.';


--
-- Name: COLUMN initiative_agreement_lifecycle_status.initiative_agreement_lifecycle_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_status.initiative_agreement_lifecycle_status_id IS 'Unique identifier for the initiative agreement lifecycle status';


--
-- Name: COLUMN initiative_agreement_lifecycle_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_status.status IS 'Status value (e.g. Draft, Underway, Completed, Terminated)';


--
-- Name: COLUMN initiative_agreement_lifecycle_status.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_status.description IS 'Optional description of the status';


--
-- Name: COLUMN initiative_agreement_lifecycle_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_status.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN initiative_agreement_lifecycle_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_status.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN initiative_agreement_lifecycle_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_status.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN initiative_agreement_lifecycle_status.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_status.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN initiative_agreement_lifecycle_status.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_lifecycle_status.update_user IS 'The user who last updated this record in the database.';


--
-- Name: initiative_agreement_lifecycl_initiative_agreement_lifecycl_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.initiative_agreement_lifecycl_initiative_agreement_lifecycl_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.initiative_agreement_lifecycl_initiative_agreement_lifecycl_seq OWNER TO lcfs;

--
-- Name: initiative_agreement_lifecycl_initiative_agreement_lifecycl_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.initiative_agreement_lifecycl_initiative_agreement_lifecycl_seq OWNED BY public.initiative_agreement_lifecycle_status.initiative_agreement_lifecycle_status_id;


--
-- Name: initiative_agreement_note; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.initiative_agreement_note (
    initiative_agreement_note_id integer NOT NULL,
    initiative_agreement_id integer NOT NULL,
    note_number numeric(8,2) NOT NULL,
    note_text text NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    pending_change_order_id integer,
    is_active boolean DEFAULT true NOT NULL
);


ALTER TABLE public.initiative_agreement_note OWNER TO lcfs;

--
-- Name: TABLE initiative_agreement_note; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.initiative_agreement_note IS 'Numbered rich-text notes recorded against an initiative agreement.';


--
-- Name: COLUMN initiative_agreement_note.initiative_agreement_note_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note.initiative_agreement_note_id IS 'Unique identifier for the initiative agreement note';


--
-- Name: COLUMN initiative_agreement_note.initiative_agreement_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note.initiative_agreement_id IS 'Initiative agreement the note belongs to';


--
-- Name: COLUMN initiative_agreement_note.note_number; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note.note_number IS 'User-controlled number, unique within the agreement''s active notes; also the display order';


--
-- Name: COLUMN initiative_agreement_note.note_text; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note.note_text IS 'Sanitized rich-text (HTML) body of the note';


--
-- Name: COLUMN initiative_agreement_note.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN initiative_agreement_note.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN initiative_agreement_note.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN initiative_agreement_note.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN initiative_agreement_note.pending_change_order_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note.pending_change_order_id IS 'Change order that added this note, while it is not part of the accepted package. NULL for every accepted note; acceptance clears it (#5555).';


--
-- Name: COLUMN initiative_agreement_note.is_active; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note.is_active IS 'False once a change order has removed the note; its versions are kept (#5555)';


--
-- Name: initiative_agreement_note_designated_action; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.initiative_agreement_note_designated_action (
    initiative_agreement_note_id integer NOT NULL,
    initiative_agreement_id integer NOT NULL,
    designated_action_id integer NOT NULL,
    designated_action_group_uuid character varying(36) NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.initiative_agreement_note_designated_action OWNER TO lcfs;

--
-- Name: TABLE initiative_agreement_note_designated_action; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.initiative_agreement_note_designated_action IS 'Associates notes with designated action version groups belonging to the same initiative agreement.';


--
-- Name: initiative_agreement_note_initiative_agreement_note_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.initiative_agreement_note_initiative_agreement_note_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.initiative_agreement_note_initiative_agreement_note_id_seq OWNER TO lcfs;

--
-- Name: initiative_agreement_note_initiative_agreement_note_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.initiative_agreement_note_initiative_agreement_note_id_seq OWNED BY public.initiative_agreement_note.initiative_agreement_note_id;


--
-- Name: initiative_agreement_note_version; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.initiative_agreement_note_version (
    initiative_agreement_note_version_id integer NOT NULL,
    initiative_agreement_note_id integer NOT NULL,
    note_number numeric(8,2) NOT NULL,
    note_text text NOT NULL,
    version integer NOT NULL,
    action_type public.actiontypeenum NOT NULL,
    change_order_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.initiative_agreement_note_version OWNER TO lcfs;

--
-- Name: TABLE initiative_agreement_note_version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.initiative_agreement_note_version IS 'Versions of an initiative agreement note, written only when a change order changes it (#5555).';


--
-- Name: COLUMN initiative_agreement_note_version.initiative_agreement_note_version_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note_version.initiative_agreement_note_version_id IS 'Unique identifier for the version';


--
-- Name: COLUMN initiative_agreement_note_version.initiative_agreement_note_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note_version.initiative_agreement_note_id IS 'Record this is a version of';


--
-- Name: COLUMN initiative_agreement_note_version.note_number; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note_version.note_number IS 'Note number';


--
-- Name: COLUMN initiative_agreement_note_version.note_text; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note_version.note_text IS 'Sanitized rich-text body';


--
-- Name: COLUMN initiative_agreement_note_version.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note_version.version IS 'Version number of the record: 0 is the record before its first change order, each change order that touches it adds one';


--
-- Name: COLUMN initiative_agreement_note_version.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note_version.action_type IS 'CREATE, UPDATE or DELETE: what this version did to the record';


--
-- Name: COLUMN initiative_agreement_note_version.change_order_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note_version.change_order_id IS 'Change order that produced this version; NULL for the record as it stood before its first change order';


--
-- Name: COLUMN initiative_agreement_note_version.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note_version.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN initiative_agreement_note_version.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note_version.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN initiative_agreement_note_version.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note_version.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN initiative_agreement_note_version.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_note_version.update_user IS 'The user who last updated this record in the database.';


--
-- Name: initiative_agreement_note_ver_initiative_agreement_note_ver_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.initiative_agreement_note_ver_initiative_agreement_note_ver_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.initiative_agreement_note_ver_initiative_agreement_note_ver_seq OWNER TO lcfs;

--
-- Name: initiative_agreement_note_ver_initiative_agreement_note_ver_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.initiative_agreement_note_ver_initiative_agreement_note_ver_seq OWNED BY public.initiative_agreement_note_version.initiative_agreement_note_version_id;


--
-- Name: initiative_agreement_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.initiative_agreement_status (
    initiative_agreement_status_id integer NOT NULL,
    status public.initiative_agreement_type_enum,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer
);


ALTER TABLE public.initiative_agreement_status OWNER TO lcfs;

--
-- Name: TABLE initiative_agreement_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.initiative_agreement_status IS 'Represents a InitiativeAgreement Status';


--
-- Name: COLUMN initiative_agreement_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_status.status IS 'Initiative Agreement Status';


--
-- Name: COLUMN initiative_agreement_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_status.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN initiative_agreement_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_status.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN initiative_agreement_status.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_status.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN initiative_agreement_status.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_status.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN initiative_agreement_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_status.display_order IS 'Relative rank in display sorting order';


--
-- Name: initiative_agreement_status_initiative_agreement_status_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.initiative_agreement_status_initiative_agreement_status_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.initiative_agreement_status_initiative_agreement_status_id_seq OWNER TO lcfs;

--
-- Name: initiative_agreement_status_initiative_agreement_status_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.initiative_agreement_status_initiative_agreement_status_id_seq OWNED BY public.initiative_agreement_status.initiative_agreement_status_id;


--
-- Name: initiative_agreement_version; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.initiative_agreement_version (
    initiative_agreement_version_id integer NOT NULL,
    initiative_agreement_id integer NOT NULL,
    ia_code character varying(50),
    title character varying(500),
    project_description text,
    project_location text,
    contact_name character varying(500),
    contact_email character varying(255),
    contact_phone character varying(50),
    agreement_start_date date,
    agreement_end_date date,
    version integer NOT NULL,
    action_type public.actiontypeenum NOT NULL,
    change_order_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.initiative_agreement_version OWNER TO lcfs;

--
-- Name: TABLE initiative_agreement_version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.initiative_agreement_version IS 'Versions of an initiative agreement''s details, written only when a change order changes them (#5555).';


--
-- Name: COLUMN initiative_agreement_version.initiative_agreement_version_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.initiative_agreement_version_id IS 'Unique identifier for the version';


--
-- Name: COLUMN initiative_agreement_version.initiative_agreement_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.initiative_agreement_id IS 'Record this is a version of';


--
-- Name: COLUMN initiative_agreement_version.ia_code; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.ia_code IS 'Agreement code';


--
-- Name: COLUMN initiative_agreement_version.title; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.title IS 'Project title';


--
-- Name: COLUMN initiative_agreement_version.project_description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.project_description IS 'Project summary';


--
-- Name: COLUMN initiative_agreement_version.project_location; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.project_location IS 'Project location';


--
-- Name: COLUMN initiative_agreement_version.contact_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.contact_name IS 'Contact name';


--
-- Name: COLUMN initiative_agreement_version.contact_email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.contact_email IS 'Contact email';


--
-- Name: COLUMN initiative_agreement_version.contact_phone; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.contact_phone IS 'Contact phone';


--
-- Name: COLUMN initiative_agreement_version.agreement_start_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.agreement_start_date IS 'Start date';


--
-- Name: COLUMN initiative_agreement_version.agreement_end_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.agreement_end_date IS 'End date';


--
-- Name: COLUMN initiative_agreement_version.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.version IS 'Version number of the record: 0 is the record before its first change order, each change order that touches it adds one';


--
-- Name: COLUMN initiative_agreement_version.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.action_type IS 'CREATE, UPDATE or DELETE: what this version did to the record';


--
-- Name: COLUMN initiative_agreement_version.change_order_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.change_order_id IS 'Change order that produced this version; NULL for the record as it stood before its first change order';


--
-- Name: COLUMN initiative_agreement_version.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN initiative_agreement_version.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN initiative_agreement_version.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN initiative_agreement_version.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.initiative_agreement_version.update_user IS 'The user who last updated this record in the database.';


--
-- Name: initiative_agreement_version_initiative_agreement_version_i_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.initiative_agreement_version_initiative_agreement_version_i_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.initiative_agreement_version_initiative_agreement_version_i_seq OWNER TO lcfs;

--
-- Name: initiative_agreement_version_initiative_agreement_version_i_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.initiative_agreement_version_initiative_agreement_version_i_seq OWNED BY public.initiative_agreement_version.initiative_agreement_version_id;


--
-- Name: internal_comment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.internal_comment (
    internal_comment_id integer NOT NULL,
    comment text,
    audience_scope public.audience_scope,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    visibility public.comment_visibility DEFAULT 'Internal'::public.comment_visibility NOT NULL,
    organization_id integer,
    compliance_year integer,
    comment_category_id integer,
    comment_search_text text,
    comment_search_vector tsvector
);


ALTER TABLE public.internal_comment OWNER TO lcfs;

--
-- Name: TABLE internal_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.internal_comment IS 'Stores internal comments with scope and related metadata.';


--
-- Name: COLUMN internal_comment.internal_comment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.internal_comment_id IS 'Primary key, unique identifier for each internal comment.';


--
-- Name: COLUMN internal_comment.comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.comment IS 'Text of the comment.';


--
-- Name: COLUMN internal_comment.audience_scope; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.audience_scope IS 'Defines the audience scope for the comment, e.g., Director, Analyst, Compliance Manager';


--
-- Name: COLUMN internal_comment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN internal_comment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN internal_comment.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN internal_comment.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN internal_comment.visibility; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.visibility IS 'Visibility scope: Internal (gov-only) or Public (visible to org users)';


--
-- Name: COLUMN internal_comment.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.organization_id IS 'Denormalized org for fast org-scoped queries.';


--
-- Name: COLUMN internal_comment.compliance_year; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.compliance_year IS 'Denormalized compliance year from source entity.';


--
-- Name: COLUMN internal_comment.comment_category_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.comment_category_id IS 'FK to comment_category.';


--
-- Name: COLUMN internal_comment.comment_search_text; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.comment_search_text IS 'Sanitized plain text for full-text search.';


--
-- Name: COLUMN internal_comment.comment_search_vector; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.internal_comment.comment_search_vector IS 'tsvector for PostgreSQL full-text search.';


--
-- Name: internal_comment_document_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.internal_comment_document_association (
    internal_comment_id integer NOT NULL,
    document_id integer NOT NULL
);


ALTER TABLE public.internal_comment_document_association OWNER TO lcfs;

--
-- Name: TABLE internal_comment_document_association; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.internal_comment_document_association IS 'Associates internal comments with their attached documents.';


--
-- Name: internal_comment_internal_comment_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.internal_comment_internal_comment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.internal_comment_internal_comment_id_seq OWNER TO lcfs;

--
-- Name: internal_comment_internal_comment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.internal_comment_internal_comment_id_seq OWNED BY public.internal_comment.internal_comment_id;


--
-- Name: lcjfip_application; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_application (
    lcjfip_application_id integer NOT NULL,
    organization_id integer NOT NULL,
    contact_user_profile_id integer NOT NULL,
    certificate_type_id integer,
    status_id integer NOT NULL,
    application_period_id integer,
    incentive_option_id integer,
    estimated_carbon_intensity numeric(10,2),
    fuel_code_id integer,
    requested_incentive_volume bigint,
    estimated_incentive_amount numeric(15,2),
    fuel_supplier_organization_id integer,
    fuel_supplier_legal_name character varying(500),
    fuel_supplier_contact_first_name character varying(100),
    fuel_supplier_contact_last_name character varying(100),
    fuel_supplier_contact_email character varying(255),
    signed_by_user_profile_id integer,
    signed_date timestamp with time zone,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    CONSTRAINT ck_lcjfip_application_fuel_supplier_org_or_name CHECK (((fuel_supplier_organization_id IS NULL) OR (fuel_supplier_legal_name IS NULL))),
    CONSTRAINT ck_lcjfip_application_incentive_amount_non_negative CHECK (((estimated_incentive_amount IS NULL) OR (estimated_incentive_amount >= (0)::numeric))),
    CONSTRAINT ck_lcjfip_application_requested_volume_non_negative CHECK (((requested_incentive_volume IS NULL) OR (requested_incentive_volume >= 0))),
    CONSTRAINT ck_lcjfip_application_signature_complete CHECK (((signed_by_user_profile_id IS NULL) = (signed_date IS NULL)))
);


ALTER TABLE public.lcjfip_application OWNER TO lcfs;

--
-- Name: TABLE lcjfip_application; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_application IS 'Low Carbon Jet Fuel Incentive Program (LCJFIP) application submitted by an organization: applicant details, preferred incentive, requested incentive and signing authority.';


--
-- Name: COLUMN lcjfip_application.lcjfip_application_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.lcjfip_application_id IS 'Unique identifier for the LCJFIP application. Displayed as JF-<id>.';


--
-- Name: COLUMN lcjfip_application.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.organization_id IS 'Applicant organization (the logged-in BCeID user''s organization).';


--
-- Name: COLUMN lcjfip_application.contact_user_profile_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.contact_user_profile_id IS 'Applicant contact shown on the form and in letters. Defaults to the user who created the application.';


--
-- Name: COLUMN lcjfip_application.certificate_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.certificate_type_id IS 'Air operator certificate type held by the applicant.';


--
-- Name: COLUMN lcjfip_application.status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.status_id IS 'Current workflow status of the application.';


--
-- Name: COLUMN lcjfip_application.application_period_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.application_period_id IS 'Intake period the application was submitted into. Set on submission; NULL while Draft.';


--
-- Name: COLUMN lcjfip_application.incentive_option_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.incentive_option_id IS 'Preferred incentive option. Its incentive_type sets the unit of estimated_incentive_amount.';


--
-- Name: COLUMN lcjfip_application.estimated_carbon_intensity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.estimated_carbon_intensity IS 'Estimated carbon intensity of the LCJF in gCO2e/MJ. Selects the incentive rate band.';


--
-- Name: COLUMN lcjfip_application.fuel_code_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.fuel_code_id IS 'BC-LCFS fuel code of the LCJF, if known.';


--
-- Name: COLUMN lcjfip_application.requested_incentive_volume; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.requested_incentive_volume IS 'Total volume of LCJF incentive requested, in litres.';


--
-- Name: COLUMN lcjfip_application.estimated_incentive_amount; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.estimated_incentive_amount IS 'Estimated incentive amount requested: CAD for Cash options, LCFS credits for Credit options.';


--
-- Name: COLUMN lcjfip_application.fuel_supplier_organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.fuel_supplier_organization_id IS 'LCFS-registered fuel supplier that receives the incentive. Credits can only be transferred to a registered organization.';


--
-- Name: COLUMN lcjfip_application.fuel_supplier_legal_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.fuel_supplier_legal_name IS 'Fuel supplier legal name as entered, only when the supplier is not linked to an LCFS organization.';


--
-- Name: COLUMN lcjfip_application.fuel_supplier_contact_first_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.fuel_supplier_contact_first_name IS 'First name of the fuel supplier contact.';


--
-- Name: COLUMN lcjfip_application.fuel_supplier_contact_last_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.fuel_supplier_contact_last_name IS 'Last name of the fuel supplier contact.';


--
-- Name: COLUMN lcjfip_application.fuel_supplier_contact_email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.fuel_supplier_contact_email IS 'Email address of the fuel supplier contact.';


--
-- Name: COLUMN lcjfip_application.signed_by_user_profile_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.signed_by_user_profile_id IS 'User who accepted the signing authority declarations and submitted the application.';


--
-- Name: COLUMN lcjfip_application.signed_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.signed_date IS 'UTC date and time the declarations were accepted and the application submitted.';


--
-- Name: COLUMN lcjfip_application.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN lcjfip_application.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN lcjfip_application.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN lcjfip_application.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application.update_user IS 'The user who last updated this record in the database.';


--
-- Name: lcjfip_application_car_type; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_application_car_type (
    lcjfip_application_id integer NOT NULL,
    car_type_id integer NOT NULL
);


ALTER TABLE public.lcjfip_application_car_type OWNER TO lcfs;

--
-- Name: TABLE lcjfip_application_car_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_application_car_type IS 'CAR operation types selected on an LCJFIP application.';


--
-- Name: COLUMN lcjfip_application_car_type.lcjfip_application_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_car_type.lcjfip_application_id IS 'LCJFIP application holding the CAR type.';


--
-- Name: COLUMN lcjfip_application_car_type.car_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_car_type.car_type_id IS 'CAR type selected on the application.';


--
-- Name: lcjfip_application_document_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_application_document_association (
    lcjfip_application_id integer NOT NULL,
    document_id integer NOT NULL
);


ALTER TABLE public.lcjfip_application_document_association OWNER TO lcfs;

--
-- Name: TABLE lcjfip_application_document_association; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_application_document_association IS 'Documents attached to an LCJFIP application.';


--
-- Name: COLUMN lcjfip_application_document_association.lcjfip_application_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_document_association.lcjfip_application_id IS 'LCJFIP application the document belongs to.';


--
-- Name: COLUMN lcjfip_application_document_association.document_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_document_association.document_id IS 'Uploaded or generated document.';


--
-- Name: lcjfip_application_history; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_application_history (
    lcjfip_application_history_id integer NOT NULL,
    lcjfip_application_id integer NOT NULL,
    status_id integer NOT NULL,
    user_profile_id integer,
    application_snapshot jsonb,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.lcjfip_application_history OWNER TO lcfs;

--
-- Name: TABLE lcjfip_application_history; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_application_history IS 'Status timeline of LCJFIP applications. Each row records a status change, who made it, and a snapshot of the application at that time.';


--
-- Name: COLUMN lcjfip_application_history.lcjfip_application_history_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_history.lcjfip_application_history_id IS 'Unique identifier for the history record.';


--
-- Name: COLUMN lcjfip_application_history.lcjfip_application_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_history.lcjfip_application_id IS 'LCJFIP application this history record belongs to.';


--
-- Name: COLUMN lcjfip_application_history.status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_history.status_id IS 'Status the application moved into.';


--
-- Name: COLUMN lcjfip_application_history.user_profile_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_history.user_profile_id IS 'User who made the status change.';


--
-- Name: COLUMN lcjfip_application_history.application_snapshot; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_history.application_snapshot IS 'Snapshot of the application, its purchase details and the applicant contact at the time of the change.';


--
-- Name: COLUMN lcjfip_application_history.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_history.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN lcjfip_application_history.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_history.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN lcjfip_application_history.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_history.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN lcjfip_application_history.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_history.update_user IS 'The user who last updated this record in the database.';


--
-- Name: lcjfip_application_history_lcjfip_application_history_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.lcjfip_application_history_lcjfip_application_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.lcjfip_application_history_lcjfip_application_history_id_seq OWNER TO lcfs;

--
-- Name: lcjfip_application_history_lcjfip_application_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.lcjfip_application_history_lcjfip_application_history_id_seq OWNED BY public.lcjfip_application_history.lcjfip_application_history_id;


--
-- Name: lcjfip_application_internal_comment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_application_internal_comment (
    lcjfip_application_id integer NOT NULL,
    internal_comment_id integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.lcjfip_application_internal_comment OWNER TO lcfs;

--
-- Name: TABLE lcjfip_application_internal_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_application_internal_comment IS 'Associates comments with an LCJFIP application. Comment visibility (Internal or Public) is on internal_comment.';


--
-- Name: COLUMN lcjfip_application_internal_comment.lcjfip_application_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_internal_comment.lcjfip_application_id IS 'Foreign key to lcjfip_application, part of the composite primary key.';


--
-- Name: COLUMN lcjfip_application_internal_comment.internal_comment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_internal_comment.internal_comment_id IS 'Foreign key to internal_comment, part of the composite primary key.';


--
-- Name: COLUMN lcjfip_application_internal_comment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_internal_comment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN lcjfip_application_internal_comment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_internal_comment.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: lcjfip_application_lcjfip_application_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.lcjfip_application_lcjfip_application_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.lcjfip_application_lcjfip_application_id_seq OWNER TO lcfs;

--
-- Name: lcjfip_application_lcjfip_application_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.lcjfip_application_lcjfip_application_id_seq OWNED BY public.lcjfip_application.lcjfip_application_id;


--
-- Name: lcjfip_application_period; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_application_period (
    lcjfip_application_period_id integer NOT NULL,
    description character varying(100) NOT NULL,
    open_date date NOT NULL,
    close_date date,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    CONSTRAINT ck_lcjfip_application_period_close_after_open CHECK (((close_date IS NULL) OR (close_date >= open_date)))
);


ALTER TABLE public.lcjfip_application_period OWNER TO lcfs;

--
-- Name: TABLE lcjfip_application_period; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_application_period IS 'LCJFIP intake rounds. An application is assigned to the period open on its submission date.';


--
-- Name: COLUMN lcjfip_application_period.lcjfip_application_period_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_period.lcjfip_application_period_id IS 'Unique identifier for the LCJFIP application period.';


--
-- Name: COLUMN lcjfip_application_period.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_period.description IS 'Display name of the period, quoted in award and disbursement letters.';


--
-- Name: COLUMN lcjfip_application_period.open_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_period.open_date IS 'First day (inclusive) on which applications can be submitted into this period.';


--
-- Name: COLUMN lcjfip_application_period.close_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_period.close_date IS 'Last day (inclusive) on which applications can be submitted into this period. NULL while the close date is not yet set.';


--
-- Name: COLUMN lcjfip_application_period.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_period.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN lcjfip_application_period.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_period.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN lcjfip_application_period.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_period.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN lcjfip_application_period.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_period.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN lcjfip_application_period.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_period.display_order IS 'Relative rank in display sorting order';


--
-- Name: lcjfip_application_period_lcjfip_application_period_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.lcjfip_application_period_lcjfip_application_period_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.lcjfip_application_period_lcjfip_application_period_id_seq OWNER TO lcfs;

--
-- Name: lcjfip_application_period_lcjfip_application_period_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.lcjfip_application_period_lcjfip_application_period_id_seq OWNED BY public.lcjfip_application_period.lcjfip_application_period_id;


--
-- Name: lcjfip_application_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_application_status (
    lcjfip_application_status_id integer NOT NULL,
    status character varying(100) NOT NULL,
    description character varying(500),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer
);


ALTER TABLE public.lcjfip_application_status OWNER TO lcfs;

--
-- Name: TABLE lcjfip_application_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_application_status IS 'Lookup table for LCJFIP application workflow statuses.';


--
-- Name: COLUMN lcjfip_application_status.lcjfip_application_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_status.lcjfip_application_status_id IS 'Unique identifier for the LCJFIP application status.';


--
-- Name: COLUMN lcjfip_application_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_status.status IS 'Status value (e.g. Draft, Submitted, Approved, Rejected).';


--
-- Name: COLUMN lcjfip_application_status.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_status.description IS 'Description of the status.';


--
-- Name: COLUMN lcjfip_application_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_status.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN lcjfip_application_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_status.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN lcjfip_application_status.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_status.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN lcjfip_application_status.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_status.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN lcjfip_application_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_application_status.display_order IS 'Relative rank in display sorting order';


--
-- Name: lcjfip_application_status_lcjfip_application_status_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.lcjfip_application_status_lcjfip_application_status_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.lcjfip_application_status_lcjfip_application_status_id_seq OWNER TO lcfs;

--
-- Name: lcjfip_application_status_lcjfip_application_status_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.lcjfip_application_status_lcjfip_application_status_id_seq OWNED BY public.lcjfip_application_status.lcjfip_application_status_id;


--
-- Name: lcjfip_car_type; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_car_type (
    lcjfip_car_type_id integer NOT NULL,
    name character varying(100) NOT NULL,
    description character varying(500),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    effective_date date,
    effective_status boolean DEFAULT true NOT NULL,
    expiration_date date
);


ALTER TABLE public.lcjfip_car_type OWNER TO lcfs;

--
-- Name: TABLE lcjfip_car_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_car_type IS 'Lookup of Canadian Aviation Regulations (CAR) operation types an LCJFIP applicant can hold. Linked to applications through lcjfip_application_car_type.';


--
-- Name: COLUMN lcjfip_car_type.lcjfip_car_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_car_type.lcjfip_car_type_id IS 'Unique identifier for the CAR type.';


--
-- Name: COLUMN lcjfip_car_type.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_car_type.name IS 'Option label shown in the select list, e.g. ''CAR 705 - Airline operations''.';


--
-- Name: COLUMN lcjfip_car_type.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_car_type.description IS 'Description of the CAR type.';


--
-- Name: COLUMN lcjfip_car_type.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_car_type.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN lcjfip_car_type.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_car_type.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN lcjfip_car_type.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_car_type.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN lcjfip_car_type.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_car_type.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN lcjfip_car_type.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_car_type.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN lcjfip_car_type.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_car_type.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN lcjfip_car_type.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_car_type.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN lcjfip_car_type.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_car_type.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: lcjfip_car_type_lcjfip_car_type_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.lcjfip_car_type_lcjfip_car_type_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.lcjfip_car_type_lcjfip_car_type_id_seq OWNER TO lcfs;

--
-- Name: lcjfip_car_type_lcjfip_car_type_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.lcjfip_car_type_lcjfip_car_type_id_seq OWNED BY public.lcjfip_car_type.lcjfip_car_type_id;


--
-- Name: lcjfip_certificate_type; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_certificate_type (
    lcjfip_certificate_type_id integer NOT NULL,
    name character varying(100) NOT NULL,
    description character varying(500),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    effective_date date,
    effective_status boolean DEFAULT true NOT NULL,
    expiration_date date
);


ALTER TABLE public.lcjfip_certificate_type OWNER TO lcfs;

--
-- Name: TABLE lcjfip_certificate_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_certificate_type IS 'Lookup of air operator certificate types for LCJFIP applicants.';


--
-- Name: COLUMN lcjfip_certificate_type.lcjfip_certificate_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_certificate_type.lcjfip_certificate_type_id IS 'Unique identifier for the certificate type.';


--
-- Name: COLUMN lcjfip_certificate_type.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_certificate_type.name IS 'Option label shown in the select list, e.g. ''Domestic''.';


--
-- Name: COLUMN lcjfip_certificate_type.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_certificate_type.description IS 'Description of the certificate type.';


--
-- Name: COLUMN lcjfip_certificate_type.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_certificate_type.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN lcjfip_certificate_type.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_certificate_type.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN lcjfip_certificate_type.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_certificate_type.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN lcjfip_certificate_type.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_certificate_type.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN lcjfip_certificate_type.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_certificate_type.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN lcjfip_certificate_type.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_certificate_type.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN lcjfip_certificate_type.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_certificate_type.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN lcjfip_certificate_type.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_certificate_type.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: lcjfip_certificate_type_lcjfip_certificate_type_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.lcjfip_certificate_type_lcjfip_certificate_type_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.lcjfip_certificate_type_lcjfip_certificate_type_id_seq OWNER TO lcfs;

--
-- Name: lcjfip_certificate_type_lcjfip_certificate_type_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.lcjfip_certificate_type_lcjfip_certificate_type_id_seq OWNED BY public.lcjfip_certificate_type.lcjfip_certificate_type_id;


--
-- Name: lcjfip_feedstock_source; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_feedstock_source (
    lcjfip_feedstock_source_id integer NOT NULL,
    name character varying(100) NOT NULL,
    description character varying(500),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    effective_date date,
    effective_status boolean DEFAULT true NOT NULL,
    expiration_date date
);


ALTER TABLE public.lcjfip_feedstock_source OWNER TO lcfs;

--
-- Name: TABLE lcjfip_feedstock_source; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_feedstock_source IS 'Lookup of anticipated feedstock sources for LCJF purchases. Linked to purchase details through lcjfip_purchase_detail_feedstock.';


--
-- Name: COLUMN lcjfip_feedstock_source.lcjfip_feedstock_source_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_feedstock_source.lcjfip_feedstock_source_id IS 'Unique identifier for the feedstock source.';


--
-- Name: COLUMN lcjfip_feedstock_source.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_feedstock_source.name IS 'Option label shown in the select list, e.g. ''Used cooking oil (UCO)''.';


--
-- Name: COLUMN lcjfip_feedstock_source.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_feedstock_source.description IS 'Description of the feedstock source.';


--
-- Name: COLUMN lcjfip_feedstock_source.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_feedstock_source.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN lcjfip_feedstock_source.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_feedstock_source.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN lcjfip_feedstock_source.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_feedstock_source.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN lcjfip_feedstock_source.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_feedstock_source.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN lcjfip_feedstock_source.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_feedstock_source.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN lcjfip_feedstock_source.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_feedstock_source.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN lcjfip_feedstock_source.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_feedstock_source.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN lcjfip_feedstock_source.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_feedstock_source.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: lcjfip_feedstock_source_lcjfip_feedstock_source_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.lcjfip_feedstock_source_lcjfip_feedstock_source_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.lcjfip_feedstock_source_lcjfip_feedstock_source_id_seq OWNER TO lcfs;

--
-- Name: lcjfip_feedstock_source_lcjfip_feedstock_source_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.lcjfip_feedstock_source_lcjfip_feedstock_source_id_seq OWNED BY public.lcjfip_feedstock_source.lcjfip_feedstock_source_id;


--
-- Name: lcjfip_incentive_option; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_incentive_option (
    lcjfip_incentive_option_id integer NOT NULL,
    name character varying(100) NOT NULL,
    description character varying(500),
    incentive_type public.lcjfip_incentive_type_enum NOT NULL,
    requires_fuel_supplier boolean DEFAULT false NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    effective_date date,
    effective_status boolean DEFAULT true NOT NULL,
    expiration_date date
);


ALTER TABLE public.lcjfip_incentive_option OWNER TO lcfs;

--
-- Name: TABLE lcjfip_incentive_option; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_incentive_option IS 'Lookup of the incentive options an LCJFIP applicant can prefer. incentive_type sets the unit of the application''s incentive amounts.';


--
-- Name: COLUMN lcjfip_incentive_option.lcjfip_incentive_option_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.lcjfip_incentive_option_id IS 'Unique identifier for the incentive option.';


--
-- Name: COLUMN lcjfip_incentive_option.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.name IS 'Option label shown on the form, e.g. ''Cash incentive''.';


--
-- Name: COLUMN lcjfip_incentive_option.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.description IS 'Description of the incentive option.';


--
-- Name: COLUMN lcjfip_incentive_option.incentive_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.incentive_type IS 'Cash (amounts in CAD) or Credit (amounts in LCFS credits).';


--
-- Name: COLUMN lcjfip_incentive_option.requires_fuel_supplier; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.requires_fuel_supplier IS 'True when the applicant must name the fuel supplier that receives the incentive (fuel supplier incentive transfer).';


--
-- Name: COLUMN lcjfip_incentive_option.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN lcjfip_incentive_option.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN lcjfip_incentive_option.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN lcjfip_incentive_option.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN lcjfip_incentive_option.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN lcjfip_incentive_option.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN lcjfip_incentive_option.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN lcjfip_incentive_option.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_option.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: lcjfip_incentive_option_lcjfip_incentive_option_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.lcjfip_incentive_option_lcjfip_incentive_option_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.lcjfip_incentive_option_lcjfip_incentive_option_id_seq OWNER TO lcfs;

--
-- Name: lcjfip_incentive_option_lcjfip_incentive_option_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.lcjfip_incentive_option_lcjfip_incentive_option_id_seq OWNED BY public.lcjfip_incentive_option.lcjfip_incentive_option_id;


--
-- Name: lcjfip_incentive_rate; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_incentive_rate (
    lcjfip_incentive_rate_id integer NOT NULL,
    incentive_type public.lcjfip_incentive_type_enum NOT NULL,
    ci_lower_bound numeric(10,2),
    ci_upper_bound numeric(10,2),
    max_rate_per_litre numeric(10,4) NOT NULL,
    description character varying(200),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    effective_date date,
    effective_status boolean DEFAULT true NOT NULL,
    expiration_date date,
    CONSTRAINT ck_lcjfip_incentive_rate_ci_bounds_ordered CHECK (((ci_lower_bound IS NULL) OR (ci_upper_bound IS NULL) OR (ci_lower_bound < ci_upper_bound))),
    CONSTRAINT ck_lcjfip_incentive_rate_max_rate_positive CHECK ((max_rate_per_litre > (0)::numeric))
);


ALTER TABLE public.lcjfip_incentive_rate OWNER TO lcfs;

--
-- Name: TABLE lcjfip_incentive_rate; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_incentive_rate IS 'Maximum LCJFIP incentive per litre by incentive type and carbon intensity band. Lower bound exclusive, upper bound inclusive.';


--
-- Name: COLUMN lcjfip_incentive_rate.lcjfip_incentive_rate_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.lcjfip_incentive_rate_id IS 'Unique identifier for the incentive rate.';


--
-- Name: COLUMN lcjfip_incentive_rate.incentive_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.incentive_type IS 'Cash (rate in CAD per litre) or Credit (rate in LCFS credits per litre).';


--
-- Name: COLUMN lcjfip_incentive_rate.ci_lower_bound; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.ci_lower_bound IS 'Exclusive lower carbon intensity bound in gCO2e/MJ. NULL means no lower bound.';


--
-- Name: COLUMN lcjfip_incentive_rate.ci_upper_bound; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.ci_upper_bound IS 'Inclusive upper carbon intensity bound in gCO2e/MJ. NULL means no upper bound.';


--
-- Name: COLUMN lcjfip_incentive_rate.max_rate_per_litre; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.max_rate_per_litre IS 'Maximum incentive per litre of LCJF: CAD for Cash, LCFS credits for Credit.';


--
-- Name: COLUMN lcjfip_incentive_rate.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.description IS 'Band label shown on the form, e.g. ''CI less than or equal to 10 gCO2e/MJ''.';


--
-- Name: COLUMN lcjfip_incentive_rate.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN lcjfip_incentive_rate.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN lcjfip_incentive_rate.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN lcjfip_incentive_rate.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN lcjfip_incentive_rate.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN lcjfip_incentive_rate.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN lcjfip_incentive_rate.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN lcjfip_incentive_rate.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_incentive_rate.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: lcjfip_incentive_rate_lcjfip_incentive_rate_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.lcjfip_incentive_rate_lcjfip_incentive_rate_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.lcjfip_incentive_rate_lcjfip_incentive_rate_id_seq OWNER TO lcfs;

--
-- Name: lcjfip_incentive_rate_lcjfip_incentive_rate_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.lcjfip_incentive_rate_lcjfip_incentive_rate_id_seq OWNED BY public.lcjfip_incentive_rate.lcjfip_incentive_rate_id;


--
-- Name: lcjfip_purchase_detail; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_purchase_detail (
    lcjfip_purchase_detail_id integer NOT NULL,
    lcjfip_application_id integer NOT NULL,
    estimated_volume bigint,
    anticipated_delivery_date date,
    estimated_blend_percentage numeric(5,2),
    assumed_jet_a_price numeric(10,4),
    price_premium_from numeric(10,4),
    price_premium_to numeric(10,4),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    CONSTRAINT ck_lcjfip_purchase_detail_blend_percentage_range CHECK (((estimated_blend_percentage IS NULL) OR ((estimated_blend_percentage >= (0)::numeric) AND (estimated_blend_percentage <= (100)::numeric)))),
    CONSTRAINT ck_lcjfip_purchase_detail_jet_a_price_non_negative CHECK (((assumed_jet_a_price IS NULL) OR (assumed_jet_a_price >= (0)::numeric))),
    CONSTRAINT ck_lcjfip_purchase_detail_premium_non_negative CHECK ((((price_premium_from IS NULL) OR (price_premium_from >= (0)::numeric)) AND ((price_premium_to IS NULL) OR (price_premium_to >= (0)::numeric)))),
    CONSTRAINT ck_lcjfip_purchase_detail_premium_range_ordered CHECK (((price_premium_from IS NULL) OR (price_premium_to IS NULL) OR (price_premium_from <= price_premium_to))),
    CONSTRAINT ck_lcjfip_purchase_detail_volume_non_negative CHECK (((estimated_volume IS NULL) OR (estimated_volume >= 0)))
);


ALTER TABLE public.lcjfip_purchase_detail OWNER TO lcfs;

--
-- Name: TABLE lcjfip_purchase_detail; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_purchase_detail IS 'Low Carbon Jet Fuel purchase details on an LCJFIP application, one row per anticipated purchase.';


--
-- Name: COLUMN lcjfip_purchase_detail.lcjfip_purchase_detail_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail.lcjfip_purchase_detail_id IS 'Unique identifier for the purchase detail row.';


--
-- Name: COLUMN lcjfip_purchase_detail.lcjfip_application_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail.lcjfip_application_id IS 'LCJFIP application the purchase belongs to.';


--
-- Name: COLUMN lcjfip_purchase_detail.estimated_volume; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail.estimated_volume IS 'Estimated total volume for support, in litres.';


--
-- Name: COLUMN lcjfip_purchase_detail.anticipated_delivery_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail.anticipated_delivery_date IS 'Anticipated delivery completion date.';


--
-- Name: COLUMN lcjfip_purchase_detail.estimated_blend_percentage; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail.estimated_blend_percentage IS 'Estimated blend ratio: LCJF share of the blended jet fuel, as a percentage from 0 to 100.';


--
-- Name: COLUMN lcjfip_purchase_detail.assumed_jet_a_price; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail.assumed_jet_a_price IS 'Jet-A price assumed in the premium estimate, in CAD per litre.';


--
-- Name: COLUMN lcjfip_purchase_detail.price_premium_from; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail.price_premium_from IS 'Low end of the estimated LCJF price premium above Jet-A, in CAD per litre.';


--
-- Name: COLUMN lcjfip_purchase_detail.price_premium_to; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail.price_premium_to IS 'High end of the estimated LCJF price premium above Jet-A, in CAD per litre.';


--
-- Name: COLUMN lcjfip_purchase_detail.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN lcjfip_purchase_detail.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN lcjfip_purchase_detail.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN lcjfip_purchase_detail.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail.update_user IS 'The user who last updated this record in the database.';


--
-- Name: lcjfip_purchase_detail_feedstock; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.lcjfip_purchase_detail_feedstock (
    lcjfip_purchase_detail_id integer NOT NULL,
    feedstock_source_id integer NOT NULL
);


ALTER TABLE public.lcjfip_purchase_detail_feedstock OWNER TO lcfs;

--
-- Name: TABLE lcjfip_purchase_detail_feedstock; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.lcjfip_purchase_detail_feedstock IS 'Anticipated feedstock sources of an LCJF purchase detail row.';


--
-- Name: COLUMN lcjfip_purchase_detail_feedstock.lcjfip_purchase_detail_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail_feedstock.lcjfip_purchase_detail_id IS 'Purchase detail row.';


--
-- Name: COLUMN lcjfip_purchase_detail_feedstock.feedstock_source_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.lcjfip_purchase_detail_feedstock.feedstock_source_id IS 'Anticipated feedstock source of the purchase.';


--
-- Name: lcjfip_purchase_detail_lcjfip_purchase_detail_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.lcjfip_purchase_detail_lcjfip_purchase_detail_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.lcjfip_purchase_detail_lcjfip_purchase_detail_id_seq OWNER TO lcfs;

--
-- Name: lcjfip_purchase_detail_lcjfip_purchase_detail_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.lcjfip_purchase_detail_lcjfip_purchase_detail_id_seq OWNED BY public.lcjfip_purchase_detail.lcjfip_purchase_detail_id;


--
-- Name: level_of_equipment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.level_of_equipment (
    level_of_equipment_id integer NOT NULL,
    name character varying(500) NOT NULL,
    description text,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer
);


ALTER TABLE public.level_of_equipment OWNER TO lcfs;

--
-- Name: TABLE level_of_equipment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.level_of_equipment IS 'Represents a level of equipment for fuel supply equipments';


--
-- Name: COLUMN level_of_equipment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.level_of_equipment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN level_of_equipment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.level_of_equipment.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN level_of_equipment.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.level_of_equipment.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN level_of_equipment.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.level_of_equipment.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN level_of_equipment.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.level_of_equipment.display_order IS 'Relative rank in display sorting order';


--
-- Name: level_of_equipment_level_of_equipment_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.level_of_equipment_level_of_equipment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.level_of_equipment_level_of_equipment_id_seq OWNER TO lcfs;

--
-- Name: level_of_equipment_level_of_equipment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.level_of_equipment_level_of_equipment_id_seq OWNED BY public.level_of_equipment.level_of_equipment_id;


--
-- Name: location; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.location (
    id integer NOT NULL,
    city character varying(1000),
    province_state character varying(1000),
    country character varying(1000),
    latitude numeric(10,6),
    longitude numeric(10,6)
);


ALTER TABLE public.location OWNER TO lcfs;

--
-- Name: location_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.location_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.location_id_seq OWNER TO lcfs;

--
-- Name: location_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.location_id_seq OWNED BY public.location.id;


--
-- Name: login_bg_image; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.login_bg_image (
    login_bg_image_id integer NOT NULL,
    image_key character varying NOT NULL,
    file_name character varying(255) NOT NULL,
    display_name character varying(200) NOT NULL,
    caption character varying(500),
    is_active boolean DEFAULT false NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.login_bg_image OWNER TO lcfs;

--
-- Name: TABLE login_bg_image; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.login_bg_image IS 'Stores background images for the login screen, managed by administrators';


--
-- Name: COLUMN login_bg_image.image_key; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.login_bg_image.image_key IS 'S3 object key for the stored image file';


--
-- Name: COLUMN login_bg_image.file_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.login_bg_image.file_name IS 'Original filename of the uploaded image';


--
-- Name: COLUMN login_bg_image.display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.login_bg_image.display_name IS 'Photographer or author name displayed as image credit';


--
-- Name: COLUMN login_bg_image.caption; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.login_bg_image.caption IS 'Location or additional attribution text';


--
-- Name: COLUMN login_bg_image.is_active; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.login_bg_image.is_active IS 'Whether this image is the current active login screen background';


--
-- Name: login_bg_image_login_bg_image_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.login_bg_image_login_bg_image_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.login_bg_image_login_bg_image_id_seq OWNER TO lcfs;

--
-- Name: login_bg_image_login_bg_image_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.login_bg_image_login_bg_image_id_seq OWNED BY public.login_bg_image.login_bg_image_id;


--
-- Name: organization; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.organization (
    organization_id integer NOT NULL,
    organization_code character varying(4) NOT NULL,
    name character varying(500),
    operating_name character varying(500),
    email character varying(255),
    phone character varying(50),
    edrms_record character varying(100),
    total_balance bigint DEFAULT '0'::bigint NOT NULL,
    reserved_balance bigint DEFAULT '0'::bigint NOT NULL,
    count_transfers_in_progress integer DEFAULT 0 NOT NULL,
    organization_status_id integer,
    organization_type_id integer,
    organization_address_id integer,
    organization_attorney_address_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date,
    records_address character varying(2000),
    credit_trading_enabled boolean DEFAULT false NOT NULL,
    credit_market_contact_name character varying(500),
    credit_market_contact_email character varying(255),
    credit_market_contact_phone character varying(50),
    credit_market_is_seller boolean DEFAULT false NOT NULL,
    credit_market_is_buyer boolean DEFAULT false NOT NULL,
    credits_to_sell integer DEFAULT 0 NOT NULL,
    display_in_credit_market boolean DEFAULT false NOT NULL,
    contact_name character varying(500),
    has_representative_agreement boolean DEFAULT false NOT NULL,
    representative_organization_name character varying(500),
    bceid_business_guid character varying(64),
    bceid_business_name character varying(500)
);


ALTER TABLE public.organization OWNER TO lcfs;

--
-- Name: TABLE organization; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.organization IS 'Contains a list of all of the recognized Part 3 fuel suppliers, both past and present, as well as an entry for the government which is also considered an organization.';


--
-- Name: COLUMN organization.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.organization_id IS 'Unique identifier for the organization';


--
-- Name: COLUMN organization.organization_code; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.organization_code IS 'Unique 4-character alphanumeric ID';


--
-- Name: COLUMN organization.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.name IS 'Organization''s legal name';


--
-- Name: COLUMN organization.operating_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.operating_name IS 'Organization''s Operating name';


--
-- Name: COLUMN organization.email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.email IS 'Organization''s email address';


--
-- Name: COLUMN organization.phone; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.phone IS 'Organization''s phone number';


--
-- Name: COLUMN organization.edrms_record; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.edrms_record IS 'Organization''s EDRMS record number';


--
-- Name: COLUMN organization.total_balance; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.total_balance IS 'The total balance of compliance units for the specified organization.';


--
-- Name: COLUMN organization.reserved_balance; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.reserved_balance IS 'The reserved balance of compliance units for the specified organization.';


--
-- Name: COLUMN organization.count_transfers_in_progress; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.count_transfers_in_progress IS 'The count of transfers in progress for the specified organization.';


--
-- Name: COLUMN organization.organization_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.organization_type_id IS 'Organization''s type';


--
-- Name: COLUMN organization.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN organization.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN organization.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN organization.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN organization.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN organization.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN organization.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: COLUMN organization.records_address; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.records_address IS 'Organization''s address in BC where records are maintained';


--
-- Name: COLUMN organization.credit_trading_enabled; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.credit_trading_enabled IS 'Whether the organization is enabled for credit trading market participation';


--
-- Name: COLUMN organization.credit_market_contact_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.credit_market_contact_name IS 'Contact name for credit trading market (if different from organization)';


--
-- Name: COLUMN organization.credit_market_contact_email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.credit_market_contact_email IS 'Contact email for credit trading market (if different from organization)';


--
-- Name: COLUMN organization.credit_market_contact_phone; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.credit_market_contact_phone IS 'Contact phone for credit trading market (if different from organization)';


--
-- Name: COLUMN organization.credit_market_is_seller; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.credit_market_is_seller IS 'Whether the organization is interested in selling credits';


--
-- Name: COLUMN organization.credit_market_is_buyer; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.credit_market_is_buyer IS 'Whether the organization is interested in buying credits';


--
-- Name: COLUMN organization.credits_to_sell; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.credits_to_sell IS 'Number of credits the organization wants to sell';


--
-- Name: COLUMN organization.display_in_credit_market; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.display_in_credit_market IS 'Whether the organization should be displayed in the credit trading market';


--
-- Name: COLUMN organization.contact_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.contact_name IS 'Organization''s contact name';


--
-- Name: COLUMN organization.has_representative_agreement; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.has_representative_agreement IS 'Whether the organization has authorized a third party to report on its behalf';


--
-- Name: COLUMN organization.representative_organization_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.representative_organization_name IS 'Name of the third-party organization that reports on behalf of this organization';


--
-- Name: COLUMN organization.bceid_business_guid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.bceid_business_guid IS 'BCeID business GUID that the organization''s BCeID users belong to, stored in upper case. Null until populated.';


--
-- Name: COLUMN organization.bceid_business_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization.bceid_business_name IS 'BCeID business legal name recorded with the GUID, for display and review only';


--
-- Name: user_profile; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.user_profile (
    user_profile_id integer NOT NULL,
    keycloak_user_id character varying(150),
    keycloak_email character varying(255),
    keycloak_username character varying(150) NOT NULL,
    email character varying(255),
    title character varying(100),
    phone character varying(50),
    mobile_phone character varying(50),
    first_name character varying(100),
    last_name character varying(100),
    is_active boolean NOT NULL,
    organization_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.user_profile OWNER TO lcfs;

--
-- Name: TABLE user_profile; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.user_profile IS 'Users who may access the application';


--
-- Name: COLUMN user_profile.keycloak_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.keycloak_user_id IS 'Unique id returned from Keycloak';


--
-- Name: COLUMN user_profile.keycloak_email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.keycloak_email IS 'keycloak email address';


--
-- Name: COLUMN user_profile.keycloak_username; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.keycloak_username IS 'keycloak Username';


--
-- Name: COLUMN user_profile.email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.email IS 'Primary email address';


--
-- Name: COLUMN user_profile.title; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.title IS 'Professional Title';


--
-- Name: COLUMN user_profile.phone; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.phone IS 'Primary phone number';


--
-- Name: COLUMN user_profile.mobile_phone; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.mobile_phone IS 'Mobile phone number';


--
-- Name: COLUMN user_profile.first_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.first_name IS 'First name';


--
-- Name: COLUMN user_profile.last_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.last_name IS 'Last name';


--
-- Name: COLUMN user_profile.is_active; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.is_active IS 'Is the user active?';


--
-- Name: COLUMN user_profile.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN user_profile.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN user_profile.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN user_profile.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_profile.update_user IS 'The user who last updated this record in the database.';


--
-- Name: v_compliance_report; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.v_compliance_report AS
 WITH latest_versions AS (
         SELECT DISTINCT cr.compliance_report_group_uuid,
            first_value(cr.version) OVER (PARTITION BY cr.compliance_report_group_uuid ORDER BY cr.version DESC) AS max_version,
            first_value(cr.current_status_id) OVER (PARTITION BY cr.compliance_report_group_uuid ORDER BY cr.version DESC) AS latest_status_id,
            first_value(crs.status) OVER (PARTITION BY cr.compliance_report_group_uuid ORDER BY cr.version DESC) AS latest_status,
            first_value(cr.supplemental_initiator) OVER (PARTITION BY cr.compliance_report_group_uuid ORDER BY cr.version DESC) AS latest_supplemental_initiator,
            first_value(cr.create_date) OVER (PARTITION BY cr.compliance_report_group_uuid ORDER BY cr.version DESC) AS latest_supplemental_create_date
           FROM (public.compliance_report cr
             JOIN public.compliance_report_status crs ON ((cr.current_status_id = crs.compliance_report_status_id)))
        ), versioned_reports AS (
         SELECT cr.compliance_report_id,
            cr.compliance_period_id,
            cr.organization_id,
            cr.current_status_id,
            cr.transaction_id,
            cr.compliance_report_group_uuid,
            cr.legacy_id,
            cr.version,
            cr.supplemental_initiator,
            cr.reporting_frequency,
            cr.nickname,
            cr.supplemental_note,
            cr.create_date,
            cr.update_date,
            cr.create_user,
            cr.update_user,
            cr.assessment_statement,
            cr.assigned_analyst_id,
            crs.status,
            row_number() OVER (PARTITION BY cr.compliance_report_group_uuid ORDER BY cr.version DESC) AS version_rank,
            lws.latest_supplemental_initiator,
            lws.latest_supplemental_create_date,
            lws.latest_status
           FROM ((public.compliance_report cr
             JOIN public.compliance_report_status crs ON ((cr.current_status_id = crs.compliance_report_status_id)))
             JOIN latest_versions lws ON (((cr.compliance_report_group_uuid)::text = (lws.compliance_report_group_uuid)::text)))
        ), selected_reports AS (
         SELECT vr.compliance_report_id,
            vr.compliance_period_id,
            vr.organization_id,
            vr.current_status_id,
            vr.transaction_id,
            vr.compliance_report_group_uuid,
            vr.legacy_id,
            vr.version,
            vr.supplemental_initiator,
            vr.reporting_frequency,
            vr.nickname,
            vr.supplemental_note,
            vr.create_date,
            vr.update_date,
            vr.create_user,
            vr.update_user,
            vr.assessment_statement,
            vr.assigned_analyst_id,
            vr.status,
            vr.version_rank,
            vr.latest_supplemental_initiator,
            vr.latest_supplemental_create_date,
            vr.latest_status
           FROM versioned_reports vr
          WHERE ((vr.version_rank = 1) OR ((vr.version_rank = 2) AND ((vr.latest_status = ANY (ARRAY['Draft'::public.compliancereportstatusenum, 'Analyst_adjustment'::public.compliancereportstatusenum])) OR (vr.latest_supplemental_initiator = 'GOVERNMENT_REASSESSMENT'::public.supplementalinitiatortype))))
        )
 SELECT DISTINCT sr.compliance_report_id,
    sr.compliance_report_group_uuid,
    sr.version,
    cp.compliance_period_id,
    cp.description AS compliance_period,
    o.organization_id,
    o.name AS organization_name,
    sr.nickname AS report_type,
    sr.current_status_id AS report_status_id,
        CASE
            WHEN ((sr.latest_status = 'Draft'::public.compliancereportstatusenum) AND (sr.version_rank = 2) AND (sr.latest_supplemental_initiator = 'GOVERNMENT_INITIATED'::public.supplementalinitiatortype)) THEN 'Supplemental_requested'::public.compliancereportstatusenum
            ELSE sr.status
        END AS report_status,
    sr.update_date,
    sr.supplemental_initiator,
    sr.reporting_frequency,
    sr.legacy_id,
    sr.transaction_id,
    sr.assessment_statement,
    (sr.version_rank = 1) AS is_latest,
    sr.latest_supplemental_initiator AS latest_report_supplemental_initiator,
    sr.latest_supplemental_create_date,
    sr.latest_status,
    sr.assigned_analyst_id,
    up.first_name AS assigned_analyst_first_name,
    up.last_name AS assigned_analyst_last_name
   FROM (((selected_reports sr
     JOIN public.compliance_period cp ON ((sr.compliance_period_id = cp.compliance_period_id)))
     JOIN public.organization o ON ((sr.organization_id = o.organization_id)))
     LEFT JOIN public.user_profile up ON ((sr.assigned_analyst_id = up.user_profile_id)))
  ORDER BY sr.compliance_report_group_uuid, sr.version DESC;


ALTER VIEW public.v_compliance_report OWNER TO lcfs;

--
-- Name: mv_compliance_report_count; Type: MATERIALIZED VIEW; Schema: public; Owner: lcfs
--

CREATE MATERIALIZED VIEW public.mv_compliance_report_count AS
 SELECT (report_status)::character varying AS status,
    count(*) AS count
   FROM public.v_compliance_report vcr
  WHERE ((report_status_id <> 1) AND (((report_status)::character varying)::text = ANY ((ARRAY['Submitted'::character varying, 'Recommended_by_analyst'::character varying, 'Recommended_by_manager'::character varying, 'Analyst_adjustment'::character varying])::text[])) AND (version = ( SELECT max(cr.version) AS max
           FROM public.compliance_report cr
          WHERE (((vcr.compliance_report_group_uuid)::text = (cr.compliance_report_group_uuid)::text) AND (cr.current_status_id <> 1)))))
  GROUP BY (report_status)::character varying
  ORDER BY (report_status)::character varying DESC
  WITH NO DATA;


ALTER MATERIALIZED VIEW public.mv_compliance_report_count OWNER TO lcfs;

--
-- Name: transaction; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.transaction (
    transaction_id integer NOT NULL,
    compliance_units bigint,
    organization_id integer,
    transaction_action public.transaction_action_enum,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.transaction OWNER TO lcfs;

--
-- Name: TABLE transaction; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.transaction IS 'Contains a list of all of the government to organization and Organization to Organization transaction.';


--
-- Name: COLUMN transaction.transaction_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transaction.transaction_id IS 'Unique identifier for the transactions';


--
-- Name: COLUMN transaction.compliance_units; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transaction.compliance_units IS 'Compliance Units';


--
-- Name: COLUMN transaction.transaction_action; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transaction.transaction_action IS 'Action type for the transaction, e.g., Adjustment, Reserved, or Released.';


--
-- Name: COLUMN transaction.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transaction.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN transaction.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transaction.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN transaction.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transaction.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN transaction.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transaction.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN transaction.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transaction.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN transaction.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transaction.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN transaction.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transaction.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: transfer; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.transfer (
    transfer_id integer NOT NULL,
    from_organization_id integer,
    to_organization_id integer,
    from_transaction_id integer,
    to_transaction_id integer,
    agreement_date timestamp without time zone,
    transaction_effective_date timestamp without time zone,
    price_per_unit numeric(10,2),
    quantity bigint,
    transfer_category_id integer,
    current_status_id integer,
    recommendation public.transfer_recommendation_enum,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    is_a1_category boolean DEFAULT false NOT NULL
);


ALTER TABLE public.transfer OWNER TO lcfs;

--
-- Name: TABLE transfer; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.transfer IS 'Records of tranfer from Organization to Organization';


--
-- Name: COLUMN transfer.transfer_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer.transfer_id IS 'Unique identifier for the org to org transfer record';


--
-- Name: COLUMN transfer.agreement_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer.agreement_date IS 'Agreement date of the transfer';


--
-- Name: COLUMN transfer.transaction_effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer.transaction_effective_date IS 'transaction effective date';


--
-- Name: COLUMN transfer.price_per_unit; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer.price_per_unit IS 'Price per unit with two decimal places';


--
-- Name: COLUMN transfer.quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer.quantity IS 'Quantity of units';


--
-- Name: COLUMN transfer.recommendation; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer.recommendation IS 'Analyst recommendation for the transfer.';


--
-- Name: COLUMN transfer.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN transfer.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN transfer.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN transfer.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN transfer.is_a1_category; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer.is_a1_category IS 'Flag for credit transfers completed in less than 30 days.';


--
-- Name: transfer_category; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.transfer_category (
    transfer_category_id integer NOT NULL,
    category public.transfercategoryenum,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.transfer_category OWNER TO lcfs;

--
-- Name: TABLE transfer_category; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.transfer_category IS 'Transfer Category';


--
-- Name: COLUMN transfer_category.transfer_category_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_category.transfer_category_id IS 'Unique identifier for the transfer category';


--
-- Name: COLUMN transfer_category.category; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_category.category IS 'Transfer category';


--
-- Name: COLUMN transfer_category.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_category.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN transfer_category.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_category.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN transfer_category.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_category.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN transfer_category.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_category.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN transfer_category.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_category.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN transfer_category.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_category.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN transfer_category.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_category.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: transfer_comment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.transfer_comment (
    transfer_comment_id integer NOT NULL,
    transfer_id integer NOT NULL,
    comment text,
    comment_source public.transfer_comment_source_enum NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.transfer_comment OWNER TO lcfs;

--
-- Name: TABLE transfer_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.transfer_comment IS 'Stores comments for each transfer.';


--
-- Name: COLUMN transfer_comment.transfer_comment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_comment.transfer_comment_id IS 'Identifier for the transfer comment.';


--
-- Name: COLUMN transfer_comment.transfer_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_comment.transfer_id IS 'Foreign key to the transfer table.';


--
-- Name: COLUMN transfer_comment.comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_comment.comment IS 'Text content of the comment.';


--
-- Name: COLUMN transfer_comment.comment_source; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_comment.comment_source IS 'Defines who made the comment: FROM_ORG, TO_ORG, or GOVERNMENT.';


--
-- Name: COLUMN transfer_comment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_comment.create_date IS 'Timestamp for when this record was first created.';


--
-- Name: COLUMN transfer_comment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_comment.update_date IS 'Timestamp for the most recent update to this record.';


--
-- Name: COLUMN transfer_comment.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_comment.create_user IS 'Username or identifier of the user who created this record.';


--
-- Name: COLUMN transfer_comment.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_comment.update_user IS 'Username or identifier of the user who last updated this record.';


--
-- Name: transfer_history; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.transfer_history (
    transfer_history_id integer NOT NULL,
    transfer_id integer,
    transfer_status_id integer,
    user_profile_id integer,
    display_name character varying(255),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.transfer_history OWNER TO lcfs;

--
-- Name: TABLE transfer_history; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.transfer_history IS 'Records the status changes of a transfer.';


--
-- Name: COLUMN transfer_history.transfer_history_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_history.transfer_history_id IS 'Unique identifier for the transfer history record';


--
-- Name: COLUMN transfer_history.user_profile_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_history.user_profile_id IS 'Foreign key to user_profile';


--
-- Name: COLUMN transfer_history.display_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_history.display_name IS 'Display name for the transfer history record';


--
-- Name: COLUMN transfer_history.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_history.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN transfer_history.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_history.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN transfer_history.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_history.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN transfer_history.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_history.update_user IS 'The user who last updated this record in the database.';


--
-- Name: transfer_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.transfer_status (
    transfer_status_id integer NOT NULL,
    status public.transfer_type_enum,
    visible_to_transferor boolean,
    visible_to_transferee boolean,
    visible_to_government boolean,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer
);


ALTER TABLE public.transfer_status OWNER TO lcfs;

--
-- Name: TABLE transfer_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.transfer_status IS 'Represents a Transfer Status';


--
-- Name: COLUMN transfer_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_status.status IS 'Transfer Status';


--
-- Name: COLUMN transfer_status.visible_to_transferor; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_status.visible_to_transferor IS 'Visibility for transferor entities';


--
-- Name: COLUMN transfer_status.visible_to_transferee; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_status.visible_to_transferee IS 'Visibility for transferee entities';


--
-- Name: COLUMN transfer_status.visible_to_government; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_status.visible_to_government IS 'Visibility for government entities';


--
-- Name: COLUMN transfer_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_status.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN transfer_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_status.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN transfer_status.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_status.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN transfer_status.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_status.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN transfer_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_status.display_order IS 'Relative rank in display sorting order';


--
-- Name: mv_transaction_aggregate; Type: MATERIALIZED VIEW; Schema: public; Owner: lcfs
--

CREATE MATERIALIZED VIEW public.mv_transaction_aggregate AS
 WITH all_transactions AS (
         SELECT t.transfer_id AS transaction_id,
            'Transfer'::text AS transaction_type,
            NULL::text AS description,
            org_from.organization_id AS from_organization_id,
            org_from.name AS from_organization,
            org_to.organization_id AS to_organization_id,
            org_to.name AS to_organization,
            t.quantity,
            t.price_per_unit,
            (ts.status)::text AS status,
                CASE
                    WHEN (ts.status = 'Recorded'::public.transfer_type_enum) THEN (EXTRACT(year FROM COALESCE((t.transaction_effective_date)::date, ( SELECT ((th.create_date AT TIME ZONE 'America/Vancouver'::text))::date AS timezone
                       FROM public.transfer_history th
                      WHERE ((th.transfer_id = t.transfer_id) AND (th.transfer_status_id = 6))
                     LIMIT 1))))::text
                    ELSE 'N/A'::text
                END AS compliance_period,
            ( SELECT tc_1.comment
                   FROM public.transfer_comment tc_1
                  WHERE ((tc_1.transfer_id = t.transfer_id) AND (tc_1.comment_source = 'FROM_ORG'::public.transfer_comment_source_enum))
                 LIMIT 1) AS from_org_comment,
            ( SELECT tc_1.comment
                   FROM public.transfer_comment tc_1
                  WHERE ((tc_1.transfer_id = t.transfer_id) AND (tc_1.comment_source = 'TO_ORG'::public.transfer_comment_source_enum))
                 LIMIT 1) AS to_org_comment,
            ( SELECT tc_1.comment
                   FROM public.transfer_comment tc_1
                  WHERE ((tc_1.transfer_id = t.transfer_id) AND (tc_1.comment_source = 'GOVERNMENT'::public.transfer_comment_source_enum))
                 LIMIT 1) AS government_comment,
            tc.category,
            ( SELECT ((th.create_date AT TIME ZONE 'America/Vancouver'::text))::date AS timezone
                   FROM public.transfer_history th
                  WHERE ((th.transfer_id = t.transfer_id) AND (th.transfer_status_id = 6))
                 LIMIT 1) AS recorded_date,
            NULL::date AS approved_date,
            (t.transaction_effective_date)::date AS transaction_effective_date,
            t.update_date,
            t.create_date
           FROM ((((public.transfer t
             JOIN public.organization org_from ON ((t.from_organization_id = org_from.organization_id)))
             JOIN public.organization org_to ON ((t.to_organization_id = org_to.organization_id)))
             JOIN public.transfer_status ts ON ((t.current_status_id = ts.transfer_status_id)))
             LEFT JOIN public.transfer_category tc ON ((t.transfer_category_id = tc.transfer_category_id)))
        UNION ALL
         SELECT ia.initiative_agreement_id AS transaction_id,
            'InitiativeAgreement'::text AS transaction_type,
            NULL::text AS description,
            NULL::integer AS from_organization_id,
            NULL::character varying AS from_organization,
            org.organization_id AS to_organization_id,
            org.name AS to_organization,
            ia.compliance_units AS quantity,
            NULL::numeric AS price_per_unit,
            (ias.status)::text AS status,
            (EXTRACT(year FROM (ia.transaction_effective_date)::date))::text AS compliance_period,
            NULL::text AS from_org_comment,
            NULL::text AS to_org_comment,
            ia.gov_comment AS government_comment,
            NULL::public.transfercategoryenum AS category,
            NULL::date AS recorded_date,
            ( SELECT ((iah.create_date AT TIME ZONE 'America/Vancouver'::text))::date AS timezone
                   FROM public.initiative_agreement_history iah
                  WHERE ((iah.initiative_agreement_id = ia.initiative_agreement_id) AND (iah.initiative_agreement_status_id = 3))
                 LIMIT 1) AS approved_date,
            (ia.transaction_effective_date)::date AS transaction_effective_date,
            ia.update_date,
            ia.create_date
           FROM ((public.initiative_agreement ia
             JOIN public.organization org ON ((ia.to_organization_id = org.organization_id)))
             JOIN public.initiative_agreement_status ias ON ((ia.current_status_id = ias.initiative_agreement_status_id)))
        UNION ALL
         SELECT aa.admin_adjustment_id AS transaction_id,
            'AdminAdjustment'::text AS transaction_type,
            NULL::text AS description,
            NULL::integer AS from_organization_id,
            NULL::character varying AS from_organization,
            org.organization_id AS to_organization_id,
            org.name AS to_organization,
            aa.compliance_units AS quantity,
            NULL::numeric AS price_per_unit,
            (aas.status)::text AS status,
            (EXTRACT(year FROM (aa.transaction_effective_date)::date))::text AS compliance_period,
            NULL::text AS from_org_comment,
            NULL::text AS to_org_comment,
            aa.gov_comment AS government_comment,
            NULL::public.transfercategoryenum AS category,
            NULL::date AS recorded_date,
            ( SELECT ((aah.create_date AT TIME ZONE 'America/Vancouver'::text))::date AS timezone
                   FROM public.admin_adjustment_history aah
                  WHERE ((aah.admin_adjustment_id = aa.admin_adjustment_id) AND (aah.admin_adjustment_status_id = 3))
                 LIMIT 1) AS approved_date,
            (aa.transaction_effective_date)::date AS transaction_effective_date,
            aa.update_date,
            aa.create_date
           FROM ((public.admin_adjustment aa
             JOIN public.organization org ON ((aa.to_organization_id = org.organization_id)))
             JOIN public.admin_adjustment_status aas ON ((aa.current_status_id = aas.admin_adjustment_status_id)))
        UNION ALL
         SELECT ag.aggregator_issuance_id AS transaction_id,
            'AggregatorIssuance'::text AS transaction_type,
            NULL::text AS description,
            NULL::integer AS from_organization_id,
            NULL::character varying AS from_organization,
            org.organization_id AS to_organization_id,
            org.name AS to_organization,
            ag.compliance_units AS quantity,
            NULL::numeric AS price_per_unit,
            'Recorded'::text AS status,
            (EXTRACT(year FROM (ag.transaction_effective_date)::date))::text AS compliance_period,
            NULL::text AS from_org_comment,
            NULL::text AS to_org_comment,
            ag.gov_comment AS government_comment,
            NULL::public.transfercategoryenum AS category,
            (ag.recorded_date)::date AS recorded_date,
            NULL::date AS approved_date,
            (ag.transaction_effective_date)::date AS transaction_effective_date,
            ag.update_date,
            ag.create_date
           FROM (public.aggregator_issuance ag
             JOIN public.organization org ON ((ag.to_organization_id = org.organization_id)))
          WHERE (COALESCE(ag.effective_status, true) = true)
        UNION ALL
         SELECT cr.compliance_report_id AS transaction_id,
            'ComplianceReport'::text AS transaction_type,
            cr.nickname AS description,
            NULL::integer AS from_organization_id,
            NULL::character varying AS from_organization,
            org.organization_id AS to_organization_id,
            org.name AS to_organization,
            tr.compliance_units AS quantity,
            NULL::numeric AS price_per_unit,
            (crs.status)::text AS status,
            cp.description AS compliance_period,
            NULL::text AS from_org_comment,
            NULL::text AS to_org_comment,
            NULL::text AS government_comment,
            NULL::public.transfercategoryenum AS category,
            NULL::date AS recorded_date,
            NULL::date AS approved_date,
            NULL::date AS transaction_effective_date,
            cr.update_date,
            cr.create_date
           FROM ((((public.compliance_report cr
             JOIN public.organization org ON ((cr.organization_id = org.organization_id)))
             JOIN public.compliance_report_status crs ON ((cr.current_status_id = crs.compliance_report_status_id)))
             JOIN public.compliance_period cp ON ((cr.compliance_period_id = cp.compliance_period_id)))
             JOIN public.transaction tr ON (((cr.transaction_id = tr.transaction_id) AND (cr.transaction_id IS NOT NULL))))
          WHERE (crs.status = ANY (ARRAY['Assessed'::public.compliancereportstatusenum, 'Reassessed'::public.compliancereportstatusenum]))
        UNION ALL
         SELECT t.transaction_id,
            'StandaloneTransaction'::text AS transaction_type,
            NULL::text AS description,
            NULL::integer AS from_organization_id,
            NULL::character varying AS from_organization,
            org.organization_id AS to_organization_id,
            org.name AS to_organization,
            t.compliance_units AS quantity,
            NULL::numeric AS price_per_unit,
                CASE
                    WHEN COALESCE(t.effective_status, true) THEN 'Recorded'::text
                    ELSE 'Inactive'::text
                END AS status,
            (EXTRACT(year FROM COALESCE(t.effective_date, ((t.create_date AT TIME ZONE 'America/Vancouver'::text))::date)))::text AS compliance_period,
            NULL::text AS from_org_comment,
            NULL::text AS to_org_comment,
            NULL::text AS government_comment,
            NULL::public.transfercategoryenum AS category,
            NULL::date AS recorded_date,
            NULL::date AS approved_date,
            COALESCE(t.effective_date, ((t.create_date AT TIME ZONE 'America/Vancouver'::text))::date) AS transaction_effective_date,
            COALESCE(t.update_date, t.create_date) AS update_date,
            t.create_date
           FROM (((((((public.transaction t
             JOIN public.organization org ON ((t.organization_id = org.organization_id)))
             LEFT JOIN public.compliance_report cr ON ((cr.transaction_id = t.transaction_id)))
             LEFT JOIN public.admin_adjustment aa ON ((aa.transaction_id = t.transaction_id)))
             LEFT JOIN public.initiative_agreement ia ON ((ia.transaction_id = t.transaction_id)))
             LEFT JOIN public.transfer tf_from ON ((tf_from.from_transaction_id = t.transaction_id)))
             LEFT JOIN public.transfer tf_to ON ((tf_to.to_transaction_id = t.transaction_id)))
             LEFT JOIN public.aggregator_issuance ag ON ((ag.transaction_id = t.transaction_id)))
          WHERE ((cr.transaction_id IS NULL) AND (aa.transaction_id IS NULL) AND (ia.transaction_id IS NULL) AND (tf_from.from_transaction_id IS NULL) AND (tf_to.to_transaction_id IS NULL) AND (ag.transaction_id IS NULL) AND (COALESCE(t.effective_status, true) = true))
        ), deduped AS (
         SELECT all_transactions.transaction_id,
            all_transactions.transaction_type,
            all_transactions.description,
            all_transactions.from_organization_id,
            all_transactions.from_organization,
            all_transactions.to_organization_id,
            all_transactions.to_organization,
            all_transactions.quantity,
            all_transactions.price_per_unit,
            all_transactions.status,
            all_transactions.compliance_period,
            all_transactions.from_org_comment,
            all_transactions.to_org_comment,
            all_transactions.government_comment,
            all_transactions.category,
            all_transactions.recorded_date,
            all_transactions.approved_date,
            all_transactions.transaction_effective_date,
            all_transactions.update_date,
            all_transactions.create_date,
            row_number() OVER (PARTITION BY all_transactions.transaction_id, all_transactions.transaction_type ORDER BY all_transactions.update_date DESC NULLS LAST, all_transactions.create_date DESC NULLS LAST) AS rn
           FROM all_transactions
        )
 SELECT transaction_id,
    transaction_type,
    description,
    from_organization_id,
    from_organization,
    to_organization_id,
    to_organization,
    quantity,
    price_per_unit,
    status,
    compliance_period,
    from_org_comment,
    to_org_comment,
    government_comment,
    category,
    recorded_date,
    approved_date,
    transaction_effective_date,
    update_date,
    create_date,
    rn
   FROM deduped
  WHERE (rn = 1)
  WITH NO DATA;


ALTER MATERIALIZED VIEW public.mv_transaction_aggregate OWNER TO lcfs;

--
-- Name: mv_credit_ledger; Type: MATERIALIZED VIEW; Schema: public; Owner: lcfs
--

CREATE MATERIALIZED VIEW public.mv_credit_ledger AS
 WITH base AS (
         SELECT t.transaction_id,
            t.transaction_type,
            t.compliance_period,
            t.from_organization_id AS organization_id,
            (- abs(t.quantity)) AS compliance_units,
            t.create_date,
            t.update_date
           FROM public.mv_transaction_aggregate t
          WHERE ((t.transaction_type = 'Transfer'::text) AND (t.status = 'Recorded'::text))
        UNION ALL
         SELECT t.transaction_id,
            t.transaction_type,
            t.compliance_period,
            t.to_organization_id,
            abs(t.quantity) AS abs,
            t.create_date,
            t.update_date
           FROM public.mv_transaction_aggregate t
          WHERE ((t.transaction_type = 'Transfer'::text) AND (t.status = 'Recorded'::text))
        UNION ALL
         SELECT t.transaction_id,
            t.transaction_type,
            t.compliance_period,
            t.to_organization_id AS organization_id,
            t.quantity,
            t.create_date,
            t.update_date
           FROM public.mv_transaction_aggregate t
          WHERE ((t.transaction_type = 'AdminAdjustment'::text) AND (t.status = 'Approved'::text))
        UNION ALL
         SELECT t.transaction_id,
            t.transaction_type,
            t.compliance_period,
            t.to_organization_id AS organization_id,
            t.quantity,
            t.create_date,
            t.update_date
           FROM public.mv_transaction_aggregate t
          WHERE ((t.transaction_type = 'InitiativeAgreement'::text) AND (t.status = 'Approved'::text))
        UNION ALL
         SELECT t.transaction_id,
            t.transaction_type,
            t.compliance_period,
            t.to_organization_id AS organization_id,
            t.quantity,
            t.create_date,
            t.update_date
           FROM public.mv_transaction_aggregate t
          WHERE ((t.transaction_type = 'ComplianceReport'::text) AND (t.status = 'Assessed'::text))
        UNION ALL
         SELECT t.transaction_id,
            t.transaction_type,
            t.compliance_period,
            t.to_organization_id AS organization_id,
            t.quantity,
            t.create_date,
            t.update_date
           FROM public.mv_transaction_aggregate t
          WHERE ((t.transaction_type = 'StandaloneTransaction'::text) AND (t.status = 'Recorded'::text))
        UNION ALL
         SELECT t.transaction_id,
            t.transaction_type,
            t.compliance_period,
            t.to_organization_id AS organization_id,
            t.quantity,
            t.create_date,
            t.update_date
           FROM public.mv_transaction_aggregate t
          WHERE ((t.transaction_type = 'AggregatorIssuance'::text) AND (t.status = 'Recorded'::text))
        )
 SELECT transaction_id,
    transaction_type,
    compliance_period,
    organization_id,
    compliance_units,
    sum(compliance_units) OVER (PARTITION BY organization_id ORDER BY update_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS available_balance,
    create_date,
    update_date
   FROM base
  WITH NO DATA;


ALTER MATERIALIZED VIEW public.mv_credit_ledger OWNER TO lcfs;

--
-- Name: mv_director_review_transaction_count; Type: MATERIALIZED VIEW; Schema: public; Owner: lcfs
--

CREATE MATERIALIZED VIEW public.mv_director_review_transaction_count AS
 SELECT 'transfers'::text AS transaction_type,
    count(*) FILTER (WHERE (t.current_status_id = 5)) AS count_for_review
   FROM public.transfer t
UNION ALL
 SELECT 'compliance_reports'::text AS transaction_type,
    count(*) FILTER (WHERE (cr.report_status_id = 4)) AS count_for_review
   FROM ( SELECT vcr.compliance_report_id,
            vcr.compliance_report_group_uuid,
            vcr.version,
            vcr.compliance_period_id,
            vcr.compliance_period,
            vcr.organization_id,
            vcr.organization_name,
            vcr.report_type,
            vcr.report_status_id,
            vcr.report_status,
            vcr.update_date,
            vcr.supplemental_initiator,
            vcr.reporting_frequency,
            vcr.legacy_id,
            vcr.transaction_id,
            vcr.assessment_statement,
            vcr.is_latest,
            vcr.latest_report_supplemental_initiator,
            vcr.latest_supplemental_create_date,
            vcr.latest_status,
            vcr.assigned_analyst_id,
            vcr.assigned_analyst_first_name,
            vcr.assigned_analyst_last_name,
            row_number() OVER (PARTITION BY vcr.compliance_period, vcr.compliance_report_group_uuid, vcr.organization_id ORDER BY vcr.version DESC) AS rn
           FROM (public.v_compliance_report vcr
             JOIN public.compliance_report_status crs ON (((crs.compliance_report_status_id = vcr.report_status_id) AND (crs.status <> ALL (ARRAY['Draft'::public.compliancereportstatusenum, 'Analyst_adjustment'::public.compliancereportstatusenum])))))) cr
  WHERE (cr.rn = 1)
UNION ALL
 SELECT 'initiative_agreements'::text AS transaction_type,
    count(*) FILTER (WHERE (ia.current_status_id = 2)) AS count_for_review
   FROM public.initiative_agreement ia
UNION ALL
 SELECT 'admin_adjustments'::text AS transaction_type,
    count(*) FILTER (WHERE (aa.current_status_id = 2)) AS count_for_review
   FROM public.admin_adjustment aa
UNION ALL
 SELECT 'fuel_codes'::text AS transaction_type,
    count(*) FILTER (WHERE (fc.fuel_status_id = 4)) AS count_for_review
   FROM public.fuel_code fc
  WITH NO DATA;


ALTER MATERIALIZED VIEW public.mv_director_review_transaction_count OWNER TO lcfs;

--
-- Name: v_fse_reporting_base; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.v_fse_reporting_base AS
 WITH equipment_uses AS (
         SELECT ceiu.charging_equipment_id,
            ceiu.charging_equipment_version,
            array_agg(eut.type ORDER BY eut.type) AS intended_uses
           FROM (public.charging_equipment_intended_use_association ceiu
             JOIN public.end_use_type eut ON ((ceiu.end_use_type_id = eut.end_use_type_id)))
          GROUP BY ceiu.charging_equipment_id, ceiu.charging_equipment_version
        ), equipment_users AS (
         SELECT ceiu2.charging_equipment_id,
            ceiu2.charging_equipment_version,
            array_agg(eut2.type_name ORDER BY eut2.type_name) AS intended_users
           FROM (public.charging_equipment_intended_user_association ceiu2
             JOIN public.end_user_type eut2 ON ((ceiu2.end_user_type_id = eut2.end_user_type_id)))
          GROUP BY ceiu2.charging_equipment_id, ceiu2.charging_equipment_version
        ), latest_crce AS (
         SELECT ranked_crce.charging_equipment_compliance_id,
            ranked_crce.charging_equipment_id,
            ranked_crce.compliance_report_id,
            ranked_crce.organization_id,
            ranked_crce.kwh_usage,
            ranked_crce.compliance_notes,
            ranked_crce.create_date,
            ranked_crce.update_date,
            ranked_crce.create_user,
            ranked_crce.update_user,
            ranked_crce.supply_from_date,
            ranked_crce.supply_to_date,
            ranked_crce.compliance_report_group_uuid,
            ranked_crce.charging_equipment_version,
            ranked_crce.is_active,
            ranked_crce.version,
            ranked_crce.action_type,
            ranked_crce.rn
           FROM ( SELECT crce_1.charging_equipment_compliance_id,
                    crce_1.charging_equipment_id,
                    crce_1.compliance_report_id,
                    crce_1.organization_id,
                    crce_1.kwh_usage,
                    crce_1.compliance_notes,
                    crce_1.create_date,
                    crce_1.update_date,
                    crce_1.create_user,
                    crce_1.update_user,
                    crce_1.supply_from_date,
                    crce_1.supply_to_date,
                    crce_1.compliance_report_group_uuid,
                    crce_1.charging_equipment_version,
                    crce_1.is_active,
                    crce_1.version,
                    crce_1.action_type,
                    row_number() OVER (PARTITION BY crce_1.compliance_report_group_uuid, crce_1.charging_equipment_id, crce_1.charging_equipment_version, crce_1.organization_id ORDER BY crce_1.version DESC, crce_1.charging_equipment_compliance_id DESC) AS rn
                   FROM public.compliance_report_charging_equipment crce_1) ranked_crce
          WHERE (ranked_crce.rn = 1)
        )
 SELECT DISTINCT crce.organization_id,
    ce.charging_equipment_id,
    ce.serial_number,
    ce.manufacturer,
    ce.model,
    (((ls.site_code)::text || '-'::text) || (ce.equipment_number)::text) AS registration_number,
    ls.site_name,
    ls.charging_site_id,
    ce.notes AS equipment_notes,
    crce.supply_from_date,
    crce.supply_to_date,
    crce.kwh_usage,
    crce.compliance_notes,
    crce.charging_equipment_compliance_id,
    crce.compliance_report_id,
    crce.compliance_report_group_uuid,
    crce.is_active,
    crce.version,
    crce.action_type,
    COALESCE(crce.charging_equipment_version, ce.version) AS charging_equipment_version,
    ls.street_address,
    ls.city,
    ls.postal_code,
    ls.latitude,
    ls.longitude,
    loe.name AS level_of_equipment,
    ce.level_of_equipment_id,
    ce.ports,
    ls.allocating_organization_name,
    eu.intended_uses,
    eus.intended_users,
    power_lookup.power_output,
        CASE
            WHEN ((crce.kwh_usage IS NULL) OR (crce.supply_from_date IS NULL) OR (crce.supply_to_date IS NULL) OR (power_lookup.power_output IS NULL) OR (power_lookup.power_output <= (0)::numeric) OR ((crce.supply_to_date)::date < (crce.supply_from_date)::date)) THEN NULL::integer
            ELSE (round((((crce.kwh_usage)::numeric / (((power_lookup.power_output)::numeric * (24)::numeric) * ((((crce.supply_to_date)::date - (crce.supply_from_date)::date) + 1))::numeric)) * (100)::numeric)))::integer
        END AS capacity_utilization_percent,
    ces.status AS charging_equipment_status
   FROM ((((((((latest_crce crce
     JOIN public.charging_equipment ce ON (((ce.charging_equipment_id = crce.charging_equipment_id) AND (ce.version = crce.charging_equipment_version))))
     JOIN public.charging_site cs_fk ON ((ce.charging_site_id = cs_fk.charging_site_id)))
     JOIN LATERAL ( SELECT cs.site_code,
            cs.site_name,
            cs.charging_site_id,
            cs.street_address,
            cs.city,
            cs.postal_code,
            cs.latitude,
            cs.longitude,
            cs.allocating_organization_name
           FROM public.charging_site cs
          WHERE ((cs.group_uuid)::text = (cs_fk.group_uuid)::text)
          ORDER BY cs.version DESC
         LIMIT 1) ls ON (true))
     JOIN public.level_of_equipment loe ON ((ce.level_of_equipment_id = loe.level_of_equipment_id)))
     JOIN public.charging_equipment_status ces ON ((ce.status_id = ces.charging_equipment_status_id)))
     LEFT JOIN equipment_uses eu ON (((ce.charging_equipment_id = eu.charging_equipment_id) AND (ce.version = eu.charging_equipment_version))))
     LEFT JOIN equipment_users eus ON (((ce.charging_equipment_id = eus.charging_equipment_id) AND (ce.version = eus.charging_equipment_version))))
     LEFT JOIN LATERAL ( SELECT cpo.charger_power_output AS power_output
           FROM ((public.charging_power_output cpo
             JOIN public.end_user_type eut_user ON ((cpo.end_user_type_id = eut_user.end_user_type_id)))
             LEFT JOIN public.end_use_type eut ON (((cpo.end_use_type_id = eut.end_use_type_id) AND (eut.type = ANY (COALESCE(eu.intended_uses, (ARRAY[]::character varying[])::text[]))))))
          WHERE ((cpo.level_of_equipment_id = ce.level_of_equipment_id) AND ((eut_user.type_name)::text = ANY ((COALESCE(eus.intended_users, ARRAY[]::character varying[]))::text[])))
          ORDER BY cpo.display_order NULLS FIRST
         LIMIT 1) power_lookup ON (true));


ALTER VIEW public.v_fse_reporting_base OWNER TO lcfs;

--
-- Name: mv_fse_reporting_base_pref; Type: MATERIALIZED VIEW; Schema: public; Owner: lcfs
--

CREATE MATERIALIZED VIEW public.mv_fse_reporting_base_pref AS
 WITH report_context AS (
         SELECT cr.compliance_report_id,
            cr.organization_id,
            cr.compliance_report_group_uuid
           FROM public.compliance_report cr
        ), latest_equipment AS (
         SELECT ce.charging_equipment_id,
            ce.charging_site_id,
            ce.group_uuid,
            ce.version,
            row_number() OVER (PARTITION BY ce.group_uuid ORDER BY ce.version DESC, ce.charging_equipment_id DESC) AS rn
           FROM public.charging_equipment ce
        ), equipment_uses AS (
         SELECT ceiu.charging_equipment_id,
            ceiu.charging_equipment_version,
            array_agg(eut.type ORDER BY eut.type) AS intended_uses
           FROM (public.charging_equipment_intended_use_association ceiu
             JOIN public.end_use_type eut ON ((ceiu.end_use_type_id = eut.end_use_type_id)))
          GROUP BY ceiu.charging_equipment_id, ceiu.charging_equipment_version
        ), equipment_users AS (
         SELECT ceiu2.charging_equipment_id,
            ceiu2.charging_equipment_version,
            array_agg(eut2.type_name ORDER BY eut2.type_name) AS intended_users
           FROM (public.charging_equipment_intended_user_association ceiu2
             JOIN public.end_user_type eut2 ON ((ceiu2.end_user_type_id = eut2.end_user_type_id)))
          GROUP BY ceiu2.charging_equipment_id, ceiu2.charging_equipment_version
        ), fallback_rows AS (
         SELECT ls.organization_id,
            ce.group_uuid AS charging_equipment_group_uuid,
            ce.charging_equipment_id,
            ce.serial_number,
            ce.manufacturer,
            ce.model,
            (((ls.site_code)::text || '-'::text) || (ce.equipment_number)::text) AS registration_number,
            ls.site_name,
            ls.charging_site_id,
            ce.notes AS equipment_notes,
            ce.version AS charging_equipment_version,
            ls.street_address,
            ls.city,
            ls.postal_code,
            ls.latitude,
            ls.longitude,
            loe.name AS level_of_equipment,
            ce.level_of_equipment_id,
            ce.ports,
            ls.allocating_organization_name,
            eu.intended_uses,
            eus.intended_users,
            power_lookup.power_output,
            NULL::integer AS capacity_utilization_percent,
            ces.status AS charging_equipment_status
           FROM ((((((((latest_equipment le
             JOIN public.charging_equipment ce ON (((le.charging_equipment_id = ce.charging_equipment_id) AND (le.version = ce.version))))
             JOIN public.charging_site cs_fk ON ((ce.charging_site_id = cs_fk.charging_site_id)))
             JOIN LATERAL ( SELECT cs.organization_id,
                    cs.site_code,
                    cs.site_name,
                    cs.charging_site_id,
                    cs.street_address,
                    cs.city,
                    cs.postal_code,
                    cs.latitude,
                    cs.longitude,
                    cs.allocating_organization_name
                   FROM public.charging_site cs
                  WHERE ((cs.group_uuid)::text = (cs_fk.group_uuid)::text)
                  ORDER BY cs.version DESC
                 LIMIT 1) ls ON (true))
             JOIN public.level_of_equipment loe ON ((ce.level_of_equipment_id = loe.level_of_equipment_id)))
             JOIN public.charging_equipment_status ces ON ((ce.status_id = ces.charging_equipment_status_id)))
             LEFT JOIN equipment_uses eu ON (((ce.charging_equipment_id = eu.charging_equipment_id) AND (ce.version = eu.charging_equipment_version))))
             LEFT JOIN equipment_users eus ON (((ce.charging_equipment_id = eus.charging_equipment_id) AND (ce.version = eus.charging_equipment_version))))
             LEFT JOIN LATERAL ( SELECT cpo.charger_power_output AS power_output
                   FROM ((public.charging_power_output cpo
                     JOIN public.end_user_type eut_user ON ((cpo.end_user_type_id = eut_user.end_user_type_id)))
                     LEFT JOIN public.end_use_type eut ON (((cpo.end_use_type_id = eut.end_use_type_id) AND (eut.type = ANY (COALESCE(eu.intended_uses, (ARRAY[]::character varying[])::text[]))))))
                  WHERE ((cpo.level_of_equipment_id = ce.level_of_equipment_id) AND ((eut_user.type_name)::text = ANY ((COALESCE(eus.intended_users, ARRAY[]::character varying[]))::text[])))
                  ORDER BY cpo.display_order NULLS FIRST
                 LIMIT 1) power_lookup ON (true))
          WHERE (le.rn = 1)
        ), matched_rows AS (
         SELECT x.organization_id,
            x.charging_equipment_id,
            x.serial_number,
            x.manufacturer,
            x.model,
            x.registration_number,
            x.site_name,
            x.charging_site_id,
            x.equipment_notes,
            x.supply_from_date,
            x.supply_to_date,
            x.kwh_usage,
            x.compliance_notes,
            x.charging_equipment_compliance_id,
            x.compliance_report_id,
            x.compliance_report_group_uuid,
            x.is_active,
            x.version,
            x.action_type,
            x.charging_equipment_version,
            x.street_address,
            x.city,
            x.postal_code,
            x.latitude,
            x.longitude,
            x.level_of_equipment,
            x.level_of_equipment_id,
            x.ports,
            x.allocating_organization_name,
            x.intended_uses,
            x.intended_users,
            x.power_output,
            x.capacity_utilization_percent,
            x.charging_equipment_status,
            x.charging_equipment_group_uuid,
            x.rn
           FROM ( SELECT v.organization_id,
                    v.charging_equipment_id,
                    v.serial_number,
                    v.manufacturer,
                    v.model,
                    v.registration_number,
                    v.site_name,
                    v.charging_site_id,
                    v.equipment_notes,
                    v.supply_from_date,
                    v.supply_to_date,
                    v.kwh_usage,
                    v.compliance_notes,
                    v.charging_equipment_compliance_id,
                    v.compliance_report_id,
                    v.compliance_report_group_uuid,
                    v.is_active,
                    v.version,
                    v.action_type,
                    v.charging_equipment_version,
                    v.street_address,
                    v.city,
                    v.postal_code,
                    v.latitude,
                    v.longitude,
                    v.level_of_equipment,
                    v.level_of_equipment_id,
                    v.ports,
                    v.allocating_organization_name,
                    v.intended_uses,
                    v.intended_users,
                    v.power_output,
                    v.capacity_utilization_percent,
                    v.charging_equipment_status,
                    ce.group_uuid AS charging_equipment_group_uuid,
                    row_number() OVER (PARTITION BY v.organization_id, v.compliance_report_group_uuid, ce.group_uuid ORDER BY
                        CASE
                            WHEN (v.is_active IS TRUE) THEN 0
                            ELSE 1
                        END, v.version DESC, v.charging_equipment_compliance_id DESC) AS rn
                   FROM (public.v_fse_reporting_base v
                     JOIN public.charging_equipment ce ON (((ce.charging_equipment_id = v.charging_equipment_id) AND (ce.version = v.charging_equipment_version))))) x
          WHERE (x.rn = 1)
        ), report_equipment_keys AS (
         SELECT rc.organization_id,
            rc.compliance_report_id,
            rc.compliance_report_group_uuid,
            fr_1.charging_equipment_group_uuid
           FROM (report_context rc
             JOIN fallback_rows fr_1 ON ((fr_1.organization_id = rc.organization_id)))
        UNION
         SELECT rc.organization_id,
            rc.compliance_report_id,
            rc.compliance_report_group_uuid,
            mr_1.charging_equipment_group_uuid
           FROM (report_context rc
             JOIN matched_rows mr_1 ON (((mr_1.organization_id = rc.organization_id) AND ((mr_1.compliance_report_group_uuid)::text = (rc.compliance_report_group_uuid)::text))))
        )
 SELECT rek.organization_id,
    rek.compliance_report_id,
    rek.compliance_report_group_uuid,
    COALESCE(mr.charging_equipment_id, fr.charging_equipment_id) AS charging_equipment_id,
    COALESCE(mr.serial_number, fr.serial_number) AS serial_number,
    COALESCE(mr.manufacturer, fr.manufacturer) AS manufacturer,
    COALESCE(mr.model, fr.model) AS model,
    COALESCE(mr.registration_number, fr.registration_number) AS registration_number,
    COALESCE(mr.site_name, fr.site_name) AS site_name,
    COALESCE(mr.charging_site_id, fr.charging_site_id) AS charging_site_id,
    COALESCE(mr.equipment_notes, fr.equipment_notes) AS equipment_notes,
    mr.supply_from_date,
    mr.supply_to_date,
    mr.kwh_usage,
    mr.compliance_notes,
    mr.charging_equipment_compliance_id,
    mr.is_active,
    mr.version,
    mr.action_type,
    COALESCE(mr.charging_equipment_version, fr.charging_equipment_version) AS charging_equipment_version,
    COALESCE(mr.street_address, fr.street_address) AS street_address,
    COALESCE(mr.city, fr.city) AS city,
    COALESCE(mr.postal_code, fr.postal_code) AS postal_code,
    COALESCE(mr.latitude, fr.latitude) AS latitude,
    COALESCE(mr.longitude, fr.longitude) AS longitude,
    COALESCE(mr.level_of_equipment, fr.level_of_equipment) AS level_of_equipment,
    COALESCE(mr.level_of_equipment_id, fr.level_of_equipment_id) AS level_of_equipment_id,
    COALESCE(mr.ports, fr.ports) AS ports,
    COALESCE(mr.allocating_organization_name, fr.allocating_organization_name) AS allocating_organization_name,
    COALESCE(mr.intended_uses, fr.intended_uses) AS intended_uses,
    COALESCE(mr.intended_users, fr.intended_users) AS intended_users,
    COALESCE(mr.power_output, fr.power_output) AS power_output,
        CASE
            WHEN ((mr.kwh_usage IS NULL) OR (mr.supply_from_date IS NULL) OR (mr.supply_to_date IS NULL) OR (COALESCE(mr.power_output, fr.power_output) IS NULL) OR (COALESCE(mr.power_output, fr.power_output) <= (0)::numeric) OR ((mr.supply_to_date)::date < (mr.supply_from_date)::date)) THEN NULL::integer
            ELSE (round((((mr.kwh_usage)::numeric / (((COALESCE(mr.power_output, fr.power_output))::numeric * (24)::numeric) * ((((mr.supply_to_date)::date - (mr.supply_from_date)::date) + 1))::numeric)) * (100)::numeric)))::integer
        END AS capacity_utilization_percent,
    COALESCE(mr.charging_equipment_status, fr.charging_equipment_status) AS charging_equipment_status
   FROM ((report_equipment_keys rek
     LEFT JOIN fallback_rows fr ON (((fr.organization_id = rek.organization_id) AND ((fr.charging_equipment_group_uuid)::text = (rek.charging_equipment_group_uuid)::text))))
     LEFT JOIN matched_rows mr ON (((mr.organization_id = rek.organization_id) AND ((mr.compliance_report_group_uuid)::text = (rek.compliance_report_group_uuid)::text) AND ((mr.charging_equipment_group_uuid)::text = (rek.charging_equipment_group_uuid)::text))))
  WITH NO DATA;


ALTER MATERIALIZED VIEW public.mv_fse_reporting_base_pref OWNER TO lcfs;

--
-- Name: mv_fuel_code_count; Type: MATERIALIZED VIEW; Schema: public; Owner: lcfs
--

CREATE MATERIALIZED VIEW public.mv_fuel_code_count AS
 SELECT
        CASE fuel_status_id
            WHEN 1 THEN 'Draft'::text
            ELSE NULL::text
        END AS status,
    count(*) AS count
   FROM public.fuel_code
  WHERE (fuel_status_id = 1)
  GROUP BY fuel_status_id
  WITH NO DATA;


ALTER MATERIALIZED VIEW public.mv_fuel_code_count OWNER TO lcfs;

--
-- Name: mv_org_compliance_report_count; Type: MATERIALIZED VIEW; Schema: public; Owner: lcfs
--

CREATE MATERIALIZED VIEW public.mv_org_compliance_report_count AS
 SELECT cr.organization_id,
    count(*) FILTER (WHERE (cr.current_status_id = ( SELECT compliance_report_status.compliance_report_status_id
           FROM public.compliance_report_status
          WHERE (compliance_report_status.status = 'Draft'::public.compliancereportstatusenum)
         LIMIT 1))) AS count_in_progress,
    count(*) FILTER (WHERE (cr.current_status_id IN ( SELECT compliance_report_status.compliance_report_status_id
           FROM public.compliance_report_status
          WHERE (compliance_report_status.status = ANY (ARRAY['Submitted'::public.compliancereportstatusenum, 'Recommended_by_analyst'::public.compliancereportstatusenum, 'Recommended_by_manager'::public.compliancereportstatusenum, 'Not_recommended_by_analyst'::public.compliancereportstatusenum, 'Not_recommended_by_manager'::public.compliancereportstatusenum, 'Analyst_adjustment'::public.compliancereportstatusenum]))))) AS count_awaiting_gov_review
   FROM (public.compliance_report cr
     JOIN ( SELECT compliance_report.compliance_report_group_uuid,
            max(compliance_report.version) AS max_version
           FROM public.compliance_report
          GROUP BY compliance_report.compliance_report_group_uuid) latest ON ((((cr.compliance_report_group_uuid)::text = (latest.compliance_report_group_uuid)::text) AND (cr.version = latest.max_version))))
  GROUP BY cr.organization_id
  ORDER BY cr.organization_id
  WITH NO DATA;


ALTER MATERIALIZED VIEW public.mv_org_compliance_report_count OWNER TO lcfs;

--
-- Name: mv_transaction_count; Type: MATERIALIZED VIEW; Schema: public; Owner: lcfs
--

CREATE MATERIALIZED VIEW public.mv_transaction_count AS
 SELECT 'transfers'::text AS transaction_type,
    count(*) FILTER (WHERE (t.current_status_id = ANY (ARRAY[4, 5]))) AS count_in_progress
   FROM public.transfer t
UNION ALL
 SELECT 'initiative_agreements'::text AS transaction_type,
    count(*) FILTER (WHERE (ia.current_status_id = ANY (ARRAY[1, 2]))) AS count_in_progress
   FROM public.initiative_agreement ia
UNION ALL
 SELECT 'admin_adjustments'::text AS transaction_type,
    count(*) FILTER (WHERE (aa.current_status_id = ANY (ARRAY[1, 2]))) AS count_in_progress
   FROM public.admin_adjustment aa
  WITH NO DATA;


ALTER MATERIALIZED VIEW public.mv_transaction_count OWNER TO lcfs;

--
-- Name: notification_channel; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.notification_channel (
    notification_channel_id integer NOT NULL,
    channel_name public.channel_enum NOT NULL,
    enabled boolean,
    subscribe_by_default boolean,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.notification_channel OWNER TO lcfs;

--
-- Name: TABLE notification_channel; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.notification_channel IS 'Tracks the state and defaults for communication channels';


--
-- Name: COLUMN notification_channel.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_channel.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN notification_channel.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_channel.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN notification_channel.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_channel.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN notification_channel.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_channel.update_user IS 'The user who last updated this record in the database.';


--
-- Name: notification_channel_notification_channel_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.notification_channel_notification_channel_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.notification_channel_notification_channel_id_seq OWNER TO lcfs;

--
-- Name: notification_channel_notification_channel_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.notification_channel_notification_channel_id_seq OWNED BY public.notification_channel.notification_channel_id;


--
-- Name: notification_channel_subscription; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.notification_channel_subscription (
    notification_channel_subscription_id integer NOT NULL,
    is_enabled boolean,
    user_profile_id integer,
    notification_type_id integer,
    notification_channel_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.notification_channel_subscription OWNER TO lcfs;

--
-- Name: TABLE notification_channel_subscription; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.notification_channel_subscription IS 'Represents a user''s subscription to notification events';


--
-- Name: COLUMN notification_channel_subscription.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_channel_subscription.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN notification_channel_subscription.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_channel_subscription.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN notification_channel_subscription.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_channel_subscription.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN notification_channel_subscription.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_channel_subscription.update_user IS 'The user who last updated this record in the database.';


--
-- Name: notification_channel_subscrip_notification_channel_subscrip_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.notification_channel_subscrip_notification_channel_subscrip_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.notification_channel_subscrip_notification_channel_subscrip_seq OWNER TO lcfs;

--
-- Name: notification_channel_subscrip_notification_channel_subscrip_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.notification_channel_subscrip_notification_channel_subscrip_seq OWNED BY public.notification_channel_subscription.notification_channel_subscription_id;


--
-- Name: notification_message; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.notification_message (
    notification_message_id integer NOT NULL,
    is_read boolean,
    is_warning boolean,
    is_error boolean,
    is_archived boolean,
    type text NOT NULL,
    message text NOT NULL,
    related_organization_id integer,
    origin_user_profile_id integer,
    related_user_profile_id integer,
    notification_type_id integer,
    related_transaction_id text NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.notification_message OWNER TO lcfs;

--
-- Name: TABLE notification_message; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.notification_message IS 'Represents a notification message sent to an application user';


--
-- Name: COLUMN notification_message.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_message.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN notification_message.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_message.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN notification_message.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_message.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN notification_message.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_message.update_user IS 'The user who last updated this record in the database.';


--
-- Name: notification_message_notification_message_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.notification_message_notification_message_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.notification_message_notification_message_id_seq OWNER TO lcfs;

--
-- Name: notification_message_notification_message_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.notification_message_notification_message_id_seq OWNED BY public.notification_message.notification_message_id;


--
-- Name: notification_type; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.notification_type (
    notification_type_id integer NOT NULL,
    name character varying(255) NOT NULL,
    description text,
    email_content text,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    role_id integer
);


ALTER TABLE public.notification_type OWNER TO lcfs;

--
-- Name: TABLE notification_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.notification_type IS 'Represents a Notification type';


--
-- Name: COLUMN notification_type.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_type.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN notification_type.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_type.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN notification_type.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_type.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN notification_type.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_type.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN notification_type.role_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notification_type.role_id IS 'Foreign key to the role table representing the required role for this notification type.';


--
-- Name: notification_type_notification_type_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.notification_type_notification_type_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.notification_type_notification_type_id_seq OWNER TO lcfs;

--
-- Name: notification_type_notification_type_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.notification_type_notification_type_id_seq OWNED BY public.notification_type.notification_type_id;


--
-- Name: notional_transfer; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.notional_transfer (
    notional_transfer_id integer NOT NULL,
    compliance_report_id integer NOT NULL,
    quantity bigint,
    legal_name character varying NOT NULL,
    address_for_service character varying NOT NULL,
    fuel_category_id integer NOT NULL,
    received_or_transferred public.receivedortransferredenum NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    group_uuid character varying(36) NOT NULL,
    version integer NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL,
    q1_quantity bigint,
    q2_quantity bigint,
    q3_quantity bigint,
    q4_quantity bigint,
    is_canada_produced boolean DEFAULT false,
    is_q1_supplied boolean DEFAULT false,
    CONSTRAINT ck_notional_transfer_quantities_non_negative CHECK (((quantity >= 0) AND (q1_quantity >= 0) AND (q2_quantity >= 0) AND (q3_quantity >= 0) AND (q4_quantity >= 0)))
);


ALTER TABLE public.notional_transfer OWNER TO lcfs;

--
-- Name: TABLE notional_transfer; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.notional_transfer IS 'Records notional transfers for compliance reports.';


--
-- Name: COLUMN notional_transfer.notional_transfer_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.notional_transfer_id IS 'Unique identifier for the notional transfer';


--
-- Name: COLUMN notional_transfer.compliance_report_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.compliance_report_id IS 'Foreign key to the compliance report';


--
-- Name: COLUMN notional_transfer.quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.quantity IS 'Quantity of fuel being notionally transferred (no early issuance)';


--
-- Name: COLUMN notional_transfer.legal_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.legal_name IS 'Legal name of the trading partner';


--
-- Name: COLUMN notional_transfer.address_for_service; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.address_for_service IS 'Address for service of the trading partner';


--
-- Name: COLUMN notional_transfer.fuel_category_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.fuel_category_id IS 'Foreign key to the fuel category';


--
-- Name: COLUMN notional_transfer.received_or_transferred; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.received_or_transferred IS 'Indicates whether the transfer is Received or Transferred';


--
-- Name: COLUMN notional_transfer.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN notional_transfer.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN notional_transfer.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN notional_transfer.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN notional_transfer.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN notional_transfer.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.version IS 'Version number of the record';


--
-- Name: COLUMN notional_transfer.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.action_type IS 'Action type for this record';


--
-- Name: COLUMN notional_transfer.q1_quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.q1_quantity IS 'Quantity of fuel being notionally transferred in Q1 (early issuance only)';


--
-- Name: COLUMN notional_transfer.q2_quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.q2_quantity IS 'Quantity of fuel being notionally transferred in Q2 (early issuance only)';


--
-- Name: COLUMN notional_transfer.q3_quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.q3_quantity IS 'Quantity of fuel being notionally transferred in Q3 (early issuance only)';


--
-- Name: COLUMN notional_transfer.q4_quantity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.q4_quantity IS 'Quantity of fuel being notionally transferred in Q4 (early issuance only)';


--
-- Name: COLUMN notional_transfer.is_canada_produced; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.is_canada_produced IS 'Flag for Canada production fuels';


--
-- Name: COLUMN notional_transfer.is_q1_supplied; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.notional_transfer.is_q1_supplied IS 'Flag for Q1 supply of fuel';


--
-- Name: notional_transfer_notional_transfer_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.notional_transfer_notional_transfer_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.notional_transfer_notional_transfer_id_seq OWNER TO lcfs;

--
-- Name: notional_transfer_notional_transfer_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.notional_transfer_notional_transfer_id_seq OWNED BY public.notional_transfer.notional_transfer_id;


--
-- Name: organization_address; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.organization_address (
    organization_address_id integer NOT NULL,
    name character varying(500),
    street_address character varying(500),
    address_other character varying(100),
    city character varying(100),
    province_state character varying(50),
    country character varying(100),
    "postalCode_zipCode" character varying(30),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.organization_address OWNER TO lcfs;

--
-- Name: TABLE organization_address; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.organization_address IS 'Represents an organization''s address.';


--
-- Name: COLUMN organization_address.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_address.name IS 'Organization name';


--
-- Name: COLUMN organization_address.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_address.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN organization_address.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_address.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN organization_address.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_address.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN organization_address.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_address.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN organization_address.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_address.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN organization_address.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_address.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN organization_address.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_address.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: organization_address_organization_address_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.organization_address_organization_address_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.organization_address_organization_address_id_seq OWNER TO lcfs;

--
-- Name: organization_address_organization_address_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.organization_address_organization_address_id_seq OWNED BY public.organization_address.organization_address_id;


--
-- Name: organization_attorney_address; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.organization_attorney_address (
    organization_attorney_address_id integer NOT NULL,
    name character varying(500),
    street_address character varying(500),
    address_other character varying(100),
    city character varying(100),
    province_state character varying(50),
    country character varying(100),
    "postalCode_zipCode" character varying(30),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.organization_attorney_address OWNER TO lcfs;

--
-- Name: TABLE organization_attorney_address; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.organization_attorney_address IS 'Represents an organization attorney''s address.';


--
-- Name: COLUMN organization_attorney_address.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_attorney_address.name IS 'Attorney''s Organization name';


--
-- Name: COLUMN organization_attorney_address.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_attorney_address.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN organization_attorney_address.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_attorney_address.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN organization_attorney_address.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_attorney_address.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN organization_attorney_address.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_attorney_address.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN organization_attorney_address.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_attorney_address.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN organization_attorney_address.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_attorney_address.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN organization_attorney_address.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_attorney_address.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: organization_attorney_address_organization_attorney_address_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.organization_attorney_address_organization_attorney_address_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.organization_attorney_address_organization_attorney_address_seq OWNER TO lcfs;

--
-- Name: organization_attorney_address_organization_attorney_address_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.organization_attorney_address_organization_attorney_address_seq OWNED BY public.organization_attorney_address.organization_attorney_address_id;


--
-- Name: organization_available_role; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.organization_available_role (
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    organization_available_role_id integer NOT NULL,
    organization_id integer NOT NULL,
    role_id integer NOT NULL
);


ALTER TABLE public.organization_available_role OWNER TO lcfs;

--
-- Name: TABLE organization_available_role; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.organization_available_role IS 'Roles that BCeID users of the organization may be assigned. Only org-controllable roles are stored here; base roles such as Manage Users and Signing Authority are always available.';


--
-- Name: COLUMN organization_available_role.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_available_role.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN organization_available_role.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_available_role.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN organization_available_role.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_available_role.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN organization_available_role.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_available_role.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN organization_available_role.organization_available_role_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_available_role.organization_available_role_id IS 'Unique identifier for the organization available role';


--
-- Name: COLUMN organization_available_role.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_available_role.organization_id IS 'Organization the role is available to';


--
-- Name: COLUMN organization_available_role.role_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_available_role.role_id IS 'Role available for assignment within the organization';


--
-- Name: organization_available_role_organization_available_role_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.organization_available_role_organization_available_role_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.organization_available_role_organization_available_role_id_seq OWNER TO lcfs;

--
-- Name: organization_available_role_organization_available_role_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.organization_available_role_organization_available_role_id_seq OWNED BY public.organization_available_role.organization_available_role_id;


--
-- Name: organization_company_overview_backup; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.organization_company_overview_backup (
    organization_id integer NOT NULL,
    company_details character varying,
    company_representation_agreements character varying,
    company_acting_as_aggregator character varying,
    company_additional_notes character varying,
    migrated_internal_comment_id integer,
    backed_up_at timestamp with time zone DEFAULT now()
);


ALTER TABLE public.organization_company_overview_backup OWNER TO lcfs;

--
-- Name: TABLE organization_company_overview_backup; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.organization_company_overview_backup IS 'Pre-drop snapshot of the legacy organization.company_* fields (#4608). Safe to drop once the migrated Company Overview comments are verified.';


--
-- Name: COLUMN organization_company_overview_backup.company_details; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_company_overview_backup.company_details IS 'Free-form text field for company details';


--
-- Name: COLUMN organization_company_overview_backup.company_representation_agreements; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_company_overview_backup.company_representation_agreements IS 'Free-form text field for company representation agreements or affiliated organizations';


--
-- Name: COLUMN organization_company_overview_backup.company_acting_as_aggregator; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_company_overview_backup.company_acting_as_aggregator IS 'Free-form text field for acting as an aggregator information';


--
-- Name: COLUMN organization_company_overview_backup.company_additional_notes; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_company_overview_backup.company_additional_notes IS 'Free-form text field for additional company notes';


--
-- Name: COLUMN organization_company_overview_backup.migrated_internal_comment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_company_overview_backup.migrated_internal_comment_id IS 'internal_comment created from this row during migration.';


--
-- Name: organization_company_overview_backup_organization_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.organization_company_overview_backup_organization_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.organization_company_overview_backup_organization_id_seq OWNER TO lcfs;

--
-- Name: organization_company_overview_backup_organization_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.organization_company_overview_backup_organization_id_seq OWNED BY public.organization_company_overview_backup.organization_id;


--
-- Name: organization_early_issuance_by_year; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.organization_early_issuance_by_year (
    early_issuance_by_year_id integer NOT NULL,
    organization_id integer NOT NULL,
    compliance_period_id integer NOT NULL,
    has_early_issuance boolean DEFAULT false NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.organization_early_issuance_by_year OWNER TO lcfs;

--
-- Name: TABLE organization_early_issuance_by_year; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.organization_early_issuance_by_year IS 'Tracks early issuance reporting eligibility by organization and compliance year';


--
-- Name: COLUMN organization_early_issuance_by_year.early_issuance_by_year_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_early_issuance_by_year.early_issuance_by_year_id IS 'Unique identifier for the early issuance by year record';


--
-- Name: COLUMN organization_early_issuance_by_year.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_early_issuance_by_year.organization_id IS 'Foreign key to the organization';


--
-- Name: COLUMN organization_early_issuance_by_year.compliance_period_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_early_issuance_by_year.compliance_period_id IS 'Foreign key to the compliance period';


--
-- Name: COLUMN organization_early_issuance_by_year.has_early_issuance; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_early_issuance_by_year.has_early_issuance IS 'True if the organization can create early issuance reports for this compliance year';


--
-- Name: COLUMN organization_early_issuance_by_year.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_early_issuance_by_year.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN organization_early_issuance_by_year.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_early_issuance_by_year.update_date IS 'Date and time (UTC) when the physical record was updated in the database.';


--
-- Name: COLUMN organization_early_issuance_by_year.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_early_issuance_by_year.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN organization_early_issuance_by_year.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_early_issuance_by_year.update_user IS 'The user who last updated this record in the database.';


--
-- Name: organization_early_issuance_by_ye_early_issuance_by_year_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.organization_early_issuance_by_ye_early_issuance_by_year_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.organization_early_issuance_by_ye_early_issuance_by_year_id_seq OWNER TO lcfs;

--
-- Name: organization_early_issuance_by_ye_early_issuance_by_year_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.organization_early_issuance_by_ye_early_issuance_by_year_id_seq OWNED BY public.organization_early_issuance_by_year.early_issuance_by_year_id;


--
-- Name: organization_internal_comment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.organization_internal_comment (
    organization_id integer NOT NULL,
    internal_comment_id integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.organization_internal_comment OWNER TO lcfs;

--
-- Name: TABLE organization_internal_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.organization_internal_comment IS 'Associates internal comments with an organization (e.g. Company Overview notes on the org dashboard).';


--
-- Name: COLUMN organization_internal_comment.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_internal_comment.organization_id IS 'Foreign key to organization, part of the composite primary key.';


--
-- Name: COLUMN organization_internal_comment.internal_comment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_internal_comment.internal_comment_id IS 'Foreign key to internal_comment, part of the composite primary key.';


--
-- Name: COLUMN organization_internal_comment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_internal_comment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN organization_internal_comment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_internal_comment.update_date IS 'Date and time (UTC) when the physical record was updated in the database.';


--
-- Name: organization_link_keys; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.organization_link_keys (
    link_key_id integer NOT NULL,
    organization_id integer NOT NULL,
    form_id integer NOT NULL,
    link_key character varying(64) NOT NULL,
    expiry_date timestamp without time zone,
    create_date timestamp without time zone DEFAULT now() NOT NULL,
    update_date timestamp without time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.organization_link_keys OWNER TO lcfs;

--
-- Name: TABLE organization_link_keys; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.organization_link_keys IS 'Stores secure link keys for anonymous organization form access';


--
-- Name: COLUMN organization_link_keys.link_key_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_link_keys.link_key_id IS 'Unique identifier for the link key record';


--
-- Name: COLUMN organization_link_keys.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_link_keys.organization_id IS 'Foreign key reference to organization';


--
-- Name: COLUMN organization_link_keys.form_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_link_keys.form_id IS 'Foreign key reference to form';


--
-- Name: COLUMN organization_link_keys.link_key; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_link_keys.link_key IS 'Secure link key for anonymous form access';


--
-- Name: COLUMN organization_link_keys.expiry_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_link_keys.expiry_date IS 'Expiry date (UTC) for the link key. A link key with no expiry date, or one in the past, is considered expired and does not grant access.';


--
-- Name: COLUMN organization_link_keys.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_link_keys.create_date IS 'Date and time the record was created';


--
-- Name: COLUMN organization_link_keys.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_link_keys.update_date IS 'Date and time the record was last updated';


--
-- Name: organization_link_keys_link_key_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.organization_link_keys_link_key_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.organization_link_keys_link_key_id_seq OWNER TO lcfs;

--
-- Name: organization_link_keys_link_key_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.organization_link_keys_link_key_id_seq OWNED BY public.organization_link_keys.link_key_id;


--
-- Name: organization_organization_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.organization_organization_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.organization_organization_id_seq OWNER TO lcfs;

--
-- Name: organization_organization_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.organization_organization_id_seq OWNED BY public.organization.organization_id;


--
-- Name: organization_status; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.organization_status (
    organization_status_id integer NOT NULL,
    status public.org_status_enum,
    description character varying(500),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer
);


ALTER TABLE public.organization_status OWNER TO lcfs;

--
-- Name: TABLE organization_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.organization_status IS 'Contains list of organization type';


--
-- Name: COLUMN organization_status.organization_status_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_status.organization_status_id IS 'Unique identifier for the organization';


--
-- Name: COLUMN organization_status.status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_status.status IS 'Organization''s status';


--
-- Name: COLUMN organization_status.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_status.description IS 'Organization description';


--
-- Name: COLUMN organization_status.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_status.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN organization_status.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_status.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN organization_status.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_status.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN organization_status.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_status.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN organization_status.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_status.display_order IS 'Relative rank in display sorting order';


--
-- Name: organization_status_organization_status_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.organization_status_organization_status_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.organization_status_organization_status_id_seq OWNER TO lcfs;

--
-- Name: organization_status_organization_status_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.organization_status_organization_status_id_seq OWNED BY public.organization_status.organization_status_id;


--
-- Name: organization_type; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.organization_type (
    organization_type_id integer NOT NULL,
    org_type character varying(64),
    description character varying(500),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    is_bceid_user boolean DEFAULT true NOT NULL
);


ALTER TABLE public.organization_type OWNER TO lcfs;

--
-- Name: TABLE organization_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.organization_type IS 'Represents a Organization types';


--
-- Name: COLUMN organization_type.organization_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type.organization_type_id IS 'Unique identifier for the organization_type';


--
-- Name: COLUMN organization_type.org_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type.org_type IS 'Organization''s Types';


--
-- Name: COLUMN organization_type.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type.description IS 'Organization Types';


--
-- Name: COLUMN organization_type.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN organization_type.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN organization_type.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN organization_type.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN organization_type.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type.display_order IS 'Relative rank in display sorting order';


--
-- Name: organization_type_association; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.organization_type_association (
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    organization_type_association_id integer NOT NULL,
    organization_id integer NOT NULL,
    organization_type_id integer NOT NULL
);


ALTER TABLE public.organization_type_association OWNER TO lcfs;

--
-- Name: TABLE organization_type_association; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.organization_type_association IS 'Associates organizations with one or more organization types.';


--
-- Name: COLUMN organization_type_association.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type_association.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN organization_type_association.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type_association.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN organization_type_association.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type_association.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN organization_type_association.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type_association.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN organization_type_association.organization_type_association_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type_association.organization_type_association_id IS 'Unique identifier for the organization type association';


--
-- Name: COLUMN organization_type_association.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type_association.organization_id IS 'Organization assigned this type';


--
-- Name: COLUMN organization_type_association.organization_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.organization_type_association.organization_type_id IS 'Organization type assigned to the organization';


--
-- Name: organization_type_association_organization_type_association_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.organization_type_association_organization_type_association_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.organization_type_association_organization_type_association_seq OWNER TO lcfs;

--
-- Name: organization_type_association_organization_type_association_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.organization_type_association_organization_type_association_seq OWNED BY public.organization_type_association.organization_type_association_id;


--
-- Name: organization_type_organization_type_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.organization_type_organization_type_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.organization_type_organization_type_id_seq OWNER TO lcfs;

--
-- Name: organization_type_organization_type_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.organization_type_organization_type_id_seq OWNED BY public.organization_type.organization_type_id;


--
-- Name: other_uses; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.other_uses (
    other_uses_id integer NOT NULL,
    compliance_report_id integer NOT NULL,
    fuel_type_id integer NOT NULL,
    fuel_category_id integer NOT NULL,
    provision_of_the_act_id integer,
    fuel_code_id integer,
    ci_of_fuel numeric(10,2),
    quantity_supplied bigint NOT NULL,
    units character varying NOT NULL,
    expected_use_id integer NOT NULL,
    rationale character varying,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    group_uuid character varying(36) NOT NULL,
    version integer NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL,
    is_canada_produced boolean DEFAULT false,
    is_q1_supplied boolean DEFAULT false,
    CONSTRAINT ck_other_uses_quantities_non_negative CHECK ((quantity_supplied >= 0))
);


ALTER TABLE public.other_uses OWNER TO lcfs;

--
-- Name: TABLE other_uses; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.other_uses IS 'Records other uses of fuels that are subject to renewable requirements but do not earn credits.';


--
-- Name: COLUMN other_uses.other_uses_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.other_uses_id IS 'Unique identifier for the other uses record';


--
-- Name: COLUMN other_uses.compliance_report_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.compliance_report_id IS 'Foreign key to the compliance report';


--
-- Name: COLUMN other_uses.fuel_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.fuel_type_id IS 'Foreign key to the fuel type';


--
-- Name: COLUMN other_uses.fuel_category_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.fuel_category_id IS 'Foreign key to the fuel category';


--
-- Name: COLUMN other_uses.provision_of_the_act_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.provision_of_the_act_id IS 'Foreign key to the provision of the act';


--
-- Name: COLUMN other_uses.fuel_code_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.fuel_code_id IS 'Foreign key to the fuel code';


--
-- Name: COLUMN other_uses.ci_of_fuel; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.ci_of_fuel IS 'The Carbon intesity of fuel';


--
-- Name: COLUMN other_uses.quantity_supplied; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.quantity_supplied IS 'Quantity of fuel used. Cannot be negative.';


--
-- Name: COLUMN other_uses.units; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.units IS 'Units of the fuel quantity. Auto-selected, locked field.';


--
-- Name: COLUMN other_uses.expected_use_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.expected_use_id IS 'Foreign key to the expected use type';


--
-- Name: COLUMN other_uses.rationale; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.rationale IS 'Rationale for the use of the fuel, required if ''Other'' is selected as expected use';


--
-- Name: COLUMN other_uses.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN other_uses.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN other_uses.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN other_uses.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN other_uses.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN other_uses.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.version IS 'Version number of the record';


--
-- Name: COLUMN other_uses.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.action_type IS 'Action type for this record';


--
-- Name: COLUMN other_uses.is_canada_produced; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.is_canada_produced IS 'Flag for Canada production fuels';


--
-- Name: COLUMN other_uses.is_q1_supplied; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.other_uses.is_q1_supplied IS 'Flag for Q1 supply of fuel';


--
-- Name: other_uses_other_uses_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.other_uses_other_uses_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.other_uses_other_uses_id_seq OWNER TO lcfs;

--
-- Name: other_uses_other_uses_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.other_uses_other_uses_id_seq OWNED BY public.other_uses.other_uses_id;


--
-- Name: pathway; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.pathway (
    pathway_id integer NOT NULL,
    ci_application_id integer NOT NULL,
    application_type_id integer NOT NULL,
    fuel_code_type_id integer NOT NULL,
    operating_data_from date,
    operating_data_to date,
    fuel_code_id integer,
    proposed_ci numeric(10,2) NOT NULL,
    fuel_type_id integer NOT NULL,
    feedstock character varying(500) NOT NULL,
    feedstock_region character varying(500) NOT NULL,
    coproducts character varying(1000),
    group_uuid character varying(36) NOT NULL,
    version integer DEFAULT 0 NOT NULL,
    action_type public.actiontypeenum DEFAULT 'CREATE'::public.actiontypeenum NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    design_data boolean DEFAULT false NOT NULL,
    fuel_production_facility_id integer,
    co_processed character varying(50) DEFAULT 'No'::character varying NOT NULL
);


ALTER TABLE public.pathway OWNER TO lcfs;

--
-- Name: TABLE pathway; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.pathway IS 'CI pathway details for a CI application, including fuel type, feedstock, transport, and proposed carbon intensity.';


--
-- Name: COLUMN pathway.pathway_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.pathway_id IS 'Unique identifier for the pathway record';


--
-- Name: COLUMN pathway.ci_application_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.ci_application_id IS 'CI application this pathway belongs to';


--
-- Name: COLUMN pathway.application_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.application_type_id IS 'Whether this pathway is for a new application or a renewal';


--
-- Name: COLUMN pathway.fuel_code_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.fuel_code_type_id IS 'Duration type of the proposed fuel code';


--
-- Name: COLUMN pathway.operating_data_from; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.operating_data_from IS 'Start date of the operating data collection period';


--
-- Name: COLUMN pathway.operating_data_to; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.operating_data_to IS 'End date of the operating data collection period';


--
-- Name: COLUMN pathway.fuel_code_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.fuel_code_id IS 'Existing fuel code being renewed; null for new applications';


--
-- Name: COLUMN pathway.proposed_ci; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.proposed_ci IS 'Proposed carbon intensity value in gCO2e/MJ';


--
-- Name: COLUMN pathway.fuel_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.fuel_type_id IS 'Type of fuel produced';


--
-- Name: COLUMN pathway.feedstock; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.feedstock IS 'Feedstock used to produce the fuel';


--
-- Name: COLUMN pathway.feedstock_region; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.feedstock_region IS 'Geographic region from which the feedstock is sourced';


--
-- Name: COLUMN pathway.coproducts; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.coproducts IS 'Description of co-products produced alongside the main fuel (if any)';


--
-- Name: COLUMN pathway.group_uuid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.group_uuid IS 'UUID that groups all versions of a record series';


--
-- Name: COLUMN pathway.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.version IS 'Version number of the record';


--
-- Name: COLUMN pathway.action_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.action_type IS 'Action type for this record';


--
-- Name: COLUMN pathway.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.create_date IS 'Date and time (UTC) when the physical record was created.';


--
-- Name: COLUMN pathway.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.update_date IS 'Date and time (UTC) when the physical record was updated.';


--
-- Name: COLUMN pathway.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.create_user IS 'The user who created this record.';


--
-- Name: COLUMN pathway.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.update_user IS 'The user who last updated this record.';


--
-- Name: COLUMN pathway.design_data; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway.design_data IS 'Whether the pathway is based on design data instead of operational data';


--
-- Name: pathway_additional_attribute; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.pathway_additional_attribute (
    pathway_additional_attribute_id integer NOT NULL,
    pathway_id integer NOT NULL,
    additional_attribute_id integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.pathway_additional_attribute OWNER TO lcfs;

--
-- Name: TABLE pathway_additional_attribute; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.pathway_additional_attribute IS 'Additional attributes associated with a pathway';


--
-- Name: pathway_additional_attribute_pathway_additional_attribute_i_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.pathway_additional_attribute_pathway_additional_attribute_i_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pathway_additional_attribute_pathway_additional_attribute_i_seq OWNER TO lcfs;

--
-- Name: pathway_additional_attribute_pathway_additional_attribute_i_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.pathway_additional_attribute_pathway_additional_attribute_i_seq OWNED BY public.pathway_additional_attribute.pathway_additional_attribute_id;


--
-- Name: pathway_application_type; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.pathway_application_type (
    pathway_application_type_id integer NOT NULL,
    type character varying(100) NOT NULL,
    description character varying(500),
    display_order integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.pathway_application_type OWNER TO lcfs;

--
-- Name: TABLE pathway_application_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.pathway_application_type IS 'Lookup table for CI application pathway types (New or Renewal)';


--
-- Name: COLUMN pathway_application_type.pathway_application_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_application_type.pathway_application_type_id IS 'Unique identifier for the pathway application type';


--
-- Name: COLUMN pathway_application_type.type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_application_type.type IS 'Pathway application type value (e.g. New, Renewal)';


--
-- Name: COLUMN pathway_application_type.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_application_type.description IS 'Optional description of the type';


--
-- Name: COLUMN pathway_application_type.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_application_type.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN pathway_application_type.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_application_type.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN pathway_application_type.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_application_type.update_date IS 'Date and time (UTC) when the physical record was updated in the database.';


--
-- Name: COLUMN pathway_application_type.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_application_type.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN pathway_application_type.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_application_type.update_user IS 'The user who last updated this record in the database.';


--
-- Name: pathway_application_type_pathway_application_type_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.pathway_application_type_pathway_application_type_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pathway_application_type_pathway_application_type_id_seq OWNER TO lcfs;

--
-- Name: pathway_application_type_pathway_application_type_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.pathway_application_type_pathway_application_type_id_seq OWNED BY public.pathway_application_type.pathway_application_type_id;


--
-- Name: pathway_feedstock_transport_mode; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.pathway_feedstock_transport_mode (
    pathway_feedstock_transport_mode_id integer NOT NULL,
    pathway_id integer NOT NULL,
    transport_mode_id integer NOT NULL,
    distance integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.pathway_feedstock_transport_mode OWNER TO lcfs;

--
-- Name: TABLE pathway_feedstock_transport_mode; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.pathway_feedstock_transport_mode IS 'Transport modes and distances associated with pathway feedstock';


--
-- Name: COLUMN pathway_feedstock_transport_mode.pathway_feedstock_transport_mode_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_feedstock_transport_mode.pathway_feedstock_transport_mode_id IS 'Unique identifier';


--
-- Name: COLUMN pathway_feedstock_transport_mode.pathway_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_feedstock_transport_mode.pathway_id IS 'Pathway identifier';


--
-- Name: COLUMN pathway_feedstock_transport_mode.transport_mode_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_feedstock_transport_mode.transport_mode_id IS 'Transport mode identifier';


--
-- Name: COLUMN pathway_feedstock_transport_mode.distance; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_feedstock_transport_mode.distance IS 'Distance in kilometres for this feedstock transport mode';


--
-- Name: COLUMN pathway_feedstock_transport_mode.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_feedstock_transport_mode.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN pathway_feedstock_transport_mode.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_feedstock_transport_mode.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN pathway_feedstock_transport_mode.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_feedstock_transport_mode.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN pathway_feedstock_transport_mode.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_feedstock_transport_mode.update_user IS 'The user who last updated this record in the database.';


--
-- Name: pathway_feedstock_transport_m_pathway_feedstock_transport_m_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.pathway_feedstock_transport_m_pathway_feedstock_transport_m_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pathway_feedstock_transport_m_pathway_feedstock_transport_m_seq OWNER TO lcfs;

--
-- Name: pathway_feedstock_transport_m_pathway_feedstock_transport_m_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.pathway_feedstock_transport_m_pathway_feedstock_transport_m_seq OWNED BY public.pathway_feedstock_transport_mode.pathway_feedstock_transport_mode_id;


--
-- Name: pathway_finished_fuel_transport_mode; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.pathway_finished_fuel_transport_mode (
    pathway_finished_fuel_transport_mode_id integer NOT NULL,
    pathway_id integer NOT NULL,
    transport_mode_id integer NOT NULL,
    distance integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.pathway_finished_fuel_transport_mode OWNER TO lcfs;

--
-- Name: TABLE pathway_finished_fuel_transport_mode; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.pathway_finished_fuel_transport_mode IS 'Transport modes and distances associated with pathway finished fuel';


--
-- Name: COLUMN pathway_finished_fuel_transport_mode.pathway_finished_fuel_transport_mode_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_finished_fuel_transport_mode.pathway_finished_fuel_transport_mode_id IS 'Unique identifier';


--
-- Name: COLUMN pathway_finished_fuel_transport_mode.pathway_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_finished_fuel_transport_mode.pathway_id IS 'Pathway identifier';


--
-- Name: COLUMN pathway_finished_fuel_transport_mode.transport_mode_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_finished_fuel_transport_mode.transport_mode_id IS 'Transport mode identifier';


--
-- Name: COLUMN pathway_finished_fuel_transport_mode.distance; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_finished_fuel_transport_mode.distance IS 'Distance in kilometres for this finished fuel transport mode';


--
-- Name: COLUMN pathway_finished_fuel_transport_mode.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_finished_fuel_transport_mode.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN pathway_finished_fuel_transport_mode.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_finished_fuel_transport_mode.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN pathway_finished_fuel_transport_mode.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_finished_fuel_transport_mode.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN pathway_finished_fuel_transport_mode.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_finished_fuel_transport_mode.update_user IS 'The user who last updated this record in the database.';


--
-- Name: pathway_finished_fuel_transpo_pathway_finished_fuel_transpo_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.pathway_finished_fuel_transpo_pathway_finished_fuel_transpo_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pathway_finished_fuel_transpo_pathway_finished_fuel_transpo_seq OWNER TO lcfs;

--
-- Name: pathway_finished_fuel_transpo_pathway_finished_fuel_transpo_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.pathway_finished_fuel_transpo_pathway_finished_fuel_transpo_seq OWNED BY public.pathway_finished_fuel_transport_mode.pathway_finished_fuel_transport_mode_id;


--
-- Name: pathway_fuel_code_type; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.pathway_fuel_code_type (
    pathway_fuel_code_type_id integer NOT NULL,
    type character varying(100) NOT NULL,
    description character varying(500),
    display_order integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.pathway_fuel_code_type OWNER TO lcfs;

--
-- Name: TABLE pathway_fuel_code_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.pathway_fuel_code_type IS 'Lookup table for CI pathway fuel code duration types';


--
-- Name: COLUMN pathway_fuel_code_type.pathway_fuel_code_type_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_fuel_code_type.pathway_fuel_code_type_id IS 'Unique identifier for the pathway fuel code type';


--
-- Name: COLUMN pathway_fuel_code_type.type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_fuel_code_type.type IS 'Fuel code duration type value (e.g. 1-year provisional, 3-year)';


--
-- Name: COLUMN pathway_fuel_code_type.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_fuel_code_type.description IS 'Optional description of the type';


--
-- Name: COLUMN pathway_fuel_code_type.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_fuel_code_type.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN pathway_fuel_code_type.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_fuel_code_type.create_date IS 'Date and time (UTC) when the physical record was created.';


--
-- Name: COLUMN pathway_fuel_code_type.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_fuel_code_type.update_date IS 'Date and time (UTC) when the physical record was updated.';


--
-- Name: COLUMN pathway_fuel_code_type.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_fuel_code_type.create_user IS 'The user who created this record.';


--
-- Name: COLUMN pathway_fuel_code_type.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.pathway_fuel_code_type.update_user IS 'The user who last updated this record.';


--
-- Name: pathway_fuel_code_type_pathway_fuel_code_type_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.pathway_fuel_code_type_pathway_fuel_code_type_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pathway_fuel_code_type_pathway_fuel_code_type_id_seq OWNER TO lcfs;

--
-- Name: pathway_fuel_code_type_pathway_fuel_code_type_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.pathway_fuel_code_type_pathway_fuel_code_type_id_seq OWNED BY public.pathway_fuel_code_type.pathway_fuel_code_type_id;


--
-- Name: pathway_pathway_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.pathway_pathway_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pathway_pathway_id_seq OWNER TO lcfs;

--
-- Name: pathway_pathway_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.pathway_pathway_id_seq OWNED BY public.pathway.pathway_id;


--
-- Name: penalty_log; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.penalty_log (
    penalty_log_id integer NOT NULL,
    organization_id integer NOT NULL,
    compliance_period_id integer NOT NULL,
    contravention_type public.contravention_enum NOT NULL,
    offence_history boolean DEFAULT false NOT NULL,
    deliberate boolean DEFAULT false NOT NULL,
    efforts_to_correct boolean DEFAULT false NOT NULL,
    economic_benefit_derived boolean DEFAULT false NOT NULL,
    efforts_to_prevent_recurrence boolean DEFAULT false NOT NULL,
    notes text,
    penalty_amount numeric(12,2) DEFAULT 0 NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.penalty_log OWNER TO lcfs;

--
-- Name: TABLE penalty_log; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.penalty_log IS 'Records penalty assessments applied to organizations for a given compliance period.';


--
-- Name: COLUMN penalty_log.penalty_log_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.penalty_log_id IS 'Unique identifier for the penalty log entry.';


--
-- Name: COLUMN penalty_log.organization_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.organization_id IS 'Organization associated with the penalty entry.';


--
-- Name: COLUMN penalty_log.compliance_period_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.compliance_period_id IS 'Compliance period that the penalty relates to.';


--
-- Name: COLUMN penalty_log.contravention_type; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.contravention_type IS 'Type of penalty assessed (e.g., ''Single contravention'', ''Continuous contravention'').';


--
-- Name: COLUMN penalty_log.offence_history; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.offence_history IS 'Indicates if prior offences exist for the organization.';


--
-- Name: COLUMN penalty_log.deliberate; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.deliberate IS 'Indicates if the violation was deliberate.';


--
-- Name: COLUMN penalty_log.efforts_to_correct; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.efforts_to_correct IS 'Indicates if efforts were made to correct the violation.';


--
-- Name: COLUMN penalty_log.economic_benefit_derived; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.economic_benefit_derived IS 'Indicates if an economic benefit was derived from the violation.';


--
-- Name: COLUMN penalty_log.efforts_to_prevent_recurrence; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.efforts_to_prevent_recurrence IS 'Indicates if efforts were made to prevent recurrence of the violation.';


--
-- Name: COLUMN penalty_log.notes; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.notes IS 'Additional notes about the penalty assessment.';


--
-- Name: COLUMN penalty_log.penalty_amount; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.penalty_amount IS 'Penalty amount assessed in dollars.';


--
-- Name: COLUMN penalty_log.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN penalty_log.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN penalty_log.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN penalty_log.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.penalty_log.update_user IS 'The user who last updated this record in the database.';


--
-- Name: penalty_log_internal_comment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.penalty_log_internal_comment (
    organization_id integer NOT NULL,
    internal_comment_id integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.penalty_log_internal_comment OWNER TO lcfs;

--
-- Name: penalty_log_penalty_log_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.penalty_log_penalty_log_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.penalty_log_penalty_log_id_seq OWNER TO lcfs;

--
-- Name: penalty_log_penalty_log_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.penalty_log_penalty_log_id_seq OWNED BY public.penalty_log.penalty_log_id;


--
-- Name: provision_of_the_act; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.provision_of_the_act (
    provision_of_the_act_id integer NOT NULL,
    name character varying(100) NOT NULL,
    description character varying(1000) NOT NULL,
    is_legacy boolean DEFAULT false NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.provision_of_the_act OWNER TO lcfs;

--
-- Name: TABLE provision_of_the_act; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.provision_of_the_act IS 'List of provisions within Greenhouse Gas Reduction
         (Renewable and Low Carbon Fuel Requirement) Act. e.g. Section 19 (a).
         Used in determining carbon intensity needed for for compliance reporting calculation.';


--
-- Name: COLUMN provision_of_the_act.provision_of_the_act_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.provision_of_the_act.provision_of_the_act_id IS 'Unique identifier for the provision of the act';


--
-- Name: COLUMN provision_of_the_act.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.provision_of_the_act.name IS 'Name of the Provision. e.g. Section 19 (a)';


--
-- Name: COLUMN provision_of_the_act.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.provision_of_the_act.description IS 'Description of the provision. This is the displayed name. e.g. Prescribed Carbon Intensity, Approved Fuel Code.';


--
-- Name: COLUMN provision_of_the_act.is_legacy; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.provision_of_the_act.is_legacy IS 'Indicates if the fuel type is legacy and should not be used for new reports';


--
-- Name: COLUMN provision_of_the_act.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.provision_of_the_act.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN provision_of_the_act.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.provision_of_the_act.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN provision_of_the_act.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.provision_of_the_act.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN provision_of_the_act.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.provision_of_the_act.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN provision_of_the_act.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.provision_of_the_act.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN provision_of_the_act.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.provision_of_the_act.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN provision_of_the_act.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.provision_of_the_act.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN provision_of_the_act.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.provision_of_the_act.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: provision_of_the_act_provision_of_the_act_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.provision_of_the_act_provision_of_the_act_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.provision_of_the_act_provision_of_the_act_id_seq OWNER TO lcfs;

--
-- Name: provision_of_the_act_provision_of_the_act_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.provision_of_the_act_provision_of_the_act_id_seq OWNED BY public.provision_of_the_act.provision_of_the_act_id;


--
-- Name: release_note_override; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.release_note_override (
    release_note_override_id integer NOT NULL,
    version character varying(20) NOT NULL,
    summary text,
    sections jsonb,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.release_note_override OWNER TO lcfs;

--
-- Name: TABLE release_note_override; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.release_note_override IS 'Stores System Admin edits layered on top of the auto-generated release notes for a given release version.';


--
-- Name: COLUMN release_note_override.version; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.release_note_override.version IS 'Release version this override applies to, e.g. ''1.3.6''';


--
-- Name: COLUMN release_note_override.summary; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.release_note_override.summary IS 'Admin-edited summary. Null means use the auto-generated summary.';


--
-- Name: COLUMN release_note_override.sections; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.release_note_override.sections IS 'Admin-edited release note sections (features, fixes, security, breaking, dependencies, other). Null means use the auto-generated sections.';


--
-- Name: release_note_override_release_note_override_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.release_note_override_release_note_override_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.release_note_override_release_note_override_id_seq OWNER TO lcfs;

--
-- Name: release_note_override_release_note_override_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.release_note_override_release_note_override_id_seq OWNED BY public.release_note_override.release_note_override_id;


--
-- Name: report_opening; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.report_opening (
    report_opening_id integer NOT NULL,
    compliance_year integer NOT NULL,
    compliance_reporting_enabled boolean DEFAULT true NOT NULL,
    early_issuance_enabled boolean DEFAULT false NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    create_supplemental_enabled boolean DEFAULT true NOT NULL
);


ALTER TABLE public.report_opening OWNER TO lcfs;

--
-- Name: TABLE report_opening; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.report_opening IS 'Stores per-year configuration for compliance reporting availability and permissions.';


--
-- Name: COLUMN report_opening.report_opening_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.report_opening.report_opening_id IS 'Unique identifier for the report opening row';


--
-- Name: COLUMN report_opening.compliance_year; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.report_opening.compliance_year IS 'Compliance year that this configuration applies to';


--
-- Name: COLUMN report_opening.compliance_reporting_enabled; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.report_opening.compliance_reporting_enabled IS 'If TRUE, suppliers can create compliance reports for this year';


--
-- Name: COLUMN report_opening.early_issuance_enabled; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.report_opening.early_issuance_enabled IS 'Indicates whether early issuance is enabled for this year';


--
-- Name: COLUMN report_opening.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.report_opening.create_date IS 'Date/time when the record was created';


--
-- Name: COLUMN report_opening.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.report_opening.update_date IS 'Date/time when the record was last updated';


--
-- Name: COLUMN report_opening.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.report_opening.create_user IS 'User who created the record';


--
-- Name: COLUMN report_opening.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.report_opening.update_user IS 'User who last updated the record';


--
-- Name: COLUMN report_opening.create_supplemental_enabled; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.report_opening.create_supplemental_enabled IS 'If True, the Create supplemental report button is shown to BCeID users for this year (when it is otherwise eligible to appear)';


--
-- Name: report_opening_report_opening_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.report_opening_report_opening_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.report_opening_report_opening_id_seq OWNER TO lcfs;

--
-- Name: report_opening_report_opening_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.report_opening_report_opening_id_seq OWNED BY public.report_opening.report_opening_id;


--
-- Name: role; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.role (
    role_id integer NOT NULL,
    name public.role_enum NOT NULL,
    description character varying(1000),
    is_government_role boolean,
    display_order integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.role OWNER TO lcfs;

--
-- Name: TABLE role; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.role IS 'To hold all the available roles and  their descriptions.';


--
-- Name: COLUMN role.name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.role.name IS 'Role code. Natural key. Used internally. eg Admin, GovUser, GovDirector, etc';


--
-- Name: COLUMN role.description; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.role.description IS 'Descriptive text explaining this role. This is what''s shown to the user.';


--
-- Name: COLUMN role.is_government_role; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.role.is_government_role IS 'Flag. True if this is a government role (eg. Analyst, Administrator)';


--
-- Name: COLUMN role.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.role.display_order IS 'Relative rank in display sorting order';


--
-- Name: COLUMN role.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.role.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN role.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.role.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN role.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.role.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN role.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.role.update_user IS 'The user who last updated this record in the database.';


--
-- Name: role_role_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.role_role_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.role_role_id_seq OWNER TO lcfs;

--
-- Name: role_role_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.role_role_id_seq OWNED BY public.role.role_id;


--
-- Name: scheduled_job_lease; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.scheduled_job_lease (
    job_name character varying(100) NOT NULL,
    holder character varying(255) NOT NULL,
    lease_until timestamp with time zone NOT NULL,
    create_date timestamp with time zone DEFAULT now() NOT NULL,
    update_date timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.scheduled_job_lease OWNER TO lcfs;

--
-- Name: TABLE scheduled_job_lease; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.scheduled_job_lease IS 'Leases that let one backend pod at a time run a scheduled maintenance job that cannot hold a transaction-scoped advisory lock, such as REINDEX CONCURRENTLY.';


--
-- Name: COLUMN scheduled_job_lease.job_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.scheduled_job_lease.job_name IS 'Scheduled job the lease belongs to';


--
-- Name: COLUMN scheduled_job_lease.holder; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.scheduled_job_lease.holder IS 'Run that holds or last held the lease: pod name, process id and run id';


--
-- Name: COLUMN scheduled_job_lease.lease_until; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.scheduled_job_lease.lease_until IS 'The lease is free once this time has passed';


--
-- Name: scheduled_tasks; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.scheduled_tasks (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    description text,
    schedule character varying(100) NOT NULL,
    timezone character varying(50),
    is_enabled boolean,
    last_run timestamp with time zone,
    next_run timestamp with time zone,
    status character varying(20),
    execution_count integer,
    failure_count integer,
    task_function character varying(200) NOT NULL,
    parameters json,
    max_retries integer,
    timeout_seconds integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.scheduled_tasks OWNER TO lcfs;

--
-- Name: TABLE scheduled_tasks; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.scheduled_tasks IS 'Represents an scheduled batch tasks';


--
-- Name: COLUMN scheduled_tasks.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.scheduled_tasks.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN scheduled_tasks.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.scheduled_tasks.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN scheduled_tasks.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.scheduled_tasks.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN scheduled_tasks.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.scheduled_tasks.update_user IS 'The user who last updated this record in the database.';


--
-- Name: scheduled_tasks_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.scheduled_tasks_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.scheduled_tasks_id_seq OWNER TO lcfs;

--
-- Name: scheduled_tasks_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.scheduled_tasks_id_seq OWNED BY public.scheduled_tasks.id;


--
-- Name: target_carbon_intensity; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.target_carbon_intensity (
    target_carbon_intensity_id integer NOT NULL,
    compliance_period_id integer NOT NULL,
    fuel_category_id integer NOT NULL,
    target_carbon_intensity numeric(13,5) NOT NULL,
    reduction_target_percentage double precision NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    effective_date date,
    effective_status boolean NOT NULL,
    expiration_date date
);


ALTER TABLE public.target_carbon_intensity OWNER TO lcfs;

--
-- Name: TABLE target_carbon_intensity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.target_carbon_intensity IS 'Target carbon intensity values for various fuel categories';


--
-- Name: COLUMN target_carbon_intensity.compliance_period_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.target_carbon_intensity.compliance_period_id IS 'Compliance period ID';


--
-- Name: COLUMN target_carbon_intensity.fuel_category_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.target_carbon_intensity.fuel_category_id IS 'Fuel category ID';


--
-- Name: COLUMN target_carbon_intensity.target_carbon_intensity; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.target_carbon_intensity.target_carbon_intensity IS 'Target Carbon Intensity (gCO2e/MJ)';


--
-- Name: COLUMN target_carbon_intensity.reduction_target_percentage; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.target_carbon_intensity.reduction_target_percentage IS 'Reduction target percentage';


--
-- Name: COLUMN target_carbon_intensity.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.target_carbon_intensity.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN target_carbon_intensity.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.target_carbon_intensity.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN target_carbon_intensity.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.target_carbon_intensity.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN target_carbon_intensity.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.target_carbon_intensity.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN target_carbon_intensity.effective_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.target_carbon_intensity.effective_date IS 'The calendar date the value became valid.';


--
-- Name: COLUMN target_carbon_intensity.effective_status; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.target_carbon_intensity.effective_status IS 'True if the value is currently valid, False if it is no longer valid.';


--
-- Name: COLUMN target_carbon_intensity.expiration_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.target_carbon_intensity.expiration_date IS 'The calendar date the value is no longer valid.';


--
-- Name: target_carbon_intensity_target_carbon_intensity_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.target_carbon_intensity_target_carbon_intensity_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.target_carbon_intensity_target_carbon_intensity_id_seq OWNER TO lcfs;

--
-- Name: target_carbon_intensity_target_carbon_intensity_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.target_carbon_intensity_target_carbon_intensity_id_seq OWNED BY public.target_carbon_intensity.target_carbon_intensity_id;


--
-- Name: task_executions; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.task_executions (
    id integer NOT NULL,
    task_id integer NOT NULL,
    started_at timestamp with time zone DEFAULT now(),
    completed_at timestamp with time zone,
    status character varying(20) NOT NULL,
    result text,
    execution_time_seconds integer,
    worker_id character varying(100),
    version character varying(50),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.task_executions OWNER TO lcfs;

--
-- Name: TABLE task_executions; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.task_executions IS 'Represents an scheduled batch tasks';


--
-- Name: COLUMN task_executions.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.task_executions.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN task_executions.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.task_executions.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN task_executions.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.task_executions.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN task_executions.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.task_executions.update_user IS 'The user who last updated this record in the database.';


--
-- Name: task_executions_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.task_executions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.task_executions_id_seq OWNER TO lcfs;

--
-- Name: task_executions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.task_executions_id_seq OWNED BY public.task_executions.id;


--
-- Name: transaction_status_view; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.transaction_status_view AS
 SELECT DISTINCT (initiative_agreement_status.status)::text AS status,
    initiative_agreement_status.create_date,
    initiative_agreement_status.update_date
   FROM public.initiative_agreement_status
UNION
 SELECT DISTINCT (admin_adjustment_status.status)::text AS status,
    admin_adjustment_status.create_date,
    admin_adjustment_status.update_date
   FROM public.admin_adjustment_status
UNION
 SELECT DISTINCT (transfer_status.status)::text AS status,
    transfer_status.create_date,
    transfer_status.update_date
   FROM public.transfer_status
UNION
 SELECT DISTINCT (compliance_report_status.status)::text AS status,
    compliance_report_status.create_date,
    compliance_report_status.update_date
   FROM public.compliance_report_status
  WHERE (compliance_report_status.status = 'Assessed'::public.compliancereportstatusenum);


ALTER VIEW public.transaction_status_view OWNER TO lcfs;

--
-- Name: transaction_transaction_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.transaction_transaction_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.transaction_transaction_id_seq OWNER TO lcfs;

--
-- Name: transaction_transaction_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.transaction_transaction_id_seq OWNED BY public.transaction.transaction_id;


--
-- Name: transfer_category_transfer_category_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.transfer_category_transfer_category_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.transfer_category_transfer_category_id_seq OWNER TO lcfs;

--
-- Name: transfer_category_transfer_category_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.transfer_category_transfer_category_id_seq OWNED BY public.transfer_category.transfer_category_id;


--
-- Name: transfer_comment_transfer_comment_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.transfer_comment_transfer_comment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.transfer_comment_transfer_comment_id_seq OWNER TO lcfs;

--
-- Name: transfer_comment_transfer_comment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.transfer_comment_transfer_comment_id_seq OWNED BY public.transfer_comment.transfer_comment_id;


--
-- Name: transfer_history_transfer_history_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.transfer_history_transfer_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.transfer_history_transfer_history_id_seq OWNER TO lcfs;

--
-- Name: transfer_history_transfer_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.transfer_history_transfer_history_id_seq OWNED BY public.transfer_history.transfer_history_id;


--
-- Name: transfer_internal_comment; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.transfer_internal_comment (
    transfer_id integer NOT NULL,
    internal_comment_id integer NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now()
);


ALTER TABLE public.transfer_internal_comment OWNER TO lcfs;

--
-- Name: TABLE transfer_internal_comment; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.transfer_internal_comment IS 'Associates internal comments with transfers.';


--
-- Name: COLUMN transfer_internal_comment.transfer_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_internal_comment.transfer_id IS 'Foreign key to transfer, part of the composite primary key.';


--
-- Name: COLUMN transfer_internal_comment.internal_comment_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_internal_comment.internal_comment_id IS 'Foreign key to internal_comment, part of the composite primary key.';


--
-- Name: COLUMN transfer_internal_comment.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_internal_comment.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN transfer_internal_comment.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transfer_internal_comment.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: transfer_status_transfer_status_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.transfer_status_transfer_status_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.transfer_status_transfer_status_id_seq OWNER TO lcfs;

--
-- Name: transfer_status_transfer_status_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.transfer_status_transfer_status_id_seq OWNED BY public.transfer_status.transfer_status_id;


--
-- Name: transfer_transfer_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.transfer_transfer_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.transfer_transfer_id_seq OWNER TO lcfs;

--
-- Name: transfer_transfer_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.transfer_transfer_id_seq OWNED BY public.transfer.transfer_id;


--
-- Name: transport_mode; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.transport_mode (
    transport_mode_id integer NOT NULL,
    transport_mode text NOT NULL,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer
);


ALTER TABLE public.transport_mode OWNER TO lcfs;

--
-- Name: TABLE transport_mode; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.transport_mode IS 'Represents a Transport Mode Type';


--
-- Name: COLUMN transport_mode.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transport_mode.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN transport_mode.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transport_mode.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN transport_mode.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transport_mode.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN transport_mode.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transport_mode.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN transport_mode.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.transport_mode.display_order IS 'Relative rank in display sorting order';


--
-- Name: transport_mode_transport_mode_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.transport_mode_transport_mode_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.transport_mode_transport_mode_id_seq OWNER TO lcfs;

--
-- Name: transport_mode_transport_mode_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.transport_mode_transport_mode_id_seq OWNED BY public.transport_mode.transport_mode_id;


--
-- Name: unit_of_measure; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.unit_of_measure (
    uom_id integer NOT NULL,
    name text NOT NULL,
    description text,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying,
    display_order integer
);


ALTER TABLE public.unit_of_measure OWNER TO lcfs;

--
-- Name: TABLE unit_of_measure; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.unit_of_measure IS 'Units used to measure energy densities';


--
-- Name: COLUMN unit_of_measure.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.unit_of_measure.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN unit_of_measure.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.unit_of_measure.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN unit_of_measure.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.unit_of_measure.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN unit_of_measure.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.unit_of_measure.update_user IS 'The user who last updated this record in the database.';


--
-- Name: COLUMN unit_of_measure.display_order; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.unit_of_measure.display_order IS 'Relative rank in display sorting order';


--
-- Name: unit_of_measure_uom_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.unit_of_measure_uom_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.unit_of_measure_uom_id_seq OWNER TO lcfs;

--
-- Name: unit_of_measure_uom_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.unit_of_measure_uom_id_seq OWNED BY public.unit_of_measure.uom_id;


--
-- Name: user_login_history; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.user_login_history (
    user_login_history_id integer NOT NULL,
    keycloak_email character varying NOT NULL,
    external_username character varying(150),
    keycloak_user_id character varying(150),
    is_login_successful boolean,
    login_error_message character varying(500),
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    bceid_business_guid character varying(64),
    bceid_business_name character varying(500)
);


ALTER TABLE public.user_login_history OWNER TO lcfs;

--
-- Name: TABLE user_login_history; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.user_login_history IS 'Keeps track of all user login attempts';


--
-- Name: COLUMN user_login_history.keycloak_email; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_login_history.keycloak_email IS 'Keycloak email address to associate on first login.';


--
-- Name: COLUMN user_login_history.external_username; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_login_history.external_username IS 'BCeID or IDIR username';


--
-- Name: COLUMN user_login_history.keycloak_user_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_login_history.keycloak_user_id IS 'This is the unique id returned from Keycloak and is the main mapping key between the LCFS user and the Keycloak user. The identity provider type will be appended as a suffix after an @ symbol. For ex. asdf1234@bceidbasic or asdf1234@idir';


--
-- Name: COLUMN user_login_history.is_login_successful; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_login_history.is_login_successful IS 'True if this login attempt was successful, false on failure.';


--
-- Name: COLUMN user_login_history.login_error_message; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_login_history.login_error_message IS 'Error text on unsuccessful login attempt.';


--
-- Name: COLUMN user_login_history.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_login_history.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN user_login_history.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_login_history.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN user_login_history.bceid_business_guid; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_login_history.bceid_business_guid IS 'BCeID business GUID from the login token, stored in upper case. Null for IDIR logins.';


--
-- Name: COLUMN user_login_history.bceid_business_name; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_login_history.bceid_business_name IS 'BCeID business legal name from the login token. Null for IDIR logins.';


--
-- Name: user_login_history_user_login_history_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.user_login_history_user_login_history_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.user_login_history_user_login_history_id_seq OWNER TO lcfs;

--
-- Name: user_login_history_user_login_history_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.user_login_history_user_login_history_id_seq OWNED BY public.user_login_history.user_login_history_id;


--
-- Name: user_profile_user_profile_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.user_profile_user_profile_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.user_profile_user_profile_id_seq OWNER TO lcfs;

--
-- Name: user_profile_user_profile_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.user_profile_user_profile_id_seq OWNED BY public.user_profile.user_profile_id;


--
-- Name: user_role; Type: TABLE; Schema: public; Owner: lcfs
--

CREATE TABLE public.user_role (
    user_role_id integer NOT NULL,
    user_profile_id integer,
    role_id integer,
    create_date timestamp with time zone DEFAULT now(),
    update_date timestamp with time zone DEFAULT now(),
    create_user character varying,
    update_user character varying
);


ALTER TABLE public.user_role OWNER TO lcfs;

--
-- Name: TABLE user_role; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON TABLE public.user_role IS 'Contains the user and role relationships';


--
-- Name: COLUMN user_role.user_role_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_role.user_role_id IS 'Unique ID for the user role';


--
-- Name: COLUMN user_role.user_profile_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_role.user_profile_id IS 'Foreign key to user_profile';


--
-- Name: COLUMN user_role.role_id; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_role.role_id IS 'Foreign key to role';


--
-- Name: COLUMN user_role.create_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_role.create_date IS 'Date and time (UTC) when the physical record was created in the database.';


--
-- Name: COLUMN user_role.update_date; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_role.update_date IS 'Date and time (UTC) when the physical record was updated in the database. It will be the same as the create_date until the record is first updated after creation.';


--
-- Name: COLUMN user_role.create_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_role.create_user IS 'The user who created this record in the database.';


--
-- Name: COLUMN user_role.update_user; Type: COMMENT; Schema: public; Owner: lcfs
--

COMMENT ON COLUMN public.user_role.update_user IS 'The user who last updated this record in the database.';


--
-- Name: user_role_user_role_id_seq; Type: SEQUENCE; Schema: public; Owner: lcfs
--

CREATE SEQUENCE public.user_role_user_role_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.user_role_user_role_id_seq OWNER TO lcfs;

--
-- Name: user_role_user_role_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: lcfs
--

ALTER SEQUENCE public.user_role_user_role_id_seq OWNED BY public.user_role.user_role_id;


--
-- Name: vw_allocation_agreement_duplicate_check; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_allocation_agreement_duplicate_check AS
 WITH latest_aa AS (
         SELECT DISTINCT ON (allocation_agreement.group_uuid) allocation_agreement.allocation_agreement_id,
            allocation_agreement.transaction_partner,
            allocation_agreement.postal_address,
            allocation_agreement.transaction_partner_email,
            allocation_agreement.transaction_partner_phone,
            allocation_agreement.ci_of_fuel,
            allocation_agreement.quantity,
            allocation_agreement.units,
            allocation_agreement.fuel_type_other,
            allocation_agreement.allocation_transaction_type_id,
            allocation_agreement.fuel_type_id,
            allocation_agreement.fuel_category_id,
            allocation_agreement.provision_of_the_act_id,
            allocation_agreement.fuel_code_id,
            allocation_agreement.compliance_report_id,
            allocation_agreement.create_date,
            allocation_agreement.update_date,
            allocation_agreement.create_user,
            allocation_agreement.update_user,
            allocation_agreement.display_order,
            allocation_agreement.group_uuid,
            allocation_agreement.version,
            allocation_agreement.action_type,
            allocation_agreement.quantity_not_sold,
            allocation_agreement.q1_quantity,
            allocation_agreement.q2_quantity,
            allocation_agreement.q3_quantity,
            allocation_agreement.q4_quantity
           FROM public.allocation_agreement
          ORDER BY allocation_agreement.group_uuid, allocation_agreement.version DESC
        ), base_data AS (
         SELECT aa.postal_address,
            lower(TRIM(BOTH FROM aa.postal_address)) AS address_normalized,
            aa.transaction_partner,
            lower(TRIM(BOTH FROM aa.transaction_partner)) AS organization_name_normalized,
            cp.description AS compliance_year,
            o.organization_code,
            o.name AS reporting_organization_name,
            lr.compliance_report_id
           FROM (((latest_aa aa
             JOIN public.v_compliance_report lr ON (((lr.compliance_report_id = aa.compliance_report_id) AND (lr.report_status <> 'Draft'::public.compliancereportstatusenum))))
             JOIN public.organization o ON ((o.organization_id = lr.organization_id)))
             JOIN public.compliance_period cp ON ((cp.compliance_period_id = lr.compliance_period_id)))
          WHERE (aa.action_type <> 'DELETE'::public.actiontypeenum)
        ), address_duplicates AS (
         SELECT base_data.postal_address,
            base_data.address_normalized,
            base_data.compliance_year,
            count(DISTINCT base_data.compliance_report_id) AS duplicate_count,
            string_agg(DISTINCT (base_data.organization_code)::text, ', '::text) AS organization_codes,
            string_agg(DISTINCT (base_data.reporting_organization_name)::text, ', '::text) AS reporting_organizations,
            string_agg(DISTINCT (base_data.compliance_report_id)::text, ', '::text) AS compliance_report_ids
           FROM base_data
          GROUP BY base_data.postal_address, base_data.address_normalized, base_data.compliance_year
         HAVING (count(DISTINCT base_data.organization_code) > 1)
        ), org_name_duplicates AS (
         SELECT base_data.transaction_partner,
            base_data.organization_name_normalized,
            base_data.compliance_year,
            count(DISTINCT base_data.compliance_report_id) AS duplicate_count,
            string_agg(DISTINCT (base_data.organization_code)::text, ', '::text) AS organization_codes,
            string_agg(DISTINCT (base_data.reporting_organization_name)::text, ', '::text) AS reporting_organizations,
            string_agg(DISTINCT (base_data.compliance_report_id)::text, ', '::text) AS compliance_report_ids
           FROM base_data
          GROUP BY base_data.transaction_partner, base_data.organization_name_normalized, base_data.compliance_year
         HAVING (count(DISTINCT base_data.organization_code) > 1)
        )
 SELECT 'Address Duplicate'::text AS "Issue Type",
    ad.postal_address AS "Duplicate Value",
    ad.compliance_year AS "Year",
    ad.duplicate_count AS "Number of Compliance Reports",
    ad.compliance_report_ids AS "Compliance Report IDs",
    ad.organization_codes AS "Organization Codes"
   FROM address_duplicates ad
UNION ALL
 SELECT 'Allocator Name Duplicate'::text AS "Issue Type",
    od.transaction_partner AS "Duplicate Value",
    od.compliance_year AS "Year",
    od.duplicate_count AS "Number of Compliance Reports",
    od.compliance_report_ids AS "Compliance Report IDs",
    od.organization_codes AS "Organization Codes"
   FROM org_name_duplicates od
  ORDER BY 3 DESC, 1, 4 DESC;


ALTER VIEW public.vw_allocation_agreement_duplicate_check OWNER TO lcfs;

--
-- Name: vw_user_login_analytics_base; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_user_login_analytics_base AS
 SELECT keycloak_email,
    keycloak_user_id,
    is_login_successful,
    login_error_message,
    create_date,
    (create_date)::date AS login_date,
    date_trunc('week'::text, ((create_date)::date)::timestamp with time zone) AS login_week,
    date_trunc('month'::text, ((create_date)::date)::timestamp with time zone) AS login_month,
    date_trunc('year'::text, ((create_date)::date)::timestamp with time zone) AS login_year,
    EXTRACT(year FROM create_date) AS year_number,
    EXTRACT(month FROM create_date) AS month_number,
    EXTRACT(dow FROM create_date) AS day_of_week,
        CASE
            WHEN (lower((keycloak_user_id)::text) ~~ '%bceid%'::text) THEN 'BCeID'::text
            WHEN (lower((keycloak_user_id)::text) ~~ '%idir%'::text) THEN 'IDIR'::text
            ELSE 'Other'::text
        END AS user_type,
    (lower((keycloak_user_id)::text) ~~ '%bceid%'::text) AS is_bceid_user,
    (lower((keycloak_user_id)::text) ~~ '%idir%'::text) AS is_idir_user
   FROM public.user_login_history;


ALTER VIEW public.vw_user_login_analytics_base OWNER TO lcfs;

--
-- Name: vw_bceid_daily_login_summary; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_bceid_daily_login_summary AS
 SELECT login_date,
    count(
        CASE
            WHEN (is_login_successful = true) THEN 1
            ELSE NULL::integer
        END) AS successful_logins,
    count(DISTINCT
        CASE
            WHEN (is_login_successful = true) THEN keycloak_email
            ELSE NULL::character varying
        END) AS unique_successful_users,
    count(
        CASE
            WHEN (is_login_successful = false) THEN 1
            ELSE NULL::integer
        END) AS failed_logins,
    count(DISTINCT
        CASE
            WHEN (is_login_successful = false) THEN keycloak_email
            ELSE NULL::character varying
        END) AS unique_failed_users,
    count(*) AS total_login_attempts,
    count(DISTINCT keycloak_email) AS total_unique_users,
    round(((((count(
        CASE
            WHEN (is_login_successful = true) THEN 1
            ELSE NULL::integer
        END))::double precision / (NULLIF(count(*), 0))::double precision) * (100)::double precision))::numeric, 2) AS success_rate_percent
   FROM public.vw_user_login_analytics_base
  WHERE (is_bceid_user = true)
  GROUP BY login_date;


ALTER VIEW public.vw_bceid_daily_login_summary OWNER TO lcfs;

--
-- Name: vw_bceid_user_statistics; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_bceid_user_statistics AS
 WITH user_daily_stats AS (
         SELECT vw_user_login_analytics_base.keycloak_email,
            vw_user_login_analytics_base.login_date,
            count(*) AS daily_login_count,
            count(
                CASE
                    WHEN (vw_user_login_analytics_base.is_login_successful = true) THEN 1
                    ELSE NULL::integer
                END) AS daily_successful_logins,
            count(
                CASE
                    WHEN (vw_user_login_analytics_base.is_login_successful = false) THEN 1
                    ELSE NULL::integer
                END) AS daily_failed_logins
           FROM public.vw_user_login_analytics_base
          WHERE (vw_user_login_analytics_base.is_bceid_user = true)
          GROUP BY vw_user_login_analytics_base.keycloak_email, vw_user_login_analytics_base.login_date
        )
 SELECT keycloak_email,
    round(avg(daily_login_count), 2) AS avg_logins_per_day,
    count(DISTINCT login_date) AS total_login_days,
    sum(daily_login_count) AS total_logins,
    sum(daily_successful_logins) AS total_successful_logins,
    sum(daily_failed_logins) AS total_failed_logins,
    min(login_date) AS first_login_date,
    max(login_date) AS last_login_date,
    ((max(login_date) - min(login_date)) + 1) AS days_since_first_login,
    round(((((count(DISTINCT login_date))::double precision / (NULLIF(((max(login_date) - min(login_date)) + 1), 0))::double precision) * (100)::double precision))::numeric, 2) AS login_frequency_percent,
    round(((((sum(daily_successful_logins))::double precision / (NULLIF(sum(daily_login_count), (0)::numeric))::double precision) * (100)::double precision))::numeric, 2) AS user_success_rate_percent
   FROM user_daily_stats
  GROUP BY keycloak_email;


ALTER VIEW public.vw_bceid_user_statistics OWNER TO lcfs;

--
-- Name: vw_compliance_report_analytics_base; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_compliance_report_analytics_base AS
 SELECT compliance_report_id,
    compliance_report_group_uuid,
    version,
    compliance_period_id,
    compliance_period,
    organization_id,
    organization_name,
    report_type,
    report_status_id,
    report_status,
    update_date,
    supplemental_initiator,
    rn
   FROM ( SELECT vcr.compliance_report_id,
            vcr.compliance_report_group_uuid,
            vcr.version,
            vcr.compliance_period_id,
            vcr.compliance_period,
            vcr.organization_id,
            vcr.organization_name,
            vcr.report_type,
            vcr.report_status_id,
            vcr.report_status,
            vcr.update_date,
            vcr.supplemental_initiator,
            row_number() OVER (PARTITION BY vcr.compliance_period, vcr.compliance_report_group_uuid, vcr.organization_id ORDER BY vcr.version DESC) AS rn
           FROM (public.v_compliance_report vcr
             JOIN public.compliance_report_status crs ON (((crs.compliance_report_status_id = vcr.report_status_id) AND (crs.status <> ALL (ARRAY['Draft'::public.compliancereportstatusenum, 'Analyst_adjustment'::public.compliancereportstatusenum])))))) ranked_reports
  WHERE (rn = 1);


ALTER VIEW public.vw_compliance_report_analytics_base OWNER TO lcfs;

--
-- Name: vw_compliance_report_chained; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_compliance_report_chained AS
 SELECT compliance_report_group_uuid AS group_uuid,
    max(version) AS max_version
   FROM public.compliance_report
  GROUP BY compliance_report_group_uuid;


ALTER VIEW public.vw_compliance_report_chained OWNER TO lcfs;

--
-- Name: vw_electricity_allocation_fse_match; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_electricity_allocation_fse_match AS
 WITH electricity_allocations AS (
         SELECT DISTINCT vcr.compliance_period AS "Compliance Year",
            vcr.organization_name AS "Reporting Organization",
            aa.transaction_partner AS "Legal Name of Transaction Partner",
            COALESCE(ft.fuel_type, (aa.fuel_type_other)::text) AS "Fuel Type",
            aa.quantity AS "Quantity",
            aa.units AS "Units"
           FROM ((public.allocation_agreement aa
             JOIN public.v_compliance_report vcr ON (((vcr.compliance_report_id = aa.compliance_report_id) AND (vcr.report_status <> 'Draft'::public.compliancereportstatusenum))))
             LEFT JOIN public.fuel_type ft ON ((aa.fuel_type_id = ft.fuel_type_id)))
          WHERE (lower(COALESCE(ft.fuel_type, (aa.fuel_type_other)::text)) ~~ '%electricity%'::text)
        ), fse_organizations AS (
         SELECT DISTINCT vcr.compliance_period AS "Compliance Year",
            vcr.organization_name AS "Reporting Organization",
            fse.organization_name AS "FSE Organization Name",
            count(*) AS "FSE Equipment Count"
           FROM (public.final_supply_equipment fse
             JOIN public.v_compliance_report vcr ON (((vcr.compliance_report_id = fse.compliance_report_id) AND (vcr.report_status <> 'Draft'::public.compliancereportstatusenum))))
          GROUP BY vcr.compliance_period, vcr.organization_name, fse.organization_name
        )
 SELECT ea."Compliance Year",
    ea."Reporting Organization",
    ea."Legal Name of Transaction Partner",
    ea."Fuel Type",
    ea."Quantity",
    ea."Units",
    fo."FSE Organization Name",
    COALESCE(fo."FSE Equipment Count", (0)::bigint) AS "FSE Equipment Count",
        CASE
            WHEN (fo."FSE Organization Name" IS NOT NULL) THEN 'Matched'::text
            ELSE 'Missing FSE Data'::text
        END AS "FSE Match Status"
   FROM (electricity_allocations ea
     LEFT JOIN fse_organizations fo ON ((((ea."Compliance Year")::text = (fo."Compliance Year")::text) AND ((ea."Reporting Organization")::text = (fo."Reporting Organization")::text) AND (lower(TRIM(BOTH FROM ea."Legal Name of Transaction Partner")) = lower(TRIM(BOTH FROM fo."FSE Organization Name"))))))
  ORDER BY ea."Compliance Year" DESC, ea."Reporting Organization", ea."Legal Name of Transaction Partner";


ALTER VIEW public.vw_electricity_allocation_fse_match OWNER TO lcfs;

--
-- Name: vw_fse_base; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_fse_base AS
 WITH target_reports AS (
         SELECT DISTINCT ON (cr.compliance_report_group_uuid) cr.compliance_report_id,
            cr.compliance_report_group_uuid,
            cr.organization_id,
            cr.version,
            cr.nickname AS report_type,
            cr.supplemental_initiator,
            (crs.status)::text AS report_status,
            cr.compliance_period_id
           FROM (public.compliance_report cr
             JOIN public.compliance_report_status crs ON ((crs.compliance_report_status_id = cr.current_status_id)))
          WHERE (crs.status <> 'Draft'::public.compliancereportstatusenum)
          ORDER BY cr.compliance_report_group_uuid, cr.version DESC
        )
 SELECT tr.compliance_period_id,
    cp.description AS compliance_year,
    v.organization_id,
    o.name AS organization_name,
    o.operating_name AS organization_operating_name,
    v.charging_equipment_compliance_id,
    v.charging_equipment_id,
    v.charging_equipment_version,
    v.charging_site_id,
    v.registration_number,
    v.compliance_report_id,
    v.compliance_report_group_uuid,
    tr.version AS report_version,
    tr.report_type,
    tr.supplemental_initiator,
    tr.report_status,
    v.site_name,
    v.street_address,
    v.city,
    v.postal_code,
    v.latitude,
    v.longitude,
    v.supply_from_date,
    v.supply_to_date,
    v.kwh_usage,
    v.compliance_notes,
    v.is_active,
    v.serial_number,
    v.manufacturer,
    v.model,
    v.level_of_equipment,
    v.level_of_equipment_id,
    v.ports,
    COALESCE(v.intended_uses, (ARRAY[]::character varying[])::text[]) AS intended_uses,
    COALESCE(v.intended_users, ARRAY[]::character varying[]) AS intended_users,
    v.allocating_organization_name,
    v.equipment_notes,
    v.power_output,
    v.capacity_utilization_percent,
    v.charging_equipment_status
   FROM (((public.mv_fse_reporting_base_pref v
     JOIN target_reports tr ON ((tr.compliance_report_id = v.compliance_report_id)))
     JOIN public.organization o ON ((o.organization_id = v.organization_id)))
     JOIN public.compliance_period cp ON ((cp.compliance_period_id = tr.compliance_period_id)));


ALTER VIEW public.vw_fse_base OWNER TO lcfs;

--
-- Name: vw_fse_duplicate_check; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_fse_duplicate_check AS
 WITH base_data AS (
         SELECT fse.street_address,
            lower(TRIM(BOTH FROM fse.street_address)) AS street_address_normalized,
            fse.city,
            lower(TRIM(BOTH FROM fse.city)) AS city_normalized,
            fse.postal_code,
            lower(TRIM(BOTH FROM fse.postal_code)) AS postal_code_normalized,
            fse.organization_name,
            lower(TRIM(BOTH FROM fse.organization_name)) AS organization_name_normalized,
            concat(lower(TRIM(BOTH FROM fse.street_address)), ', ', lower(TRIM(BOTH FROM fse.city)), ', ', lower(TRIM(BOTH FROM fse.postal_code))) AS full_address_normalized,
            vcr.compliance_period AS compliance_year,
            o.organization_code,
            o.name AS reporting_organization_name,
            vcr.compliance_report_id
           FROM (((public.final_supply_equipment fse
             JOIN public.v_compliance_report vcr ON (((vcr.compliance_report_id = fse.compliance_report_id) AND (vcr.report_status <> 'Draft'::public.compliancereportstatusenum))))
             JOIN public.organization o ON ((o.organization_id = vcr.organization_id)))
             JOIN public.compliance_period cp ON ((cp.compliance_period_id = vcr.compliance_period_id)))
        ), full_address_duplicates AS (
         SELECT concat(base_data.street_address, ', ', base_data.city, ', ', base_data.postal_code) AS full_address,
            base_data.full_address_normalized,
            base_data.compliance_year,
            count(DISTINCT base_data.compliance_report_id) AS duplicate_count,
            string_agg(DISTINCT (base_data.compliance_report_id)::text, ', '::text) AS compliance_report_ids,
            string_agg(DISTINCT (base_data.organization_code)::text, ', '::text) AS organization_codes
           FROM base_data
          GROUP BY base_data.street_address, base_data.city, base_data.postal_code, base_data.full_address_normalized, base_data.compliance_year
         HAVING (count(DISTINCT base_data.organization_code) > 1)
        ), organization_name_duplicates AS (
         SELECT base_data.organization_name,
            base_data.organization_name_normalized,
            base_data.compliance_year,
            count(DISTINCT base_data.compliance_report_id) AS duplicate_count,
            string_agg(DISTINCT (base_data.compliance_report_id)::text, ', '::text) AS compliance_report_ids,
            string_agg(DISTINCT (base_data.organization_code)::text, ', '::text) AS organization_codes
           FROM base_data
          GROUP BY base_data.organization_name, base_data.organization_name_normalized, base_data.compliance_year
         HAVING (count(DISTINCT base_data.organization_code) > 1)
        )
 SELECT 'Full Address Duplicate'::text AS "Issue Type",
    fad.full_address AS "Duplicate Value",
    fad.compliance_year AS "Year",
    fad.duplicate_count AS "Number of Compliance Reports",
    fad.compliance_report_ids AS "Compliance Report IDs",
    fad.organization_codes AS "Organization Codes"
   FROM full_address_duplicates fad
UNION ALL
 SELECT 'Organization Name Duplicate'::text AS "Issue Type",
    ond.organization_name AS "Duplicate Value",
    ond.compliance_year AS "Year",
    ond.duplicate_count AS "Number of Compliance Reports",
    ond.compliance_report_ids AS "Compliance Report IDs",
    ond.organization_codes AS "Organization Codes"
   FROM organization_name_duplicates ond
  ORDER BY 3 DESC, 1, 4 DESC;


ALTER VIEW public.vw_fse_duplicate_check OWNER TO lcfs;

--
-- Name: vw_fuel_code_base; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_fuel_code_base AS
 SELECT fc.fuel_code_id,
    fcp.fuel_code_prefix_id,
    fcp.prefix,
    fc.fuel_suffix,
    fcs.fuel_code_status_id,
    fcs.status,
    ft.fuel_type_id,
    ft.fuel_type,
    fc.company,
    fc.contact_name,
    fc.contact_email,
    fc.carbon_intensity,
    fc.edrms,
    fc.last_updated,
    fc.application_date,
    fc.approval_date,
    fc.create_date,
    fc.effective_date,
    fc.expiration_date,
    fc.effective_status,
    fc.feedstock,
    fc.feedstock_location,
    fc.feedstock_misc,
    fc.co_processed,
    fc.fuel_production_facility_city,
    fc.fuel_production_facility_province_state,
    fc.fuel_production_facility_country,
    fc.facility_nameplate_capacity,
    fc.facility_nameplate_capacity_unit,
    fc.former_company,
    finished_modes.transport_modes AS finished_fuel_transport_modes,
    feedstock_modes.transport_modes AS feedstock_fuel_transport_modes,
    additional_attrs.attribute_names AS additional_attributes,
    fc.notes
   FROM ((((((public.fuel_code fc
     JOIN public.fuel_code_prefix fcp ON ((fc.prefix_id = fcp.fuel_code_prefix_id)))
     JOIN public.fuel_code_status fcs ON ((fc.fuel_status_id = fcs.fuel_code_status_id)))
     JOIN public.fuel_type ft ON ((fc.fuel_type_id = ft.fuel_type_id)))
     LEFT JOIN LATERAL ( SELECT array_agg(tm.transport_mode ORDER BY tm.transport_mode) AS transport_modes
           FROM (public.finished_fuel_transport_mode fftm
             JOIN public.transport_mode tm ON ((fftm.transport_mode_id = tm.transport_mode_id)))
          WHERE (fftm.fuel_code_id = fc.fuel_code_id)) finished_modes ON (true))
     LEFT JOIN LATERAL ( SELECT array_agg(tm.transport_mode ORDER BY tm.transport_mode) AS transport_modes
           FROM (public.feedstock_fuel_transport_mode fftm
             JOIN public.transport_mode tm ON ((fftm.transport_mode_id = tm.transport_mode_id)))
          WHERE (fftm.fuel_code_id = fc.fuel_code_id)) feedstock_modes ON (true))
     LEFT JOIN LATERAL ( SELECT array_agg(aa.name ORDER BY COALESCE(aa.display_order, 999), aa.name) AS attribute_names
           FROM (public.fuel_code_additional_attribute fcaa
             JOIN public.additional_attribute aa ON ((fcaa.additional_attribute_id = aa.additional_attribute_id)))
          WHERE ((fcaa.fuel_code_id = fc.fuel_code_id) AND aa.active)) additional_attrs ON (true))
  WHERE (fcs.status <> 'Deleted'::public.fuel_code_status_enum);


ALTER VIEW public.vw_fuel_code_base OWNER TO lcfs;

--
-- Name: vw_fuels_other_use_base; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_fuels_other_use_base AS
 WITH latest_other_uses AS (
         SELECT ou.group_uuid,
            max(ou.version) AS max_version
           FROM public.other_uses ou
          GROUP BY ou.group_uuid
        ), selected_other_uses AS (
         SELECT ou.other_uses_id,
            ou.compliance_report_id,
            ou.fuel_type_id,
            ou.fuel_category_id,
            ou.provision_of_the_act_id,
            ou.fuel_code_id,
            ou.ci_of_fuel,
            ou.quantity_supplied,
            ou.units,
            ou.expected_use_id,
            ou.rationale,
            ou.create_date,
            ou.update_date,
            ou.create_user,
            ou.update_user,
            ou.group_uuid,
            ou.version,
            ou.action_type
           FROM (public.other_uses ou
             JOIN latest_other_uses lou ON ((((ou.group_uuid)::text = (lou.group_uuid)::text) AND (ou.version = lou.max_version))))
          WHERE (ou.action_type <> 'DELETE'::public.actiontypeenum)
        )
 SELECT sou.other_uses_id,
    sou.compliance_report_id,
    ft.fuel_type,
    fc.category,
    sou.ci_of_fuel,
    COALESCE(concat(fcp.prefix, fcode.fuel_suffix), 'N/A'::text) AS fuel_code,
    sou.quantity_supplied,
    sou.units,
    eut.name AS expected_use,
    COALESCE(sou.rationale, 'N/A'::character varying) AS rationale,
    cp.description AS compliance_period,
    org.name AS organization_name,
    (crs.status)::text AS status,
    cr.version,
    pota.description AS provision_of_the_act,
    sou.create_date,
    sou.update_date,
    sou.create_user,
    sou.update_user,
    cr.compliance_period_id,
    cr.organization_id,
    cr.current_status_id
   FROM ((((((((((selected_other_uses sou
     JOIN public.compliance_report cr ON ((sou.compliance_report_id = cr.compliance_report_id)))
     JOIN public.fuel_type ft ON ((sou.fuel_type_id = ft.fuel_type_id)))
     JOIN public.fuel_category fc ON ((sou.fuel_category_id = fc.fuel_category_id)))
     JOIN public.expected_use_type eut ON ((sou.expected_use_id = eut.expected_use_type_id)))
     JOIN public.provision_of_the_act pota ON ((sou.provision_of_the_act_id = pota.provision_of_the_act_id)))
     LEFT JOIN public.fuel_code fcode ON ((sou.fuel_code_id = fcode.fuel_code_id)))
     LEFT JOIN public.fuel_code_prefix fcp ON ((fcode.prefix_id = fcp.fuel_code_prefix_id)))
     JOIN public.compliance_period cp ON ((cr.compliance_period_id = cp.compliance_period_id)))
     JOIN public.organization org ON ((cr.organization_id = org.organization_id)))
     JOIN public.compliance_report_status crs ON ((cr.current_status_id = crs.compliance_report_status_id)))
  WHERE (crs.status <> 'Draft'::public.compliancereportstatusenum)
  ORDER BY cp.description DESC, org.name, ft.fuel_type, fc.category;


ALTER VIEW public.vw_fuels_other_use_base OWNER TO lcfs;

--
-- Name: vw_lcjfip_application_base; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_lcjfip_application_base AS
 WITH purchase_totals AS (
         SELECT pd.lcjfip_application_id,
            count(*) AS purchase_detail_count,
            sum(pd.estimated_volume) AS total_estimated_volume,
            min(pd.anticipated_delivery_date) AS first_anticipated_delivery_date,
            max(pd.anticipated_delivery_date) AS last_anticipated_delivery_date
           FROM public.lcjfip_purchase_detail pd
          GROUP BY pd.lcjfip_application_id
        ), car_types AS (
         SELECT act.lcjfip_application_id,
            string_agg((ct_1.name)::text, ', '::text ORDER BY ct_1.display_order, (ct_1.name)::text) AS car_types
           FROM (public.lcjfip_application_car_type act
             JOIN public.lcjfip_car_type ct_1 ON ((ct_1.lcjfip_car_type_id = act.car_type_id)))
          GROUP BY act.lcjfip_application_id
        ), status_dates AS (
         SELECT h.lcjfip_application_id,
            min(h.create_date) FILTER (WHERE ((s.status)::text = 'Submitted'::text)) AS first_submitted_date,
            max(h.create_date) FILTER (WHERE ((s.status)::text = ANY ((ARRAY['Approved'::character varying, 'Rejected'::character varying])::text[]))) AS decision_date
           FROM (public.lcjfip_application_history h
             JOIN public.lcjfip_application_status s ON ((s.lcjfip_application_status_id = h.status_id)))
          GROUP BY h.lcjfip_application_id
        )
 SELECT a.lcjfip_application_id,
    ('JF-'::text || a.lcjfip_application_id) AS application_number,
    st.status AS application_status,
    a.application_period_id,
    ap.description AS application_period,
    a.organization_id,
    org.name AS organization_name,
    ct.car_types,
    cert.name AS certificate_type,
    io.name AS incentive_option,
    (io.incentive_type)::text AS incentive_type,
        CASE io.incentive_type
            WHEN 'Cash'::public.lcjfip_incentive_type_enum THEN 'CAD'::text
            WHEN 'Credit'::public.lcjfip_incentive_type_enum THEN 'Credits'::text
            ELSE NULL::text
        END AS incentive_unit,
    a.estimated_carbon_intensity,
        CASE
            WHEN (fc.fuel_code_id IS NOT NULL) THEN (fcp.prefix || (fc.fuel_suffix)::text)
            ELSE NULL::text
        END AS fuel_code,
    COALESCE(pt.purchase_detail_count, (0)::bigint) AS purchase_detail_count,
    pt.total_estimated_volume,
    a.requested_incentive_volume,
    a.estimated_incentive_amount,
        CASE
            WHEN (io.incentive_type = 'Cash'::public.lcjfip_incentive_type_enum) THEN a.estimated_incentive_amount
            ELSE NULL::numeric
        END AS estimated_incentive_cad,
        CASE
            WHEN (io.incentive_type = 'Credit'::public.lcjfip_incentive_type_enum) THEN a.estimated_incentive_amount
            ELSE NULL::numeric
        END AS estimated_incentive_credits,
    rate.max_rate_per_litre AS max_incentive_rate_per_litre,
    ((a.requested_incentive_volume)::numeric * rate.max_rate_per_litre) AS max_eligible_incentive_amount,
    a.fuel_supplier_organization_id,
    COALESCE(fso.name, a.fuel_supplier_legal_name) AS fuel_supplier_name,
    (a.fuel_supplier_organization_id IS NOT NULL) AS fuel_supplier_is_lcfs_organization,
    pt.first_anticipated_delivery_date,
    pt.last_anticipated_delivery_date,
    (sd.first_submitted_date AT TIME ZONE 'America/Vancouver'::text) AS first_submitted_date,
    (a.signed_date AT TIME ZONE 'America/Vancouver'::text) AS last_submitted_date,
    (sd.decision_date AT TIME ZONE 'America/Vancouver'::text) AS decision_date,
    (a.create_date AT TIME ZONE 'America/Vancouver'::text) AS create_date,
    (a.update_date AT TIME ZONE 'America/Vancouver'::text) AS update_date
   FROM ((((((((((((public.lcjfip_application a
     JOIN public.lcjfip_application_status st ON ((st.lcjfip_application_status_id = a.status_id)))
     JOIN public.organization org ON ((org.organization_id = a.organization_id)))
     LEFT JOIN public.lcjfip_application_period ap ON ((ap.lcjfip_application_period_id = a.application_period_id)))
     LEFT JOIN public.lcjfip_certificate_type cert ON ((cert.lcjfip_certificate_type_id = a.certificate_type_id)))
     LEFT JOIN public.lcjfip_incentive_option io ON ((io.lcjfip_incentive_option_id = a.incentive_option_id)))
     LEFT JOIN public.fuel_code fc ON ((fc.fuel_code_id = a.fuel_code_id)))
     LEFT JOIN public.fuel_code_prefix fcp ON ((fcp.fuel_code_prefix_id = fc.prefix_id)))
     LEFT JOIN public.organization fso ON ((fso.organization_id = a.fuel_supplier_organization_id)))
     LEFT JOIN purchase_totals pt ON ((pt.lcjfip_application_id = a.lcjfip_application_id)))
     LEFT JOIN car_types ct ON ((ct.lcjfip_application_id = a.lcjfip_application_id)))
     LEFT JOIN status_dates sd ON ((sd.lcjfip_application_id = a.lcjfip_application_id)))
     LEFT JOIN LATERAL ( SELECT r.max_rate_per_litre
           FROM public.lcjfip_incentive_rate r
          WHERE ((r.incentive_type = io.incentive_type) AND ((r.ci_lower_bound IS NULL) OR (a.estimated_carbon_intensity > r.ci_lower_bound)) AND ((r.ci_upper_bound IS NULL) OR (a.estimated_carbon_intensity <= r.ci_upper_bound)) AND ((r.effective_date IS NULL) OR (r.effective_date <= ((COALESCE(a.signed_date, now()) AT TIME ZONE 'America/Vancouver'::text))::date)) AND ((r.expiration_date IS NULL) OR (r.expiration_date > ((COALESCE(a.signed_date, now()) AT TIME ZONE 'America/Vancouver'::text))::date)))
          ORDER BY r.effective_date DESC NULLS LAST
         LIMIT 1) rate ON (true))
  WHERE ((st.status)::text <> 'Draft'::text);


ALTER VIEW public.vw_lcjfip_application_base OWNER TO lcfs;

--
-- Name: vw_lcjfip_purchase_detail_base; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_lcjfip_purchase_detail_base AS
 WITH feedstocks AS (
         SELECT pdf.lcjfip_purchase_detail_id,
            string_agg((fs.name)::text, ', '::text ORDER BY fs.display_order, (fs.name)::text) AS feedstock_sources,
            count(*) AS feedstock_source_count
           FROM (public.lcjfip_purchase_detail_feedstock pdf
             JOIN public.lcjfip_feedstock_source fs ON ((fs.lcjfip_feedstock_source_id = pdf.feedstock_source_id)))
          GROUP BY pdf.lcjfip_purchase_detail_id
        )
 SELECT pd.lcjfip_purchase_detail_id,
    a.lcjfip_application_id,
    ('JF-'::text || a.lcjfip_application_id) AS application_number,
    st.status AS application_status,
    a.application_period_id,
    ap.description AS application_period,
    a.organization_id,
    org.name AS organization_name,
    pd.estimated_volume,
    pd.anticipated_delivery_date,
    (EXTRACT(year FROM pd.anticipated_delivery_date))::integer AS anticipated_delivery_year,
    f.feedstock_sources,
    COALESCE(f.feedstock_source_count, (0)::bigint) AS feedstock_source_count,
    pd.estimated_blend_percentage,
    pd.assumed_jet_a_price,
    pd.price_premium_from,
    pd.price_premium_to,
    (pd.price_premium_to - pd.price_premium_from) AS price_premium_range_width,
    (pd.create_date AT TIME ZONE 'America/Vancouver'::text) AS create_date,
    (pd.update_date AT TIME ZONE 'America/Vancouver'::text) AS update_date
   FROM (((((public.lcjfip_purchase_detail pd
     JOIN public.lcjfip_application a ON ((a.lcjfip_application_id = pd.lcjfip_application_id)))
     JOIN public.lcjfip_application_status st ON ((st.lcjfip_application_status_id = a.status_id)))
     JOIN public.organization org ON ((org.organization_id = a.organization_id)))
     LEFT JOIN public.lcjfip_application_period ap ON ((ap.lcjfip_application_period_id = a.application_period_id)))
     LEFT JOIN feedstocks f ON ((f.lcjfip_purchase_detail_id = pd.lcjfip_purchase_detail_id)))
  WHERE ((st.status)::text <> 'Draft'::text);


ALTER VIEW public.vw_lcjfip_purchase_detail_base OWNER TO lcfs;

--
-- Name: vw_login_failures_analysis; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_login_failures_analysis AS
 SELECT year_number,
    login_error_message,
    user_type,
    count(*) AS total_failures,
    count(DISTINCT keycloak_email) AS unique_users_with_failures,
    count(DISTINCT login_date) AS days_with_failures,
    round(avg(monthly_failures), 2) AS avg_failures_per_month,
    max(monthly_failures) AS max_failures_in_month,
    min(monthly_failures) AS min_failures_in_month
   FROM ( SELECT vw_user_login_analytics_base.keycloak_email,
            vw_user_login_analytics_base.keycloak_user_id,
            vw_user_login_analytics_base.is_login_successful,
            vw_user_login_analytics_base.login_error_message,
            vw_user_login_analytics_base.create_date,
            vw_user_login_analytics_base.login_date,
            vw_user_login_analytics_base.login_week,
            vw_user_login_analytics_base.login_month,
            vw_user_login_analytics_base.login_year,
            vw_user_login_analytics_base.year_number,
            vw_user_login_analytics_base.month_number,
            vw_user_login_analytics_base.day_of_week,
            vw_user_login_analytics_base.user_type,
            vw_user_login_analytics_base.is_bceid_user,
            vw_user_login_analytics_base.is_idir_user,
            count(*) OVER (PARTITION BY vw_user_login_analytics_base.year_number, vw_user_login_analytics_base.login_month, vw_user_login_analytics_base.login_error_message, vw_user_login_analytics_base.user_type) AS monthly_failures
           FROM public.vw_user_login_analytics_base
          WHERE ((vw_user_login_analytics_base.is_login_successful = false) AND (vw_user_login_analytics_base.login_error_message IS NOT NULL))) monthly_data
  GROUP BY year_number, login_error_message, user_type;


ALTER VIEW public.vw_login_failures_analysis OWNER TO lcfs;

--
-- Name: vw_notional_transfer_base; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_notional_transfer_base AS
 WITH latest_notional_transfers AS (
         SELECT nt.notional_transfer_id,
            nt.compliance_report_id,
            nt.legal_name,
            nt.address_for_service,
            nt.fuel_category_id,
            nt.received_or_transferred,
                CASE
                    WHEN ((nt.q1_quantity IS NOT NULL) OR (nt.q2_quantity IS NOT NULL) OR (nt.q3_quantity IS NOT NULL) OR (nt.q4_quantity IS NOT NULL)) THEN (((COALESCE(nt.q1_quantity, (0)::bigint) + COALESCE(nt.q2_quantity, (0)::bigint)) + COALESCE(nt.q3_quantity, (0)::bigint)) + COALESCE(nt.q4_quantity, (0)::bigint))
                    ELSE nt.quantity
                END AS total_quantity,
            nt.quantity AS annual_quantity,
            nt.q1_quantity,
            nt.q2_quantity,
            nt.q3_quantity,
            nt.q4_quantity,
            nt.create_date,
            nt.update_date,
            nt.create_user,
            nt.update_user,
            row_number() OVER (PARTITION BY cr_1.compliance_report_group_uuid, nt.legal_name, nt.fuel_category_id, nt.received_or_transferred ORDER BY cr_1.version DESC) AS rn
           FROM ((public.notional_transfer nt
             JOIN public.compliance_report cr_1 ON ((nt.compliance_report_id = cr_1.compliance_report_id)))
             JOIN public.compliance_report_status crs_1 ON ((cr_1.current_status_id = crs_1.compliance_report_status_id)))
          WHERE (crs_1.status <> 'Draft'::public.compliancereportstatusenum)
        )
 SELECT lnt.notional_transfer_id,
    lnt.compliance_report_id,
    lnt.legal_name AS "Legal Name of Trading Partner",
    lnt.address_for_service AS "Address for Service",
    fc.category AS "Fuel Category",
    (lnt.received_or_transferred)::text AS "Received or Transferred",
    lnt.total_quantity AS "Quantity",
    lnt.annual_quantity,
    lnt.q1_quantity AS "Q1 Quantity",
    lnt.q2_quantity AS "Q2 Quantity",
    lnt.q3_quantity AS "Q3 Quantity",
    lnt.q4_quantity AS "Q4 Quantity",
    cp.description AS "Compliance Period",
    org.name AS "Organization Name",
    (crs.status)::text AS "Report Status",
    cr.version AS "Report Version",
    lnt.create_date,
    lnt.update_date,
    lnt.create_user,
    lnt.update_user,
    cr.compliance_period_id,
    cr.organization_id,
    cr.current_status_id
   FROM (((((latest_notional_transfers lnt
     JOIN public.compliance_report cr ON ((lnt.compliance_report_id = cr.compliance_report_id)))
     JOIN public.fuel_category fc ON ((lnt.fuel_category_id = fc.fuel_category_id)))
     JOIN public.compliance_period cp ON ((cr.compliance_period_id = cp.compliance_period_id)))
     JOIN public.organization org ON ((cr.organization_id = org.organization_id)))
     JOIN public.compliance_report_status crs ON ((cr.current_status_id = crs.compliance_report_status_id)))
  WHERE (lnt.rn = 1)
  ORDER BY cp.description DESC, org.name, lnt.legal_name, fc.category;


ALTER VIEW public.vw_notional_transfer_base OWNER TO lcfs;

--
-- Name: vw_reports_waiting_review; Type: VIEW; Schema: public; Owner: lcfs
--

CREATE VIEW public.vw_reports_waiting_review AS
 WITH latest_history AS (
         SELECT crh.compliance_report_id,
            crh.create_date,
            cr_1.compliance_report_group_uuid,
            row_number() OVER (PARTITION BY cr_1.compliance_report_group_uuid ORDER BY crh.create_date DESC) AS rn
           FROM (public.vw_compliance_report_analytics_base cr_1
             JOIN public.compliance_report_history crh ON ((cr_1.compliance_report_id = crh.compliance_report_id)))
          WHERE (crh.status_id <> 1)
        )
 SELECT compliance_period.description AS "Compliance Period",
    organization.name AS organization,
    cr.compliance_report_id,
    crs.status,
    (date_part('epoch'::text, (now() - lh.create_date)) / (86400)::double precision) AS days_in_status
   FROM ((((latest_history lh
     JOIN public.vw_compliance_report_analytics_base cr ON ((cr.compliance_report_id = lh.compliance_report_id)))
     JOIN public.compliance_report_status crs ON ((cr.report_status_id = crs.compliance_report_status_id)))
     JOIN public.compliance_period ON ((compliance_period.compliance_period_id = cr.compliance_period_id)))
     JOIN public.organization ON ((cr.organization_id = organization.organization_id)))
  WHERE ((lh.rn = 1) AND ((crs.status)::text <> ALL (ARRAY['Assessed'::text, 'Exempted'::text, 'Rejected'::text, 'Not_recommended_by_analyst'::text, 'Not_recommended_by_manager'::text])))
  ORDER BY (date_part('epoch'::text, (now() - lh.create_date)) / (86400)::double precision) DESC NULLS LAST;


ALTER VIEW public.vw_reports_waiting_review OWNER TO lcfs;

--
-- Name: additional_attribute additional_attribute_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.additional_attribute ALTER COLUMN additional_attribute_id SET DEFAULT nextval('public.additional_attribute_additional_attribute_id_seq'::regclass);


--
-- Name: additional_carbon_intensity additional_uci_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.additional_carbon_intensity ALTER COLUMN additional_uci_id SET DEFAULT nextval('public.additional_carbon_intensity_additional_uci_id_seq'::regclass);


--
-- Name: admin_adjustment admin_adjustment_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment ALTER COLUMN admin_adjustment_id SET DEFAULT nextval('public.admin_adjustment_admin_adjustment_id_seq'::regclass);


--
-- Name: admin_adjustment_history admin_adjustment_history_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_history ALTER COLUMN admin_adjustment_history_id SET DEFAULT nextval('public.admin_adjustment_history_admin_adjustment_history_id_seq'::regclass);


--
-- Name: admin_adjustment_status admin_adjustment_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_status ALTER COLUMN admin_adjustment_status_id SET DEFAULT nextval('public.admin_adjustment_status_admin_adjustment_status_id_seq'::regclass);


--
-- Name: aggregator_issuance aggregator_issuance_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.aggregator_issuance ALTER COLUMN aggregator_issuance_id SET DEFAULT nextval('public.aggregator_issuance_aggregator_issuance_id_seq'::regclass);


--
-- Name: allocation_agreement allocation_agreement_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.allocation_agreement ALTER COLUMN allocation_agreement_id SET DEFAULT nextval('public.allocation_agreement_allocation_agreement_id_seq'::regclass);


--
-- Name: allocation_transaction_type allocation_transaction_type_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.allocation_transaction_type ALTER COLUMN allocation_transaction_type_id SET DEFAULT nextval('public.allocation_transaction_type_allocation_transaction_type_id_seq'::regclass);


--
-- Name: audit_log audit_log_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.audit_log ALTER COLUMN audit_log_id SET DEFAULT nextval('public.audit_log_audit_log_id_seq'::regclass);


--
-- Name: category_carbon_intensity category_carbon_intensity_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.category_carbon_intensity ALTER COLUMN category_carbon_intensity_id SET DEFAULT nextval('public.category_carbon_intensity_category_carbon_intensity_id_seq'::regclass);


--
-- Name: charging_equipment charging_equipment_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment ALTER COLUMN charging_equipment_id SET DEFAULT nextval('public.charging_equipment_charging_equipment_id_seq'::regclass);


--
-- Name: charging_equipment_status charging_equipment_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment_status ALTER COLUMN charging_equipment_status_id SET DEFAULT nextval('public.charging_equipment_status_charging_equipment_status_id_seq'::regclass);


--
-- Name: charging_power_output charging_power_output_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_power_output ALTER COLUMN charging_power_output_id SET DEFAULT nextval('public.charging_power_output_charging_power_output_id_seq'::regclass);


--
-- Name: charging_site charging_site_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site ALTER COLUMN charging_site_id SET DEFAULT nextval('public.charging_site_charging_site_id_seq'::regclass);


--
-- Name: charging_site_status charging_site_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site_status ALTER COLUMN charging_site_status_id SET DEFAULT nextval('public.charging_site_status_charging_site_status_id_seq'::regclass);


--
-- Name: ci_application ci_application_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application ALTER COLUMN ci_application_id SET DEFAULT nextval('public.ci_application_ci_application_id_seq'::regclass);


--
-- Name: ci_application_fuel_code_association ci_application_fuel_code_association_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_fuel_code_association ALTER COLUMN ci_application_fuel_code_association_id SET DEFAULT nextval('public.ci_application_fuel_code_asso_ci_application_fuel_code_asso_seq'::regclass);


--
-- Name: ci_application_history ci_application_history_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_history ALTER COLUMN ci_application_history_id SET DEFAULT nextval('public.ci_application_history_ci_application_history_id_seq'::regclass);


--
-- Name: ci_application_status ci_application_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_status ALTER COLUMN ci_application_status_id SET DEFAULT nextval('public.ci_application_status_ci_application_status_id_seq'::regclass);


--
-- Name: comment_category comment_category_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.comment_category ALTER COLUMN comment_category_id SET DEFAULT nextval('public.comment_category_comment_category_id_seq'::regclass);


--
-- Name: compliance_period compliance_period_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_period ALTER COLUMN compliance_period_id SET DEFAULT nextval('public.compliance_period_compliance_period_id_seq'::regclass);


--
-- Name: compliance_report compliance_report_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report ALTER COLUMN compliance_report_id SET DEFAULT nextval('public.compliance_report_compliance_report_id_seq'::regclass);


--
-- Name: compliance_report_charging_equipment charging_equipment_compliance_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_charging_equipment ALTER COLUMN charging_equipment_compliance_id SET DEFAULT nextval('public.compliance_report_charging_eq_charging_equipment_compliance_seq'::regclass);


--
-- Name: compliance_report_history compliance_report_history_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_history ALTER COLUMN compliance_report_history_id SET DEFAULT nextval('public.compliance_report_history_compliance_report_history_id_seq'::regclass);


--
-- Name: compliance_report_organization_snapshot organization_snapshot_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_organization_snapshot ALTER COLUMN organization_snapshot_id SET DEFAULT nextval('public.compliance_report_organization_sna_organization_snapshot_id_seq'::regclass);


--
-- Name: compliance_report_penalty_status_history penalty_status_history_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_penalty_status_history ALTER COLUMN penalty_status_history_id SET DEFAULT nextval('public.compliance_report_penalty_status__penalty_status_history_id_seq'::regclass);


--
-- Name: compliance_report_status compliance_report_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_status ALTER COLUMN compliance_report_status_id SET DEFAULT nextval('public.compliance_report_status_compliance_report_status_id_seq'::regclass);


--
-- Name: compliance_report_summary summary_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_summary ALTER COLUMN summary_id SET DEFAULT nextval('public.compliance_report_summary_summary_id_seq'::regclass);


--
-- Name: credit_market_audit_log credit_market_audit_log_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.credit_market_audit_log ALTER COLUMN credit_market_audit_log_id SET DEFAULT nextval('public.credit_market_audit_log_credit_market_audit_log_id_seq'::regclass);


--
-- Name: da_eoc_information_request da_eoc_information_request_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_information_request ALTER COLUMN da_eoc_information_request_id SET DEFAULT nextval('public.da_eoc_information_request_da_eoc_information_request_id_seq'::regclass);


--
-- Name: da_eoc_submission da_eoc_submission_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_submission ALTER COLUMN da_eoc_submission_id SET DEFAULT nextval('public.da_eoc_submission_da_eoc_submission_id_seq'::regclass);


--
-- Name: da_eoc_submission_history da_eoc_submission_history_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_submission_history ALTER COLUMN da_eoc_submission_history_id SET DEFAULT nextval('public.da_eoc_submission_history_da_eoc_submission_history_id_seq'::regclass);


--
-- Name: default_carbon_intensity default_carbon_intensity_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.default_carbon_intensity ALTER COLUMN default_carbon_intensity_id SET DEFAULT nextval('public.default_carbon_intensity_default_carbon_intensity_id_seq'::regclass);


--
-- Name: designated_action designated_action_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action ALTER COLUMN designated_action_id SET DEFAULT nextval('public.designated_action_designated_action_id_seq'::regclass);


--
-- Name: designated_action_history designated_action_history_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_history ALTER COLUMN designated_action_history_id SET DEFAULT nextval('public.designated_action_history_designated_action_history_id_seq'::regclass);


--
-- Name: designated_action_status designated_action_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_status ALTER COLUMN designated_action_status_id SET DEFAULT nextval('public.designated_action_status_designated_action_status_id_seq'::regclass);


--
-- Name: designated_action_version designated_action_version_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_version ALTER COLUMN designated_action_version_id SET DEFAULT nextval('public.designated_action_version_designated_action_version_id_seq'::regclass);


--
-- Name: document document_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.document ALTER COLUMN document_id SET DEFAULT nextval('public.document_document_id_seq'::regclass);


--
-- Name: document_folder folder_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.document_folder ALTER COLUMN folder_id SET DEFAULT nextval('public.document_folder_folder_id_seq'::regclass);


--
-- Name: end_use_type end_use_type_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.end_use_type ALTER COLUMN end_use_type_id SET DEFAULT nextval('public.end_use_type_end_use_type_id_seq'::regclass);


--
-- Name: end_user_type end_user_type_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.end_user_type ALTER COLUMN end_user_type_id SET DEFAULT nextval('public.end_user_type_end_user_type_id_seq'::regclass);


--
-- Name: energy_density energy_density_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_density ALTER COLUMN energy_density_id SET DEFAULT nextval('public.energy_density_energy_density_id_seq'::regclass);


--
-- Name: energy_effectiveness_ratio eer_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_effectiveness_ratio ALTER COLUMN eer_id SET DEFAULT nextval('public.energy_effectiveness_ratio_eer_id_seq'::regclass);


--
-- Name: evidence_requirement evidence_requirement_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_requirement ALTER COLUMN evidence_requirement_id SET DEFAULT nextval('public.evidence_requirement_evidence_requirement_id_seq'::regclass);


--
-- Name: evidence_requirement_version evidence_requirement_version_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_requirement_version ALTER COLUMN evidence_requirement_version_id SET DEFAULT nextval('public.evidence_requirement_version_evidence_requirement_version_i_seq'::regclass);


--
-- Name: evidence_submission evidence_submission_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_submission ALTER COLUMN evidence_submission_id SET DEFAULT nextval('public.evidence_submission_evidence_submission_id_seq'::regclass);


--
-- Name: evidence_submission_status evidence_submission_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_submission_status ALTER COLUMN evidence_submission_status_id SET DEFAULT nextval('public.evidence_submission_status_evidence_submission_status_id_seq'::regclass);


--
-- Name: expected_use_type expected_use_type_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.expected_use_type ALTER COLUMN expected_use_type_id SET DEFAULT nextval('public.expected_use_type_expected_use_type_id_seq'::regclass);


--
-- Name: feedstock_fuel_transport_mode feedstock_fuel_transport_mode_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.feedstock_fuel_transport_mode ALTER COLUMN feedstock_fuel_transport_mode_id SET DEFAULT nextval('public.feedstock_fuel_transport_mode_feedstock_fuel_transport_mode_seq'::regclass);


--
-- Name: final_supply_equipment final_supply_equipment_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.final_supply_equipment ALTER COLUMN final_supply_equipment_id SET DEFAULT nextval('public.final_supply_equipment_final_supply_equipment_id_seq'::regclass);


--
-- Name: finished_fuel_transport_mode finished_fuel_transport_mode_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.finished_fuel_transport_mode ALTER COLUMN finished_fuel_transport_mode_id SET DEFAULT nextval('public.finished_fuel_transport_mode_finished_fuel_transport_mode_i_seq'::regclass);


--
-- Name: forms form_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.forms ALTER COLUMN form_id SET DEFAULT nextval('public.forms_form_id_seq'::regclass);


--
-- Name: fuel_category fuel_category_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_category ALTER COLUMN fuel_category_id SET DEFAULT nextval('public.fuel_category_fuel_category_id_seq'::regclass);


--
-- Name: fuel_code fuel_code_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code ALTER COLUMN fuel_code_id SET DEFAULT nextval('public.fuel_code_fuel_code_id_seq'::regclass);


--
-- Name: fuel_code_additional_attribute fuel_code_additional_attribute_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_additional_attribute ALTER COLUMN fuel_code_additional_attribute_id SET DEFAULT nextval('public.fuel_code_additional_attribut_fuel_code_additional_attribut_seq'::regclass);


--
-- Name: fuel_code_history fuel_code_history_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_history ALTER COLUMN fuel_code_history_id SET DEFAULT nextval('public.fuel_code_history_fuel_code_history_id_seq'::regclass);


--
-- Name: fuel_code_prefix fuel_code_prefix_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_prefix ALTER COLUMN fuel_code_prefix_id SET DEFAULT nextval('public.fuel_code_prefix_fuel_code_prefix_id_seq'::regclass);


--
-- Name: fuel_code_status fuel_code_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_status ALTER COLUMN fuel_code_status_id SET DEFAULT nextval('public.fuel_code_status_fuel_code_status_id_seq'::regclass);


--
-- Name: fuel_export fuel_export_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_export ALTER COLUMN fuel_export_id SET DEFAULT nextval('public.fuel_export_fuel_export_id_seq'::regclass);


--
-- Name: fuel_instance fuel_instance_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_instance ALTER COLUMN fuel_instance_id SET DEFAULT nextval('public.fuel_instance_fuel_instance_id_seq'::regclass);


--
-- Name: fuel_production_facility fuel_production_facility_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_production_facility ALTER COLUMN fuel_production_facility_id SET DEFAULT nextval('public.fuel_production_facility_fuel_production_facility_id_seq'::regclass);


--
-- Name: fuel_supply fuel_supply_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_supply ALTER COLUMN fuel_supply_id SET DEFAULT nextval('public.fuel_supply_fuel_supply_id_seq'::regclass);


--
-- Name: fuel_type fuel_type_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_type ALTER COLUMN fuel_type_id SET DEFAULT nextval('public.fuel_type_fuel_type_id_seq'::regclass);


--
-- Name: government_notification government_notification_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.government_notification ALTER COLUMN government_notification_id SET DEFAULT nextval('public.government_notification_government_notification_id_seq'::regclass);


--
-- Name: initiative_agreement initiative_agreement_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement ALTER COLUMN initiative_agreement_id SET DEFAULT nextval('public.initiative_agreement_initiative_agreement_id_seq'::regclass);


--
-- Name: initiative_agreement_change_order initiative_agreement_change_order_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_change_order ALTER COLUMN initiative_agreement_change_order_id SET DEFAULT nextval('public.initiative_agreement_change_o_initiative_agreement_change_o_seq'::regclass);


--
-- Name: initiative_agreement_history initiative_agreement_history_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_history ALTER COLUMN initiative_agreement_history_id SET DEFAULT nextval('public.initiative_agreement_history_initiative_agreement_history_i_seq'::regclass);


--
-- Name: initiative_agreement_lifecycle_history initiative_agreement_lifecycle_history_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_lifecycle_history ALTER COLUMN initiative_agreement_lifecycle_history_id SET DEFAULT nextval('public.initiative_agreement_lifecycl_initiative_agreement_lifecyc_seq1'::regclass);


--
-- Name: initiative_agreement_lifecycle_status initiative_agreement_lifecycle_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_lifecycle_status ALTER COLUMN initiative_agreement_lifecycle_status_id SET DEFAULT nextval('public.initiative_agreement_lifecycl_initiative_agreement_lifecycl_seq'::regclass);


--
-- Name: initiative_agreement_note initiative_agreement_note_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note ALTER COLUMN initiative_agreement_note_id SET DEFAULT nextval('public.initiative_agreement_note_initiative_agreement_note_id_seq'::regclass);


--
-- Name: initiative_agreement_note_version initiative_agreement_note_version_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note_version ALTER COLUMN initiative_agreement_note_version_id SET DEFAULT nextval('public.initiative_agreement_note_ver_initiative_agreement_note_ver_seq'::regclass);


--
-- Name: initiative_agreement_status initiative_agreement_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_status ALTER COLUMN initiative_agreement_status_id SET DEFAULT nextval('public.initiative_agreement_status_initiative_agreement_status_id_seq'::regclass);


--
-- Name: initiative_agreement_version initiative_agreement_version_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_version ALTER COLUMN initiative_agreement_version_id SET DEFAULT nextval('public.initiative_agreement_version_initiative_agreement_version_i_seq'::regclass);


--
-- Name: internal_comment internal_comment_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.internal_comment ALTER COLUMN internal_comment_id SET DEFAULT nextval('public.internal_comment_internal_comment_id_seq'::regclass);


--
-- Name: lcjfip_application lcjfip_application_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application ALTER COLUMN lcjfip_application_id SET DEFAULT nextval('public.lcjfip_application_lcjfip_application_id_seq'::regclass);


--
-- Name: lcjfip_application_history lcjfip_application_history_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_history ALTER COLUMN lcjfip_application_history_id SET DEFAULT nextval('public.lcjfip_application_history_lcjfip_application_history_id_seq'::regclass);


--
-- Name: lcjfip_application_period lcjfip_application_period_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_period ALTER COLUMN lcjfip_application_period_id SET DEFAULT nextval('public.lcjfip_application_period_lcjfip_application_period_id_seq'::regclass);


--
-- Name: lcjfip_application_status lcjfip_application_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_status ALTER COLUMN lcjfip_application_status_id SET DEFAULT nextval('public.lcjfip_application_status_lcjfip_application_status_id_seq'::regclass);


--
-- Name: lcjfip_car_type lcjfip_car_type_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_car_type ALTER COLUMN lcjfip_car_type_id SET DEFAULT nextval('public.lcjfip_car_type_lcjfip_car_type_id_seq'::regclass);


--
-- Name: lcjfip_certificate_type lcjfip_certificate_type_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_certificate_type ALTER COLUMN lcjfip_certificate_type_id SET DEFAULT nextval('public.lcjfip_certificate_type_lcjfip_certificate_type_id_seq'::regclass);


--
-- Name: lcjfip_feedstock_source lcjfip_feedstock_source_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_feedstock_source ALTER COLUMN lcjfip_feedstock_source_id SET DEFAULT nextval('public.lcjfip_feedstock_source_lcjfip_feedstock_source_id_seq'::regclass);


--
-- Name: lcjfip_incentive_option lcjfip_incentive_option_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_incentive_option ALTER COLUMN lcjfip_incentive_option_id SET DEFAULT nextval('public.lcjfip_incentive_option_lcjfip_incentive_option_id_seq'::regclass);


--
-- Name: lcjfip_incentive_rate lcjfip_incentive_rate_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_incentive_rate ALTER COLUMN lcjfip_incentive_rate_id SET DEFAULT nextval('public.lcjfip_incentive_rate_lcjfip_incentive_rate_id_seq'::regclass);


--
-- Name: lcjfip_purchase_detail lcjfip_purchase_detail_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_purchase_detail ALTER COLUMN lcjfip_purchase_detail_id SET DEFAULT nextval('public.lcjfip_purchase_detail_lcjfip_purchase_detail_id_seq'::regclass);


--
-- Name: level_of_equipment level_of_equipment_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.level_of_equipment ALTER COLUMN level_of_equipment_id SET DEFAULT nextval('public.level_of_equipment_level_of_equipment_id_seq'::regclass);


--
-- Name: location id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.location ALTER COLUMN id SET DEFAULT nextval('public.location_id_seq'::regclass);


--
-- Name: login_bg_image login_bg_image_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.login_bg_image ALTER COLUMN login_bg_image_id SET DEFAULT nextval('public.login_bg_image_login_bg_image_id_seq'::regclass);


--
-- Name: notification_channel notification_channel_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_channel ALTER COLUMN notification_channel_id SET DEFAULT nextval('public.notification_channel_notification_channel_id_seq'::regclass);


--
-- Name: notification_channel_subscription notification_channel_subscription_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_channel_subscription ALTER COLUMN notification_channel_subscription_id SET DEFAULT nextval('public.notification_channel_subscrip_notification_channel_subscrip_seq'::regclass);


--
-- Name: notification_message notification_message_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_message ALTER COLUMN notification_message_id SET DEFAULT nextval('public.notification_message_notification_message_id_seq'::regclass);


--
-- Name: notification_type notification_type_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_type ALTER COLUMN notification_type_id SET DEFAULT nextval('public.notification_type_notification_type_id_seq'::regclass);


--
-- Name: notional_transfer notional_transfer_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notional_transfer ALTER COLUMN notional_transfer_id SET DEFAULT nextval('public.notional_transfer_notional_transfer_id_seq'::regclass);


--
-- Name: organization organization_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization ALTER COLUMN organization_id SET DEFAULT nextval('public.organization_organization_id_seq'::regclass);


--
-- Name: organization_address organization_address_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_address ALTER COLUMN organization_address_id SET DEFAULT nextval('public.organization_address_organization_address_id_seq'::regclass);


--
-- Name: organization_attorney_address organization_attorney_address_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_attorney_address ALTER COLUMN organization_attorney_address_id SET DEFAULT nextval('public.organization_attorney_address_organization_attorney_address_seq'::regclass);


--
-- Name: organization_available_role organization_available_role_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_available_role ALTER COLUMN organization_available_role_id SET DEFAULT nextval('public.organization_available_role_organization_available_role_id_seq'::regclass);


--
-- Name: organization_company_overview_backup organization_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_company_overview_backup ALTER COLUMN organization_id SET DEFAULT nextval('public.organization_company_overview_backup_organization_id_seq'::regclass);


--
-- Name: organization_early_issuance_by_year early_issuance_by_year_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_early_issuance_by_year ALTER COLUMN early_issuance_by_year_id SET DEFAULT nextval('public.organization_early_issuance_by_ye_early_issuance_by_year_id_seq'::regclass);


--
-- Name: organization_link_keys link_key_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_link_keys ALTER COLUMN link_key_id SET DEFAULT nextval('public.organization_link_keys_link_key_id_seq'::regclass);


--
-- Name: organization_status organization_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_status ALTER COLUMN organization_status_id SET DEFAULT nextval('public.organization_status_organization_status_id_seq'::regclass);


--
-- Name: organization_type organization_type_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_type ALTER COLUMN organization_type_id SET DEFAULT nextval('public.organization_type_organization_type_id_seq'::regclass);


--
-- Name: organization_type_association organization_type_association_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_type_association ALTER COLUMN organization_type_association_id SET DEFAULT nextval('public.organization_type_association_organization_type_association_seq'::regclass);


--
-- Name: other_uses other_uses_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.other_uses ALTER COLUMN other_uses_id SET DEFAULT nextval('public.other_uses_other_uses_id_seq'::regclass);


--
-- Name: pathway pathway_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway ALTER COLUMN pathway_id SET DEFAULT nextval('public.pathway_pathway_id_seq'::regclass);


--
-- Name: pathway_additional_attribute pathway_additional_attribute_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_additional_attribute ALTER COLUMN pathway_additional_attribute_id SET DEFAULT nextval('public.pathway_additional_attribute_pathway_additional_attribute_i_seq'::regclass);


--
-- Name: pathway_application_type pathway_application_type_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_application_type ALTER COLUMN pathway_application_type_id SET DEFAULT nextval('public.pathway_application_type_pathway_application_type_id_seq'::regclass);


--
-- Name: pathway_feedstock_transport_mode pathway_feedstock_transport_mode_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_feedstock_transport_mode ALTER COLUMN pathway_feedstock_transport_mode_id SET DEFAULT nextval('public.pathway_feedstock_transport_m_pathway_feedstock_transport_m_seq'::regclass);


--
-- Name: pathway_finished_fuel_transport_mode pathway_finished_fuel_transport_mode_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_finished_fuel_transport_mode ALTER COLUMN pathway_finished_fuel_transport_mode_id SET DEFAULT nextval('public.pathway_finished_fuel_transpo_pathway_finished_fuel_transpo_seq'::regclass);


--
-- Name: pathway_fuel_code_type pathway_fuel_code_type_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_fuel_code_type ALTER COLUMN pathway_fuel_code_type_id SET DEFAULT nextval('public.pathway_fuel_code_type_pathway_fuel_code_type_id_seq'::regclass);


--
-- Name: penalty_log penalty_log_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.penalty_log ALTER COLUMN penalty_log_id SET DEFAULT nextval('public.penalty_log_penalty_log_id_seq'::regclass);


--
-- Name: provision_of_the_act provision_of_the_act_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.provision_of_the_act ALTER COLUMN provision_of_the_act_id SET DEFAULT nextval('public.provision_of_the_act_provision_of_the_act_id_seq'::regclass);


--
-- Name: release_note_override release_note_override_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.release_note_override ALTER COLUMN release_note_override_id SET DEFAULT nextval('public.release_note_override_release_note_override_id_seq'::regclass);


--
-- Name: report_opening report_opening_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.report_opening ALTER COLUMN report_opening_id SET DEFAULT nextval('public.report_opening_report_opening_id_seq'::regclass);


--
-- Name: role role_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.role ALTER COLUMN role_id SET DEFAULT nextval('public.role_role_id_seq'::regclass);


--
-- Name: scheduled_tasks id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.scheduled_tasks ALTER COLUMN id SET DEFAULT nextval('public.scheduled_tasks_id_seq'::regclass);


--
-- Name: target_carbon_intensity target_carbon_intensity_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.target_carbon_intensity ALTER COLUMN target_carbon_intensity_id SET DEFAULT nextval('public.target_carbon_intensity_target_carbon_intensity_id_seq'::regclass);


--
-- Name: task_executions id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.task_executions ALTER COLUMN id SET DEFAULT nextval('public.task_executions_id_seq'::regclass);


--
-- Name: transaction transaction_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transaction ALTER COLUMN transaction_id SET DEFAULT nextval('public.transaction_transaction_id_seq'::regclass);


--
-- Name: transfer transfer_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer ALTER COLUMN transfer_id SET DEFAULT nextval('public.transfer_transfer_id_seq'::regclass);


--
-- Name: transfer_category transfer_category_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_category ALTER COLUMN transfer_category_id SET DEFAULT nextval('public.transfer_category_transfer_category_id_seq'::regclass);


--
-- Name: transfer_comment transfer_comment_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_comment ALTER COLUMN transfer_comment_id SET DEFAULT nextval('public.transfer_comment_transfer_comment_id_seq'::regclass);


--
-- Name: transfer_history transfer_history_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_history ALTER COLUMN transfer_history_id SET DEFAULT nextval('public.transfer_history_transfer_history_id_seq'::regclass);


--
-- Name: transfer_status transfer_status_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_status ALTER COLUMN transfer_status_id SET DEFAULT nextval('public.transfer_status_transfer_status_id_seq'::regclass);


--
-- Name: transport_mode transport_mode_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transport_mode ALTER COLUMN transport_mode_id SET DEFAULT nextval('public.transport_mode_transport_mode_id_seq'::regclass);


--
-- Name: unit_of_measure uom_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.unit_of_measure ALTER COLUMN uom_id SET DEFAULT nextval('public.unit_of_measure_uom_id_seq'::regclass);


--
-- Name: user_login_history user_login_history_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.user_login_history ALTER COLUMN user_login_history_id SET DEFAULT nextval('public.user_login_history_user_login_history_id_seq'::regclass);


--
-- Name: user_profile user_profile_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.user_profile ALTER COLUMN user_profile_id SET DEFAULT nextval('public.user_profile_user_profile_id_seq'::regclass);


--
-- Name: user_role user_role_id; Type: DEFAULT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.user_role ALTER COLUMN user_role_id SET DEFAULT nextval('public.user_role_user_role_id_seq'::regclass);


--
-- Name: charging_equipment_snapshot_c7e4d9a1b2f6 charging_equipment_snapshot_c7e4d9a1b2f6_pkey; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment_snapshot_c7e4d9a1b2f6
    ADD CONSTRAINT charging_equipment_snapshot_c7e4d9a1b2f6_pkey PRIMARY KEY (charging_equipment_id);


--
-- Name: fse_reporting_mv_refresh_state fse_reporting_mv_refresh_state_pkey; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fse_reporting_mv_refresh_state
    ADD CONSTRAINT fse_reporting_mv_refresh_state_pkey PRIMARY KEY (id);


--
-- Name: additional_attribute pk_additional_attribute; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.additional_attribute
    ADD CONSTRAINT pk_additional_attribute PRIMARY KEY (additional_attribute_id);


--
-- Name: additional_carbon_intensity pk_additional_carbon_intensity; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.additional_carbon_intensity
    ADD CONSTRAINT pk_additional_carbon_intensity PRIMARY KEY (additional_uci_id);


--
-- Name: admin_adjustment pk_admin_adjustment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment
    ADD CONSTRAINT pk_admin_adjustment PRIMARY KEY (admin_adjustment_id);


--
-- Name: admin_adjustment_document_association pk_admin_adjustment_document_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_document_association
    ADD CONSTRAINT pk_admin_adjustment_document_association PRIMARY KEY (admin_adjustment_id, document_id);


--
-- Name: admin_adjustment_history pk_admin_adjustment_history; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_history
    ADD CONSTRAINT pk_admin_adjustment_history PRIMARY KEY (admin_adjustment_history_id);


--
-- Name: admin_adjustment_internal_comment pk_admin_adjustment_internal_comment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_internal_comment
    ADD CONSTRAINT pk_admin_adjustment_internal_comment PRIMARY KEY (admin_adjustment_id, internal_comment_id);


--
-- Name: admin_adjustment_status pk_admin_adjustment_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_status
    ADD CONSTRAINT pk_admin_adjustment_status PRIMARY KEY (admin_adjustment_status_id);


--
-- Name: aggregator_issuance pk_aggregator_issuance; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.aggregator_issuance
    ADD CONSTRAINT pk_aggregator_issuance PRIMARY KEY (aggregator_issuance_id);


--
-- Name: allocation_agreement pk_allocation_agreement; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.allocation_agreement
    ADD CONSTRAINT pk_allocation_agreement PRIMARY KEY (allocation_agreement_id);


--
-- Name: allocation_transaction_type pk_allocation_transaction_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.allocation_transaction_type
    ADD CONSTRAINT pk_allocation_transaction_type PRIMARY KEY (allocation_transaction_type_id);


--
-- Name: audit_log pk_audit_log; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.audit_log
    ADD CONSTRAINT pk_audit_log PRIMARY KEY (audit_log_id);


--
-- Name: category_carbon_intensity pk_category_carbon_intensity; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.category_carbon_intensity
    ADD CONSTRAINT pk_category_carbon_intensity PRIMARY KEY (category_carbon_intensity_id);


--
-- Name: charging_equipment pk_charging_equipment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment
    ADD CONSTRAINT pk_charging_equipment PRIMARY KEY (charging_equipment_id);


--
-- Name: charging_equipment_intended_use_association pk_charging_equipment_intended_use_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment_intended_use_association
    ADD CONSTRAINT pk_charging_equipment_intended_use_association PRIMARY KEY (charging_equipment_id, charging_equipment_version, end_use_type_id);


--
-- Name: charging_equipment_intended_user_association pk_charging_equipment_intended_user_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment_intended_user_association
    ADD CONSTRAINT pk_charging_equipment_intended_user_association PRIMARY KEY (charging_equipment_id, charging_equipment_version, end_user_type_id);


--
-- Name: charging_equipment_status pk_charging_equipment_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment_status
    ADD CONSTRAINT pk_charging_equipment_status PRIMARY KEY (charging_equipment_status_id);


--
-- Name: charging_power_output pk_charging_power_output; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_power_output
    ADD CONSTRAINT pk_charging_power_output PRIMARY KEY (charging_power_output_id);


--
-- Name: charging_site pk_charging_site; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site
    ADD CONSTRAINT pk_charging_site PRIMARY KEY (charging_site_id);


--
-- Name: charging_site_document_association pk_charging_site_document_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site_document_association
    ADD CONSTRAINT pk_charging_site_document_association PRIMARY KEY (charging_site_id, document_id);


--
-- Name: charging_site_status pk_charging_site_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site_status
    ADD CONSTRAINT pk_charging_site_status PRIMARY KEY (charging_site_status_id);


--
-- Name: ci_application pk_ci_application; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application
    ADD CONSTRAINT pk_ci_application PRIMARY KEY (ci_application_id);


--
-- Name: ci_application_document_association pk_ci_application_document_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_document_association
    ADD CONSTRAINT pk_ci_application_document_association PRIMARY KEY (ci_application_id, document_id);


--
-- Name: ci_application_fuel_code_association pk_ci_application_fuel_code_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_fuel_code_association
    ADD CONSTRAINT pk_ci_application_fuel_code_association PRIMARY KEY (ci_application_fuel_code_association_id);


--
-- Name: ci_application_history pk_ci_application_history; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_history
    ADD CONSTRAINT pk_ci_application_history PRIMARY KEY (ci_application_history_id);


--
-- Name: ci_application_internal_comment pk_ci_application_internal_comment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_internal_comment
    ADD CONSTRAINT pk_ci_application_internal_comment PRIMARY KEY (ci_application_id, internal_comment_id);


--
-- Name: ci_application_status pk_ci_application_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_status
    ADD CONSTRAINT pk_ci_application_status PRIMARY KEY (ci_application_status_id);


--
-- Name: comment_category pk_comment_category; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.comment_category
    ADD CONSTRAINT pk_comment_category PRIMARY KEY (comment_category_id);


--
-- Name: compliance_period pk_compliance_period; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_period
    ADD CONSTRAINT pk_compliance_period PRIMARY KEY (compliance_period_id);


--
-- Name: compliance_report pk_compliance_report; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report
    ADD CONSTRAINT pk_compliance_report PRIMARY KEY (compliance_report_id);


--
-- Name: compliance_report_charging_equipment pk_compliance_report_charging_equipment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_charging_equipment
    ADD CONSTRAINT pk_compliance_report_charging_equipment PRIMARY KEY (charging_equipment_compliance_id);


--
-- Name: compliance_report_document_association pk_compliance_report_document_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_document_association
    ADD CONSTRAINT pk_compliance_report_document_association PRIMARY KEY (compliance_report_id, document_id);


--
-- Name: compliance_report_history pk_compliance_report_history; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_history
    ADD CONSTRAINT pk_compliance_report_history PRIMARY KEY (compliance_report_history_id);


--
-- Name: compliance_report_internal_comment pk_compliance_report_internal_comment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_internal_comment
    ADD CONSTRAINT pk_compliance_report_internal_comment PRIMARY KEY (compliance_report_id, internal_comment_id);


--
-- Name: compliance_report_organization_snapshot pk_compliance_report_organization_snapshot; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_organization_snapshot
    ADD CONSTRAINT pk_compliance_report_organization_snapshot PRIMARY KEY (organization_snapshot_id);


--
-- Name: compliance_report_penalty_status_history pk_compliance_report_penalty_status_history; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_penalty_status_history
    ADD CONSTRAINT pk_compliance_report_penalty_status_history PRIMARY KEY (penalty_status_history_id);


--
-- Name: compliance_report_status pk_compliance_report_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_status
    ADD CONSTRAINT pk_compliance_report_status PRIMARY KEY (compliance_report_status_id);


--
-- Name: compliance_report_summary pk_compliance_report_summary; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_summary
    ADD CONSTRAINT pk_compliance_report_summary PRIMARY KEY (summary_id);


--
-- Name: credit_market_audit_log pk_credit_market_audit_log; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.credit_market_audit_log
    ADD CONSTRAINT pk_credit_market_audit_log PRIMARY KEY (credit_market_audit_log_id);


--
-- Name: da_eoc_information_request pk_da_eoc_information_request; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_information_request
    ADD CONSTRAINT pk_da_eoc_information_request PRIMARY KEY (da_eoc_information_request_id);


--
-- Name: da_eoc_information_request_document_association pk_da_eoc_information_request_document_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_information_request_document_association
    ADD CONSTRAINT pk_da_eoc_information_request_document_association PRIMARY KEY (da_eoc_information_request_id, document_id);


--
-- Name: da_eoc_submission pk_da_eoc_submission; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_submission
    ADD CONSTRAINT pk_da_eoc_submission PRIMARY KEY (da_eoc_submission_id);


--
-- Name: da_eoc_submission_document_association pk_da_eoc_submission_document_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_submission_document_association
    ADD CONSTRAINT pk_da_eoc_submission_document_association PRIMARY KEY (da_eoc_submission_id, document_id);


--
-- Name: da_eoc_submission_history pk_da_eoc_submission_history; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_submission_history
    ADD CONSTRAINT pk_da_eoc_submission_history PRIMARY KEY (da_eoc_submission_history_id);


--
-- Name: default_carbon_intensity pk_default_carbon_intensity; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.default_carbon_intensity
    ADD CONSTRAINT pk_default_carbon_intensity PRIMARY KEY (default_carbon_intensity_id);


--
-- Name: designated_action pk_designated_action; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action
    ADD CONSTRAINT pk_designated_action PRIMARY KEY (designated_action_id);


--
-- Name: designated_action_document_association pk_designated_action_document_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_document_association
    ADD CONSTRAINT pk_designated_action_document_association PRIMARY KEY (designated_action_id, document_id);


--
-- Name: designated_action_history pk_designated_action_history; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_history
    ADD CONSTRAINT pk_designated_action_history PRIMARY KEY (designated_action_history_id);


--
-- Name: designated_action_internal_comment pk_designated_action_internal_comment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_internal_comment
    ADD CONSTRAINT pk_designated_action_internal_comment PRIMARY KEY (designated_action_id, internal_comment_id);


--
-- Name: designated_action_status pk_designated_action_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_status
    ADD CONSTRAINT pk_designated_action_status PRIMARY KEY (designated_action_status_id);


--
-- Name: designated_action_version pk_designated_action_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_version
    ADD CONSTRAINT pk_designated_action_version PRIMARY KEY (designated_action_version_id);


--
-- Name: document pk_document; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.document
    ADD CONSTRAINT pk_document PRIMARY KEY (document_id);


--
-- Name: document_folder pk_document_folder; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.document_folder
    ADD CONSTRAINT pk_document_folder PRIMARY KEY (folder_id);


--
-- Name: document_folder_item pk_document_folder_item; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.document_folder_item
    ADD CONSTRAINT pk_document_folder_item PRIMARY KEY (document_id);


--
-- Name: end_use_type pk_end_use_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.end_use_type
    ADD CONSTRAINT pk_end_use_type PRIMARY KEY (end_use_type_id);


--
-- Name: end_user_type pk_end_user_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.end_user_type
    ADD CONSTRAINT pk_end_user_type PRIMARY KEY (end_user_type_id);


--
-- Name: energy_density pk_energy_density; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_density
    ADD CONSTRAINT pk_energy_density PRIMARY KEY (energy_density_id);


--
-- Name: energy_effectiveness_ratio pk_energy_effectiveness_ratio; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_effectiveness_ratio
    ADD CONSTRAINT pk_energy_effectiveness_ratio PRIMARY KEY (eer_id);


--
-- Name: evidence_requirement pk_evidence_requirement; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_requirement
    ADD CONSTRAINT pk_evidence_requirement PRIMARY KEY (evidence_requirement_id);


--
-- Name: evidence_requirement_version pk_evidence_requirement_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_requirement_version
    ADD CONSTRAINT pk_evidence_requirement_version PRIMARY KEY (evidence_requirement_version_id);


--
-- Name: evidence_submission pk_evidence_submission; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_submission
    ADD CONSTRAINT pk_evidence_submission PRIMARY KEY (evidence_submission_id);


--
-- Name: evidence_submission_status pk_evidence_submission_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_submission_status
    ADD CONSTRAINT pk_evidence_submission_status PRIMARY KEY (evidence_submission_status_id);


--
-- Name: expected_use_type pk_expected_use_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.expected_use_type
    ADD CONSTRAINT pk_expected_use_type PRIMARY KEY (expected_use_type_id);


--
-- Name: feedstock_fuel_transport_mode pk_feedstock_fuel_transport_mode; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.feedstock_fuel_transport_mode
    ADD CONSTRAINT pk_feedstock_fuel_transport_mode PRIMARY KEY (feedstock_fuel_transport_mode_id);


--
-- Name: final_supply_equipment pk_final_supply_equipment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.final_supply_equipment
    ADD CONSTRAINT pk_final_supply_equipment PRIMARY KEY (final_supply_equipment_id);


--
-- Name: final_supply_equipment_reg_number pk_final_supply_equipment_reg_number; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.final_supply_equipment_reg_number
    ADD CONSTRAINT pk_final_supply_equipment_reg_number PRIMARY KEY (organization_code, postal_code);


--
-- Name: final_supply_intended_use_association pk_final_supply_intended_use_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.final_supply_intended_use_association
    ADD CONSTRAINT pk_final_supply_intended_use_association PRIMARY KEY (final_supply_equipment_id, end_use_type_id);


--
-- Name: final_supply_intended_user_association pk_final_supply_intended_user_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.final_supply_intended_user_association
    ADD CONSTRAINT pk_final_supply_intended_user_association PRIMARY KEY (final_supply_equipment_id, end_user_type_id);


--
-- Name: finished_fuel_transport_mode pk_finished_fuel_transport_mode; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.finished_fuel_transport_mode
    ADD CONSTRAINT pk_finished_fuel_transport_mode PRIMARY KEY (finished_fuel_transport_mode_id);


--
-- Name: forms pk_forms; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.forms
    ADD CONSTRAINT pk_forms PRIMARY KEY (form_id);


--
-- Name: fuel_category pk_fuel_category; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_category
    ADD CONSTRAINT pk_fuel_category PRIMARY KEY (fuel_category_id);


--
-- Name: fuel_code pk_fuel_code; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code
    ADD CONSTRAINT pk_fuel_code PRIMARY KEY (fuel_code_id);


--
-- Name: fuel_code_additional_attribute pk_fuel_code_additional_attribute; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_additional_attribute
    ADD CONSTRAINT pk_fuel_code_additional_attribute PRIMARY KEY (fuel_code_additional_attribute_id);


--
-- Name: fuel_code_history pk_fuel_code_history; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_history
    ADD CONSTRAINT pk_fuel_code_history PRIMARY KEY (fuel_code_history_id);


--
-- Name: fuel_code_prefix pk_fuel_code_prefix; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_prefix
    ADD CONSTRAINT pk_fuel_code_prefix PRIMARY KEY (fuel_code_prefix_id);


--
-- Name: fuel_code_status pk_fuel_code_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_status
    ADD CONSTRAINT pk_fuel_code_status PRIMARY KEY (fuel_code_status_id);


--
-- Name: fuel_export pk_fuel_export; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_export
    ADD CONSTRAINT pk_fuel_export PRIMARY KEY (fuel_export_id);


--
-- Name: fuel_instance pk_fuel_instance; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_instance
    ADD CONSTRAINT pk_fuel_instance PRIMARY KEY (fuel_instance_id);


--
-- Name: fuel_production_facility pk_fuel_production_facility; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_production_facility
    ADD CONSTRAINT pk_fuel_production_facility PRIMARY KEY (fuel_production_facility_id);


--
-- Name: fuel_production_facility_document_association pk_fuel_production_facility_document_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_production_facility_document_association
    ADD CONSTRAINT pk_fuel_production_facility_document_association PRIMARY KEY (fuel_production_facility_id, document_id);


--
-- Name: fuel_supply pk_fuel_supply; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_supply
    ADD CONSTRAINT pk_fuel_supply PRIMARY KEY (fuel_supply_id);


--
-- Name: fuel_type pk_fuel_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_type
    ADD CONSTRAINT pk_fuel_type PRIMARY KEY (fuel_type_id);


--
-- Name: government_notification pk_government_notification; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.government_notification
    ADD CONSTRAINT pk_government_notification PRIMARY KEY (government_notification_id);


--
-- Name: initiative_agreement_note_designated_action pk_ia_note_designated_action; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note_designated_action
    ADD CONSTRAINT pk_ia_note_designated_action PRIMARY KEY (initiative_agreement_note_id, designated_action_id);


--
-- Name: initiative_agreement pk_initiative_agreement; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement
    ADD CONSTRAINT pk_initiative_agreement PRIMARY KEY (initiative_agreement_id);


--
-- Name: initiative_agreement_change_order pk_initiative_agreement_change_order; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_change_order
    ADD CONSTRAINT pk_initiative_agreement_change_order PRIMARY KEY (initiative_agreement_change_order_id);


--
-- Name: initiative_agreement_document_association pk_initiative_agreement_document_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_document_association
    ADD CONSTRAINT pk_initiative_agreement_document_association PRIMARY KEY (initiative_agreement_id, document_id);


--
-- Name: initiative_agreement_history pk_initiative_agreement_history; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_history
    ADD CONSTRAINT pk_initiative_agreement_history PRIMARY KEY (initiative_agreement_history_id);


--
-- Name: initiative_agreement_internal_comment pk_initiative_agreement_internal_comment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_internal_comment
    ADD CONSTRAINT pk_initiative_agreement_internal_comment PRIMARY KEY (initiative_agreement_id, internal_comment_id);


--
-- Name: initiative_agreement_lifecycle_history pk_initiative_agreement_lifecycle_history; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_lifecycle_history
    ADD CONSTRAINT pk_initiative_agreement_lifecycle_history PRIMARY KEY (initiative_agreement_lifecycle_history_id);


--
-- Name: initiative_agreement_lifecycle_status pk_initiative_agreement_lifecycle_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_lifecycle_status
    ADD CONSTRAINT pk_initiative_agreement_lifecycle_status PRIMARY KEY (initiative_agreement_lifecycle_status_id);


--
-- Name: initiative_agreement_note pk_initiative_agreement_note; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note
    ADD CONSTRAINT pk_initiative_agreement_note PRIMARY KEY (initiative_agreement_note_id);


--
-- Name: initiative_agreement_note_version pk_initiative_agreement_note_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note_version
    ADD CONSTRAINT pk_initiative_agreement_note_version PRIMARY KEY (initiative_agreement_note_version_id);


--
-- Name: initiative_agreement_status pk_initiative_agreement_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_status
    ADD CONSTRAINT pk_initiative_agreement_status PRIMARY KEY (initiative_agreement_status_id);


--
-- Name: initiative_agreement_version pk_initiative_agreement_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_version
    ADD CONSTRAINT pk_initiative_agreement_version PRIMARY KEY (initiative_agreement_version_id);


--
-- Name: internal_comment pk_internal_comment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.internal_comment
    ADD CONSTRAINT pk_internal_comment PRIMARY KEY (internal_comment_id);


--
-- Name: internal_comment_document_association pk_internal_comment_document_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.internal_comment_document_association
    ADD CONSTRAINT pk_internal_comment_document_association PRIMARY KEY (internal_comment_id, document_id);


--
-- Name: lcjfip_application pk_lcjfip_application; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application
    ADD CONSTRAINT pk_lcjfip_application PRIMARY KEY (lcjfip_application_id);


--
-- Name: lcjfip_application_car_type pk_lcjfip_application_car_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_car_type
    ADD CONSTRAINT pk_lcjfip_application_car_type PRIMARY KEY (lcjfip_application_id, car_type_id);


--
-- Name: lcjfip_application_document_association pk_lcjfip_application_document_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_document_association
    ADD CONSTRAINT pk_lcjfip_application_document_association PRIMARY KEY (lcjfip_application_id, document_id);


--
-- Name: lcjfip_application_history pk_lcjfip_application_history; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_history
    ADD CONSTRAINT pk_lcjfip_application_history PRIMARY KEY (lcjfip_application_history_id);


--
-- Name: lcjfip_application_internal_comment pk_lcjfip_application_internal_comment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_internal_comment
    ADD CONSTRAINT pk_lcjfip_application_internal_comment PRIMARY KEY (lcjfip_application_id, internal_comment_id);


--
-- Name: lcjfip_application_period pk_lcjfip_application_period; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_period
    ADD CONSTRAINT pk_lcjfip_application_period PRIMARY KEY (lcjfip_application_period_id);


--
-- Name: lcjfip_application_status pk_lcjfip_application_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_status
    ADD CONSTRAINT pk_lcjfip_application_status PRIMARY KEY (lcjfip_application_status_id);


--
-- Name: lcjfip_car_type pk_lcjfip_car_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_car_type
    ADD CONSTRAINT pk_lcjfip_car_type PRIMARY KEY (lcjfip_car_type_id);


--
-- Name: lcjfip_certificate_type pk_lcjfip_certificate_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_certificate_type
    ADD CONSTRAINT pk_lcjfip_certificate_type PRIMARY KEY (lcjfip_certificate_type_id);


--
-- Name: lcjfip_feedstock_source pk_lcjfip_feedstock_source; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_feedstock_source
    ADD CONSTRAINT pk_lcjfip_feedstock_source PRIMARY KEY (lcjfip_feedstock_source_id);


--
-- Name: lcjfip_incentive_option pk_lcjfip_incentive_option; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_incentive_option
    ADD CONSTRAINT pk_lcjfip_incentive_option PRIMARY KEY (lcjfip_incentive_option_id);


--
-- Name: lcjfip_incentive_rate pk_lcjfip_incentive_rate; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_incentive_rate
    ADD CONSTRAINT pk_lcjfip_incentive_rate PRIMARY KEY (lcjfip_incentive_rate_id);


--
-- Name: lcjfip_purchase_detail pk_lcjfip_purchase_detail; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_purchase_detail
    ADD CONSTRAINT pk_lcjfip_purchase_detail PRIMARY KEY (lcjfip_purchase_detail_id);


--
-- Name: lcjfip_purchase_detail_feedstock pk_lcjfip_purchase_detail_feedstock; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_purchase_detail_feedstock
    ADD CONSTRAINT pk_lcjfip_purchase_detail_feedstock PRIMARY KEY (lcjfip_purchase_detail_id, feedstock_source_id);


--
-- Name: level_of_equipment pk_level_of_equipment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.level_of_equipment
    ADD CONSTRAINT pk_level_of_equipment PRIMARY KEY (level_of_equipment_id);


--
-- Name: location pk_location; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.location
    ADD CONSTRAINT pk_location PRIMARY KEY (id);


--
-- Name: login_bg_image pk_login_bg_image; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.login_bg_image
    ADD CONSTRAINT pk_login_bg_image PRIMARY KEY (login_bg_image_id);


--
-- Name: notification_channel pk_notification_channel; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_channel
    ADD CONSTRAINT pk_notification_channel PRIMARY KEY (notification_channel_id);


--
-- Name: notification_channel_subscription pk_notification_channel_subscription; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_channel_subscription
    ADD CONSTRAINT pk_notification_channel_subscription PRIMARY KEY (notification_channel_subscription_id);


--
-- Name: notification_message pk_notification_message; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_message
    ADD CONSTRAINT pk_notification_message PRIMARY KEY (notification_message_id);


--
-- Name: notification_type pk_notification_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_type
    ADD CONSTRAINT pk_notification_type PRIMARY KEY (notification_type_id);


--
-- Name: notional_transfer pk_notional_transfer; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notional_transfer
    ADD CONSTRAINT pk_notional_transfer PRIMARY KEY (notional_transfer_id);


--
-- Name: organization pk_organization; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization
    ADD CONSTRAINT pk_organization PRIMARY KEY (organization_id);


--
-- Name: organization_address pk_organization_address; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_address
    ADD CONSTRAINT pk_organization_address PRIMARY KEY (organization_address_id);


--
-- Name: organization_attorney_address pk_organization_attorney_address; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_attorney_address
    ADD CONSTRAINT pk_organization_attorney_address PRIMARY KEY (organization_attorney_address_id);


--
-- Name: organization_available_role pk_organization_available_role; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_available_role
    ADD CONSTRAINT pk_organization_available_role PRIMARY KEY (organization_available_role_id);


--
-- Name: organization_company_overview_backup pk_organization_company_overview_backup; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_company_overview_backup
    ADD CONSTRAINT pk_organization_company_overview_backup PRIMARY KEY (organization_id);


--
-- Name: organization_early_issuance_by_year pk_organization_early_issuance_by_year; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_early_issuance_by_year
    ADD CONSTRAINT pk_organization_early_issuance_by_year PRIMARY KEY (early_issuance_by_year_id);


--
-- Name: organization_internal_comment pk_organization_internal_comment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_internal_comment
    ADD CONSTRAINT pk_organization_internal_comment PRIMARY KEY (organization_id, internal_comment_id);


--
-- Name: organization_link_keys pk_organization_link_keys; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_link_keys
    ADD CONSTRAINT pk_organization_link_keys PRIMARY KEY (link_key_id);


--
-- Name: organization_status pk_organization_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_status
    ADD CONSTRAINT pk_organization_status PRIMARY KEY (organization_status_id);


--
-- Name: organization_type pk_organization_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_type
    ADD CONSTRAINT pk_organization_type PRIMARY KEY (organization_type_id);


--
-- Name: organization_type_association pk_organization_type_association; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_type_association
    ADD CONSTRAINT pk_organization_type_association PRIMARY KEY (organization_type_association_id);


--
-- Name: other_uses pk_other_uses; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.other_uses
    ADD CONSTRAINT pk_other_uses PRIMARY KEY (other_uses_id);


--
-- Name: pathway pk_pathway; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway
    ADD CONSTRAINT pk_pathway PRIMARY KEY (pathway_id);


--
-- Name: pathway_additional_attribute pk_pathway_additional_attribute; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_additional_attribute
    ADD CONSTRAINT pk_pathway_additional_attribute PRIMARY KEY (pathway_additional_attribute_id);


--
-- Name: pathway_application_type pk_pathway_application_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_application_type
    ADD CONSTRAINT pk_pathway_application_type PRIMARY KEY (pathway_application_type_id);


--
-- Name: pathway_feedstock_transport_mode pk_pathway_feedstock_transport_mode; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_feedstock_transport_mode
    ADD CONSTRAINT pk_pathway_feedstock_transport_mode PRIMARY KEY (pathway_feedstock_transport_mode_id);


--
-- Name: pathway_finished_fuel_transport_mode pk_pathway_finished_fuel_transport_mode; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_finished_fuel_transport_mode
    ADD CONSTRAINT pk_pathway_finished_fuel_transport_mode PRIMARY KEY (pathway_finished_fuel_transport_mode_id);


--
-- Name: pathway_fuel_code_type pk_pathway_fuel_code_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_fuel_code_type
    ADD CONSTRAINT pk_pathway_fuel_code_type PRIMARY KEY (pathway_fuel_code_type_id);


--
-- Name: penalty_log pk_penalty_log; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.penalty_log
    ADD CONSTRAINT pk_penalty_log PRIMARY KEY (penalty_log_id);


--
-- Name: penalty_log_internal_comment pk_penalty_log_internal_comment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.penalty_log_internal_comment
    ADD CONSTRAINT pk_penalty_log_internal_comment PRIMARY KEY (organization_id, internal_comment_id);


--
-- Name: provision_of_the_act pk_provision_of_the_act; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.provision_of_the_act
    ADD CONSTRAINT pk_provision_of_the_act PRIMARY KEY (provision_of_the_act_id);


--
-- Name: release_note_override pk_release_note_override; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.release_note_override
    ADD CONSTRAINT pk_release_note_override PRIMARY KEY (release_note_override_id);


--
-- Name: report_opening pk_report_opening; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.report_opening
    ADD CONSTRAINT pk_report_opening PRIMARY KEY (report_opening_id);


--
-- Name: role pk_role; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.role
    ADD CONSTRAINT pk_role PRIMARY KEY (role_id);


--
-- Name: scheduled_job_lease pk_scheduled_job_lease; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.scheduled_job_lease
    ADD CONSTRAINT pk_scheduled_job_lease PRIMARY KEY (job_name);


--
-- Name: scheduled_tasks pk_scheduled_tasks; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.scheduled_tasks
    ADD CONSTRAINT pk_scheduled_tasks PRIMARY KEY (id);


--
-- Name: target_carbon_intensity pk_target_carbon_intensity; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.target_carbon_intensity
    ADD CONSTRAINT pk_target_carbon_intensity PRIMARY KEY (target_carbon_intensity_id);


--
-- Name: task_executions pk_task_executions; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.task_executions
    ADD CONSTRAINT pk_task_executions PRIMARY KEY (id);


--
-- Name: transaction pk_transaction; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transaction
    ADD CONSTRAINT pk_transaction PRIMARY KEY (transaction_id);


--
-- Name: transfer pk_transfer; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer
    ADD CONSTRAINT pk_transfer PRIMARY KEY (transfer_id);


--
-- Name: transfer_category pk_transfer_category; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_category
    ADD CONSTRAINT pk_transfer_category PRIMARY KEY (transfer_category_id);


--
-- Name: transfer_comment pk_transfer_comment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_comment
    ADD CONSTRAINT pk_transfer_comment PRIMARY KEY (transfer_comment_id);


--
-- Name: transfer_history pk_transfer_history; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_history
    ADD CONSTRAINT pk_transfer_history PRIMARY KEY (transfer_history_id);


--
-- Name: transfer_internal_comment pk_transfer_internal_comment; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_internal_comment
    ADD CONSTRAINT pk_transfer_internal_comment PRIMARY KEY (transfer_id, internal_comment_id);


--
-- Name: transfer_status pk_transfer_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_status
    ADD CONSTRAINT pk_transfer_status PRIMARY KEY (transfer_status_id);


--
-- Name: transport_mode pk_transport_mode; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transport_mode
    ADD CONSTRAINT pk_transport_mode PRIMARY KEY (transport_mode_id);


--
-- Name: unit_of_measure pk_unit_of_measure; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.unit_of_measure
    ADD CONSTRAINT pk_unit_of_measure PRIMARY KEY (uom_id);


--
-- Name: user_login_history pk_user_login_history; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.user_login_history
    ADD CONSTRAINT pk_user_login_history PRIMARY KEY (user_login_history_id);


--
-- Name: user_profile pk_user_profile; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.user_profile
    ADD CONSTRAINT pk_user_profile PRIMARY KEY (user_profile_id);


--
-- Name: user_role pk_user_role; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.user_role
    ADD CONSTRAINT pk_user_role PRIMARY KEY (user_role_id);


--
-- Name: compliance_report_charging_equipment uix_compliance_reporting_equipment_dates; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_charging_equipment
    ADD CONSTRAINT uix_compliance_reporting_equipment_dates UNIQUE (compliance_report_group_uuid, charging_equipment_id, charging_equipment_version, supply_from_date, supply_to_date, version);


--
-- Name: compliance_report_charging_equipment uix_compliance_reporting_period_by_org; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_charging_equipment
    ADD CONSTRAINT uix_compliance_reporting_period_by_org UNIQUE (compliance_report_group_uuid, charging_equipment_id, charging_equipment_version, organization_id, version);


--
-- Name: location uniq_location; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.location
    ADD CONSTRAINT uniq_location UNIQUE (city, province_state, country);


--
-- Name: additional_attribute uq_additional_attribute_key; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.additional_attribute
    ADD CONSTRAINT uq_additional_attribute_key UNIQUE (key);


--
-- Name: additional_attribute uq_additional_attribute_name; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.additional_attribute
    ADD CONSTRAINT uq_additional_attribute_name UNIQUE (name);


--
-- Name: additional_carbon_intensity uq_additional_ci_compliance_fuel_enduse; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.additional_carbon_intensity
    ADD CONSTRAINT uq_additional_ci_compliance_fuel_enduse UNIQUE (compliance_period_id, fuel_type_id, end_use_type_id);


--
-- Name: allocation_agreement uq_allocation_agreement_group_uuid_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.allocation_agreement
    ADD CONSTRAINT uq_allocation_agreement_group_uuid_version UNIQUE (group_uuid, version);


--
-- Name: category_carbon_intensity uq_category_carbon_intensity_compliance_fuelcategory; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.category_carbon_intensity
    ADD CONSTRAINT uq_category_carbon_intensity_compliance_fuelcategory UNIQUE (compliance_period_id, fuel_category_id);


--
-- Name: charging_equipment_status uq_charging_equipment_status_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment_status
    ADD CONSTRAINT uq_charging_equipment_status_status UNIQUE (status);


--
-- Name: charging_power_output uq_charging_power_output_end_use_user_level; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_power_output
    ADD CONSTRAINT uq_charging_power_output_end_use_user_level UNIQUE (end_use_type_id, end_user_type_id, level_of_equipment_id);


--
-- Name: charging_site uq_charging_site_id_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site
    ADD CONSTRAINT uq_charging_site_id_version UNIQUE (charging_site_id, version);


--
-- Name: charging_site uq_charging_site_org_name; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site
    ADD CONSTRAINT uq_charging_site_org_name UNIQUE (organization_id, site_name, site_code, version);


--
-- Name: charging_site_status uq_charging_site_status_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site_status
    ADD CONSTRAINT uq_charging_site_status_status UNIQUE (status);


--
-- Name: ci_application_fuel_code_association uq_ci_application_fuel_code_association_ci_application_id; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_fuel_code_association
    ADD CONSTRAINT uq_ci_application_fuel_code_association_ci_application_id UNIQUE (ci_application_id, fuel_code_id);


--
-- Name: comment_category uq_comment_category_display_name; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.comment_category
    ADD CONSTRAINT uq_comment_category_display_name UNIQUE (display_name);


--
-- Name: compliance_report_organization_snapshot uq_compliance_report_organization_snapshot_report; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_organization_snapshot
    ADD CONSTRAINT uq_compliance_report_organization_snapshot_report UNIQUE (compliance_report_id);


--
-- Name: default_carbon_intensity uq_default_carbon_intensity_compliance_fueltype; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.default_carbon_intensity
    ADD CONSTRAINT uq_default_carbon_intensity_compliance_fueltype UNIQUE (compliance_period_id, fuel_type_id);


--
-- Name: designated_action uq_designated_action_agreement_number_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action
    ADD CONSTRAINT uq_designated_action_agreement_number_version UNIQUE (initiative_agreement_id, action_number, version);


--
-- Name: designated_action uq_designated_action_id_agreement_group; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action
    ADD CONSTRAINT uq_designated_action_id_agreement_group UNIQUE (designated_action_id, initiative_agreement_id, group_uuid);


--
-- Name: designated_action_version uq_designated_action_version_change_order; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_version
    ADD CONSTRAINT uq_designated_action_version_change_order UNIQUE (designated_action_id, change_order_id);


--
-- Name: designated_action_version uq_designated_action_version_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_version
    ADD CONSTRAINT uq_designated_action_version_version UNIQUE (designated_action_id, version);


--
-- Name: energy_effectiveness_ratio uq_eer_compliance_fuel_category_enduse; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_effectiveness_ratio
    ADD CONSTRAINT uq_eer_compliance_fuel_category_enduse UNIQUE (compliance_period_id, fuel_type_id, fuel_category_id, end_use_type_id);


--
-- Name: end_user_type uq_end_user_type_type_name; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.end_user_type
    ADD CONSTRAINT uq_end_user_type_type_name UNIQUE (type_name);


--
-- Name: energy_density uq_energy_density_compliance_fuel; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_density
    ADD CONSTRAINT uq_energy_density_compliance_fuel UNIQUE (compliance_period_id, fuel_type_id);


--
-- Name: evidence_requirement_version uq_evidence_requirement_version_change_order; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_requirement_version
    ADD CONSTRAINT uq_evidence_requirement_version_change_order UNIQUE (evidence_requirement_id, change_order_id);


--
-- Name: evidence_requirement_version uq_evidence_requirement_version_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_requirement_version
    ADD CONSTRAINT uq_evidence_requirement_version_version UNIQUE (evidence_requirement_id, version);


--
-- Name: feedstock_fuel_transport_mode uq_feedstock_fuel_transport_mode_fuel_code_id; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.feedstock_fuel_transport_mode
    ADD CONSTRAINT uq_feedstock_fuel_transport_mode_fuel_code_id UNIQUE (fuel_code_id, transport_mode_id);


--
-- Name: finished_fuel_transport_mode uq_finished_fuel_transport_mode_fuel_code_id; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.finished_fuel_transport_mode
    ADD CONSTRAINT uq_finished_fuel_transport_mode_fuel_code_id UNIQUE (fuel_code_id, transport_mode_id);


--
-- Name: forms uq_forms_slug; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.forms
    ADD CONSTRAINT uq_forms_slug UNIQUE (slug);


--
-- Name: fuel_code_additional_attribute uq_fuel_code_additional_attribute_fuel_code_id; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_additional_attribute
    ADD CONSTRAINT uq_fuel_code_additional_attribute_fuel_code_id UNIQUE (fuel_code_id, additional_attribute_id);


--
-- Name: fuel_export uq_fuel_export_group_uuid_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_export
    ADD CONSTRAINT uq_fuel_export_group_uuid_version UNIQUE (group_uuid, version);


--
-- Name: fuel_supply uq_fuel_supply_group_uuid_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_supply
    ADD CONSTRAINT uq_fuel_supply_group_uuid_version UNIQUE (group_uuid, version);


--
-- Name: initiative_agreement_note_designated_action uq_ia_note_da_note_group; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note_designated_action
    ADD CONSTRAINT uq_ia_note_da_note_group UNIQUE (initiative_agreement_note_id, designated_action_group_uuid);


--
-- Name: initiative_agreement_note uq_ia_note_id_agreement_id; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note
    ADD CONSTRAINT uq_ia_note_id_agreement_id UNIQUE (initiative_agreement_note_id, initiative_agreement_id);


--
-- Name: initiative_agreement_change_order uq_initiative_agreement_change_order_number; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_change_order
    ADD CONSTRAINT uq_initiative_agreement_change_order_number UNIQUE (initiative_agreement_id, change_order_number);


--
-- Name: initiative_agreement uq_initiative_agreement_ia_code; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement
    ADD CONSTRAINT uq_initiative_agreement_ia_code UNIQUE (ia_code);


--
-- Name: initiative_agreement_note_version uq_initiative_agreement_note_version_change_order; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note_version
    ADD CONSTRAINT uq_initiative_agreement_note_version_change_order UNIQUE (initiative_agreement_note_id, change_order_id);


--
-- Name: initiative_agreement_note_version uq_initiative_agreement_note_version_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note_version
    ADD CONSTRAINT uq_initiative_agreement_note_version_version UNIQUE (initiative_agreement_note_id, version);


--
-- Name: initiative_agreement_version uq_initiative_agreement_version_change_order; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_version
    ADD CONSTRAINT uq_initiative_agreement_version_change_order UNIQUE (initiative_agreement_id, change_order_id);


--
-- Name: initiative_agreement_version uq_initiative_agreement_version_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_version
    ADD CONSTRAINT uq_initiative_agreement_version_version UNIQUE (initiative_agreement_id, version);


--
-- Name: lcjfip_application_period uq_lcjfip_application_period_description; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_period
    ADD CONSTRAINT uq_lcjfip_application_period_description UNIQUE (description);


--
-- Name: lcjfip_application_status uq_lcjfip_application_status_status; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_status
    ADD CONSTRAINT uq_lcjfip_application_status_status UNIQUE (status);


--
-- Name: lcjfip_car_type uq_lcjfip_car_type_name; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_car_type
    ADD CONSTRAINT uq_lcjfip_car_type_name UNIQUE (name);


--
-- Name: lcjfip_certificate_type uq_lcjfip_certificate_type_name; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_certificate_type
    ADD CONSTRAINT uq_lcjfip_certificate_type_name UNIQUE (name);


--
-- Name: lcjfip_feedstock_source uq_lcjfip_feedstock_source_name; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_feedstock_source
    ADD CONSTRAINT uq_lcjfip_feedstock_source_name UNIQUE (name);


--
-- Name: lcjfip_incentive_option uq_lcjfip_incentive_option_name; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_incentive_option
    ADD CONSTRAINT uq_lcjfip_incentive_option_name UNIQUE (name);


--
-- Name: notional_transfer uq_notional_transfer_group_uuid_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notional_transfer
    ADD CONSTRAINT uq_notional_transfer_group_uuid_version UNIQUE (group_uuid, version);


--
-- Name: organization_available_role uq_organization_available_role_organization_id; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_available_role
    ADD CONSTRAINT uq_organization_available_role_organization_id UNIQUE (organization_id, role_id);


--
-- Name: organization_early_issuance_by_year uq_organization_early_issuance_by_year; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_early_issuance_by_year
    ADD CONSTRAINT uq_organization_early_issuance_by_year UNIQUE (organization_id, compliance_period_id);


--
-- Name: organization_link_keys uq_organization_link_keys_link_key; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_link_keys
    ADD CONSTRAINT uq_organization_link_keys_link_key UNIQUE (link_key);


--
-- Name: organization_link_keys uq_organization_link_keys_org_form; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_link_keys
    ADD CONSTRAINT uq_organization_link_keys_org_form UNIQUE (organization_id, form_id);


--
-- Name: organization uq_organization_organization_code; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization
    ADD CONSTRAINT uq_organization_organization_code UNIQUE (organization_code);


--
-- Name: organization_type_association uq_organization_type_association_organization_id; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_type_association
    ADD CONSTRAINT uq_organization_type_association_organization_id UNIQUE (organization_id, organization_type_id);


--
-- Name: other_uses uq_other_uses_group_uuid_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.other_uses
    ADD CONSTRAINT uq_other_uses_group_uuid_version UNIQUE (group_uuid, version);


--
-- Name: pathway_additional_attribute uq_pathway_additional_attribute_pathway_id; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_additional_attribute
    ADD CONSTRAINT uq_pathway_additional_attribute_pathway_id UNIQUE (pathway_id, additional_attribute_id);


--
-- Name: pathway_feedstock_transport_mode uq_pathway_feedstock_transport_mode_pathway_id; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_feedstock_transport_mode
    ADD CONSTRAINT uq_pathway_feedstock_transport_mode_pathway_id UNIQUE (pathway_id, transport_mode_id);


--
-- Name: pathway_finished_fuel_transport_mode uq_pathway_finished_fuel_transport_mode_pathway_id; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_finished_fuel_transport_mode
    ADD CONSTRAINT uq_pathway_finished_fuel_transport_mode_pathway_id UNIQUE (pathway_id, transport_mode_id);


--
-- Name: provision_of_the_act uq_provision_of_the_act_name; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.provision_of_the_act
    ADD CONSTRAINT uq_provision_of_the_act_name UNIQUE (name);


--
-- Name: release_note_override uq_release_note_override_version; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.release_note_override
    ADD CONSTRAINT uq_release_note_override_version UNIQUE (version);


--
-- Name: report_opening uq_report_opening_compliance_year; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.report_opening
    ADD CONSTRAINT uq_report_opening_compliance_year UNIQUE (compliance_year);


--
-- Name: role uq_role_name; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.role
    ADD CONSTRAINT uq_role_name UNIQUE (name);


--
-- Name: target_carbon_intensity uq_target_carbon_intensity_compliance_fuel; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.target_carbon_intensity
    ADD CONSTRAINT uq_target_carbon_intensity_compliance_fuel UNIQUE (compliance_period_id, fuel_category_id);


--
-- Name: notification_channel_subscription uq_user_channel_type; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_channel_subscription
    ADD CONSTRAINT uq_user_channel_type UNIQUE (user_profile_id, notification_channel_id, notification_type_id);


--
-- Name: user_profile uq_user_profile_keycloak_username; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.user_profile
    ADD CONSTRAINT uq_user_profile_keycloak_username UNIQUE (keycloak_username);


--
-- Name: user_role user_role_unique_constraint; Type: CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.user_role
    ADD CONSTRAINT user_role_unique_constraint UNIQUE (user_profile_id, role_id);


--
-- Name: charging_equipment_snapshot_c7e4d9a1b2f6_equipment_number_idx; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX charging_equipment_snapshot_c7e4d9a1b2f6_equipment_number_idx ON public.charging_equipment_snapshot_c7e4d9a1b2f6 USING btree (equipment_number);


--
-- Name: charging_equipment_snapshot_c7e4d9a1b2f6_status_id_idx; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX charging_equipment_snapshot_c7e4d9a1b2f6_status_id_idx ON public.charging_equipment_snapshot_c7e4d9a1b2f6 USING btree (status_id);


--
-- Name: charging_equipment_snapshot_c7e4d9a1b_level_of_equipment_id_idx; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX charging_equipment_snapshot_c7e4d9a1b_level_of_equipment_id_idx ON public.charging_equipment_snapshot_c7e4d9a1b2f6 USING btree (level_of_equipment_id);


--
-- Name: idx_allocation_agreement_addr_norm; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_allocation_agreement_addr_norm ON public.allocation_agreement USING btree (lower(TRIM(BOTH FROM postal_address)));


--
-- Name: idx_allocation_agreement_report_group_version_action; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_allocation_agreement_report_group_version_action ON public.allocation_agreement USING btree (compliance_report_id, group_uuid, version DESC, action_type);


--
-- Name: idx_audit_log_create_date; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_audit_log_create_date ON public.audit_log USING btree (create_date);


--
-- Name: idx_audit_log_create_user; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_audit_log_create_user ON public.audit_log USING btree (create_user);


--
-- Name: idx_audit_log_delta; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_audit_log_delta ON public.audit_log USING gin (delta);


--
-- Name: idx_audit_log_operation; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_audit_log_operation ON public.audit_log USING btree (operation);


--
-- Name: idx_charging_equipment_equipment_number; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_charging_equipment_equipment_number ON public.charging_equipment USING btree (equipment_number);


--
-- Name: idx_charging_equipment_group_uuid_version_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_charging_equipment_group_uuid_version_id ON public.charging_equipment USING btree (group_uuid, version DESC, charging_equipment_id DESC);


--
-- Name: idx_charging_equipment_level_of_equipment_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_charging_equipment_level_of_equipment_id ON public.charging_equipment USING btree (level_of_equipment_id);


--
-- Name: idx_charging_equipment_status_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_charging_equipment_status_id ON public.charging_equipment USING btree (status_id);


--
-- Name: idx_charging_site_group_uuid_org_version; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_charging_site_group_uuid_org_version ON public.charging_site USING btree (group_uuid, organization_id, version DESC);


--
-- Name: idx_charging_site_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_charging_site_organization_id ON public.charging_site USING btree (organization_id);


--
-- Name: idx_charging_site_site_code; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_charging_site_site_code ON public.charging_site USING btree (site_code);


--
-- Name: idx_charging_site_status_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_charging_site_status_id ON public.charging_site USING btree (status_id);


--
-- Name: idx_compliance_report_assigned_analyst_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_compliance_report_assigned_analyst_id ON public.compliance_report USING btree (assigned_analyst_id);


--
-- Name: idx_compliance_report_group_uuid_version_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_compliance_report_group_uuid_version_id ON public.compliance_report USING btree (compliance_report_group_uuid, version, compliance_report_id);


--
-- Name: idx_compliance_report_org_period_version; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_compliance_report_org_period_version ON public.compliance_report USING btree (organization_id, compliance_period_id, version DESC);


--
-- Name: idx_cpo_level_user_use_lookup; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_cpo_level_user_use_lookup ON public.charging_power_output USING btree (level_of_equipment_id, end_user_type_id, end_use_type_id);


--
-- Name: idx_cr_internal_comment_group_uuid; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_cr_internal_comment_group_uuid ON public.compliance_report_internal_comment USING btree (compliance_report_group_uuid);


--
-- Name: idx_crce_org_report_active_equipment_version; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_crce_org_report_active_equipment_version ON public.compliance_report_charging_equipment USING btree (organization_id, compliance_report_id, is_active, charging_equipment_id, charging_equipment_version);


--
-- Name: idx_credit_market_audit_log_changed_by; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_credit_market_audit_log_changed_by ON public.credit_market_audit_log USING btree (changed_by);


--
-- Name: idx_credit_market_audit_log_create_date; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_credit_market_audit_log_create_date ON public.credit_market_audit_log USING btree (create_date);


--
-- Name: idx_designated_action_internal_comment_group_uuid; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_designated_action_internal_comment_group_uuid ON public.designated_action_internal_comment USING btree (designated_action_group_uuid);


--
-- Name: idx_final_supply_equipment_report_create_date; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_final_supply_equipment_report_create_date ON public.final_supply_equipment USING btree (compliance_report_id, create_date);


--
-- Name: idx_forms_slug; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_forms_slug ON public.forms USING btree (slug);


--
-- Name: idx_fse_full_address_norm; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_fse_full_address_norm ON public.final_supply_equipment USING btree (lower(TRIM(BOTH FROM street_address)), lower(TRIM(BOTH FROM city)), lower(TRIM(BOTH FROM postal_code)));


--
-- Name: idx_fse_organization_name_norm; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_fse_organization_name_norm ON public.final_supply_equipment USING btree (lower(TRIM(BOTH FROM organization_name)));


--
-- Name: idx_fuel_export_report_group_version_action; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_fuel_export_report_group_version_action ON public.fuel_export USING btree (compliance_report_id, group_uuid, version DESC, action_type);


--
-- Name: idx_fuel_supply_report_group_version_action; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_fuel_supply_report_group_version_action ON public.fuel_supply USING btree (compliance_report_id, group_uuid, version DESC, action_type);


--
-- Name: idx_internal_comment_create_date; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_internal_comment_create_date ON public.internal_comment USING btree (create_date);


--
-- Name: idx_internal_comment_org_year_cat_vis; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_internal_comment_org_year_cat_vis ON public.internal_comment USING btree (organization_id, compliance_year, comment_category_id, visibility, create_date DESC);


--
-- Name: idx_internal_comment_search_vector; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_internal_comment_search_vector ON public.internal_comment USING gin (comment_search_vector);


--
-- Name: idx_login_bg_image_is_active; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_login_bg_image_is_active ON public.login_bg_image USING btree (is_active);


--
-- Name: idx_notional_transfer_report_group_version_action; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_notional_transfer_report_group_version_action ON public.notional_transfer USING btree (compliance_report_id, group_uuid, version DESC, action_type);


--
-- Name: idx_organization_internal_comment_org_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_organization_internal_comment_org_id ON public.organization_internal_comment USING btree (organization_id);


--
-- Name: idx_organization_link_keys_form_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_organization_link_keys_form_id ON public.organization_link_keys USING btree (form_id);


--
-- Name: idx_organization_link_keys_org_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_organization_link_keys_org_id ON public.organization_link_keys USING btree (organization_id);


--
-- Name: idx_other_uses_report_group_version_action; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX idx_other_uses_report_group_version_action ON public.other_uses USING btree (compliance_report_id, group_uuid, version DESC, action_type);


--
-- Name: ix_admin_adjustment_history_admin_adjustment_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_admin_adjustment_history_admin_adjustment_id ON public.admin_adjustment_history USING btree (admin_adjustment_id);


--
-- Name: ix_admin_adjustment_to_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_admin_adjustment_to_organization_id ON public.admin_adjustment USING btree (to_organization_id);


--
-- Name: ix_admin_adjustment_transaction_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_admin_adjustment_transaction_id ON public.admin_adjustment USING btree (transaction_id);


--
-- Name: ix_aggregator_issuance_to_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_aggregator_issuance_to_organization_id ON public.aggregator_issuance USING btree (to_organization_id);


--
-- Name: ix_aggregator_issuance_transaction_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_aggregator_issuance_transaction_id ON public.aggregator_issuance USING btree (transaction_id);


--
-- Name: ix_allocation_agreement_compliance_report_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_allocation_agreement_compliance_report_id ON public.allocation_agreement USING btree (compliance_report_id);


--
-- Name: ix_allocation_agreement_group_uuid; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_allocation_agreement_group_uuid ON public.allocation_agreement USING btree (group_uuid);


--
-- Name: ix_ce_intended_use_equipment_version; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ce_intended_use_equipment_version ON public.charging_equipment_intended_use_association USING btree (charging_equipment_id, charging_equipment_version);


--
-- Name: ix_ce_intended_user_equipment_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ce_intended_user_equipment_id ON public.charging_equipment_intended_user_association USING btree (charging_equipment_id);


--
-- Name: ix_ce_intended_user_equipment_version; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ce_intended_user_equipment_version ON public.charging_equipment_intended_user_association USING btree (charging_equipment_id, charging_equipment_version);


--
-- Name: ix_ce_intended_user_user_type_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ce_intended_user_user_type_id ON public.charging_equipment_intended_user_association USING btree (end_user_type_id);


--
-- Name: ix_charging_site_allocating_org_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_charging_site_allocating_org_id ON public.charging_site USING btree (allocating_organization_id);


--
-- Name: ix_charging_site_group_uuid_version_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_charging_site_group_uuid_version_id ON public.charging_site USING btree (group_uuid, version DESC, charging_site_id DESC);


--
-- Name: ix_ci_application_assigned_analyst_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ci_application_assigned_analyst_id ON public.ci_application USING btree (assigned_analyst_id);


--
-- Name: ix_ci_application_fuel_code_association_ci_application_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ci_application_fuel_code_association_ci_application_id ON public.ci_application_fuel_code_association USING btree (ci_application_id);


--
-- Name: ix_ci_application_fuel_code_association_fuel_code_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ci_application_fuel_code_association_fuel_code_id ON public.ci_application_fuel_code_association USING btree (fuel_code_id);


--
-- Name: ix_ci_application_fuel_code_association_pathway_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ci_application_fuel_code_association_pathway_id ON public.ci_application_fuel_code_association USING btree (pathway_id);


--
-- Name: ix_ci_application_fuel_production_facility_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ci_application_fuel_production_facility_id ON public.ci_application USING btree (fuel_production_facility_id);


--
-- Name: ix_ci_application_history_ci_application_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ci_application_history_ci_application_id ON public.ci_application_history USING btree (ci_application_id);


--
-- Name: ix_ci_application_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ci_application_organization_id ON public.ci_application USING btree (organization_id);


--
-- Name: ix_ci_application_status_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ci_application_status_id ON public.ci_application USING btree (status_id);


--
-- Name: ix_compliance_report_charging_equipment_charging_equipment_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_compliance_report_charging_equipment_charging_equipment_id ON public.compliance_report_charging_equipment USING btree (charging_equipment_id);


--
-- Name: ix_compliance_report_charging_equipment_compliance_report_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_compliance_report_charging_equipment_compliance_report_id ON public.compliance_report_charging_equipment USING btree (compliance_report_id);


--
-- Name: ix_compliance_report_charging_equipment_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_compliance_report_charging_equipment_organization_id ON public.compliance_report_charging_equipment USING btree (organization_id);


--
-- Name: ix_compliance_report_compliance_period_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_compliance_report_compliance_period_id ON public.compliance_report USING btree (compliance_period_id);


--
-- Name: ix_compliance_report_compliance_report_group_uuid; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_compliance_report_compliance_report_group_uuid ON public.compliance_report USING btree (compliance_report_group_uuid);


--
-- Name: ix_compliance_report_current_status_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_compliance_report_current_status_id ON public.compliance_report USING btree (current_status_id);


--
-- Name: ix_compliance_report_history_compliance_report_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_compliance_report_history_compliance_report_id ON public.compliance_report_history USING btree (compliance_report_id);


--
-- Name: ix_compliance_report_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_compliance_report_organization_id ON public.compliance_report USING btree (organization_id);


--
-- Name: ix_compliance_report_summary_compliance_report_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_compliance_report_summary_compliance_report_id ON public.compliance_report_summary USING btree (compliance_report_id);


--
-- Name: ix_compliance_report_transaction_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_compliance_report_transaction_id ON public.compliance_report USING btree (transaction_id);


--
-- Name: ix_cr_organization_snapshot_compliance_report_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_cr_organization_snapshot_compliance_report_id ON public.compliance_report_organization_snapshot USING btree (compliance_report_id);


--
-- Name: ix_crce_reporting_revision_key; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_crce_reporting_revision_key ON public.compliance_report_charging_equipment USING btree (compliance_report_group_uuid, charging_equipment_id, charging_equipment_version, organization_id, version DESC);


--
-- Name: ix_da_eoc_information_request_da_eoc_submission_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_da_eoc_information_request_da_eoc_submission_id ON public.da_eoc_information_request USING btree (da_eoc_submission_id);


--
-- Name: ix_da_eoc_information_request_document_association_document_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_da_eoc_information_request_document_association_document_id ON public.da_eoc_information_request_document_association USING btree (document_id);


--
-- Name: ix_da_eoc_information_request_evidence_requirement_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_da_eoc_information_request_evidence_requirement_id ON public.da_eoc_information_request USING btree (evidence_requirement_id);


--
-- Name: ix_da_eoc_submission_designated_action_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_da_eoc_submission_designated_action_id ON public.da_eoc_submission USING btree (designated_action_id);


--
-- Name: ix_da_eoc_submission_document_association_document_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_da_eoc_submission_document_association_document_id ON public.da_eoc_submission_document_association USING btree (document_id);


--
-- Name: ix_da_eoc_submission_history_sub_status_event; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_da_eoc_submission_history_sub_status_event ON public.da_eoc_submission_history USING btree (da_eoc_submission_id, event, da_eoc_submission_history_id);


--
-- Name: ix_da_eoc_submission_history_submission_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_da_eoc_submission_history_submission_id ON public.da_eoc_submission_history USING btree (da_eoc_submission_id);


--
-- Name: ix_da_eoc_submission_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_da_eoc_submission_organization_id ON public.da_eoc_submission USING btree (organization_id);


--
-- Name: ix_designated_action_assigned_analyst_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_designated_action_assigned_analyst_id ON public.designated_action USING btree (assigned_analyst_id);


--
-- Name: ix_designated_action_current_status_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_designated_action_current_status_id ON public.designated_action USING btree (current_status_id);


--
-- Name: ix_designated_action_group_uuid; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_designated_action_group_uuid ON public.designated_action USING btree (group_uuid);


--
-- Name: ix_designated_action_history_designated_action_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_designated_action_history_designated_action_id ON public.designated_action_history USING btree (designated_action_id);


--
-- Name: ix_designated_action_history_group_uuid; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_designated_action_history_group_uuid ON public.designated_action_history USING btree (designated_action_group_uuid);


--
-- Name: ix_designated_action_initiative_agreement_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_designated_action_initiative_agreement_id ON public.designated_action USING btree (initiative_agreement_id);


--
-- Name: ix_designated_action_pending_change_order_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_designated_action_pending_change_order_id ON public.designated_action USING btree (pending_change_order_id);


--
-- Name: ix_designated_action_transaction_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_designated_action_transaction_id ON public.designated_action USING btree (transaction_id);


--
-- Name: ix_designated_action_version_change_order_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_designated_action_version_change_order_id ON public.designated_action_version USING btree (change_order_id);


--
-- Name: ix_designated_action_version_designated_action_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_designated_action_version_designated_action_id ON public.designated_action_version USING btree (designated_action_id);


--
-- Name: ix_document_deleted_group_uuid; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_document_deleted_group_uuid ON public.document USING btree (deleted_group_uuid);


--
-- Name: ix_document_folder_deleted_group_uuid; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_document_folder_deleted_group_uuid ON public.document_folder USING btree (deleted_group_uuid);


--
-- Name: ix_document_folder_item_folder_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_document_folder_item_folder_id ON public.document_folder_item USING btree (folder_id);


--
-- Name: ix_document_folder_parent; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_document_folder_parent ON public.document_folder USING btree (parent_type, parent_id);


--
-- Name: ix_document_live; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_document_live ON public.document USING btree (document_id) WHERE (deleted_date IS NULL);


--
-- Name: ix_evidence_requirement_designated_action_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_evidence_requirement_designated_action_id ON public.evidence_requirement USING btree (designated_action_id);


--
-- Name: ix_evidence_requirement_pending_change_order_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_evidence_requirement_pending_change_order_id ON public.evidence_requirement USING btree (pending_change_order_id);


--
-- Name: ix_evidence_requirement_reviewed_by_user_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_evidence_requirement_reviewed_by_user_id ON public.evidence_requirement USING btree (reviewed_by_user_id);


--
-- Name: ix_evidence_requirement_version_change_order_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_evidence_requirement_version_change_order_id ON public.evidence_requirement_version USING btree (change_order_id);


--
-- Name: ix_evidence_requirement_version_evidence_requirement_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_evidence_requirement_version_evidence_requirement_id ON public.evidence_requirement_version USING btree (evidence_requirement_id);


--
-- Name: ix_evidence_submission_current_status_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_evidence_submission_current_status_id ON public.evidence_submission USING btree (current_status_id);


--
-- Name: ix_evidence_submission_designated_action_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_evidence_submission_designated_action_id ON public.evidence_submission USING btree (designated_action_id);


--
-- Name: ix_final_supply_equipment_compliance_report_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_final_supply_equipment_compliance_report_id ON public.final_supply_equipment USING btree (compliance_report_id);


--
-- Name: ix_final_supply_equipment_level_of_equipment_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_final_supply_equipment_level_of_equipment_id ON public.final_supply_equipment USING btree (level_of_equipment_id);


--
-- Name: ix_final_supply_equipment_registration_nbr; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_final_supply_equipment_registration_nbr ON public.final_supply_equipment USING btree (registration_nbr);


--
-- Name: ix_fuel_code_fuel_production_facility_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_fuel_code_fuel_production_facility_id ON public.fuel_code USING btree (fuel_production_facility_id);


--
-- Name: ix_fuel_code_history_fuel_code_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_fuel_code_history_fuel_code_id ON public.fuel_code_history USING btree (fuel_code_id);


--
-- Name: ix_fuel_code_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_fuel_code_organization_id ON public.fuel_code USING btree (organization_id);


--
-- Name: ix_fuel_export_compliance_report_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_fuel_export_compliance_report_id ON public.fuel_export USING btree (compliance_report_id);


--
-- Name: ix_fuel_export_group_uuid; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_fuel_export_group_uuid ON public.fuel_export USING btree (group_uuid);


--
-- Name: ix_fuel_production_facility_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_fuel_production_facility_organization_id ON public.fuel_production_facility USING btree (organization_id);


--
-- Name: ix_fuel_supply_compliance_report_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_fuel_supply_compliance_report_id ON public.fuel_supply USING btree (compliance_report_id);


--
-- Name: ix_fuel_supply_fuel_code_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_fuel_supply_fuel_code_id ON public.fuel_supply USING btree (fuel_code_id);


--
-- Name: ix_fuel_supply_fuel_type_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_fuel_supply_fuel_type_id ON public.fuel_supply USING btree (fuel_type_id);


--
-- Name: ix_fuel_supply_group_uuid; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_fuel_supply_group_uuid ON public.fuel_supply USING btree (group_uuid);


--
-- Name: ix_ia_note_da_agreement_group; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ia_note_da_agreement_group ON public.initiative_agreement_note_designated_action USING btree (initiative_agreement_id, designated_action_group_uuid);


--
-- Name: ix_ia_note_da_designated_action_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_ia_note_da_designated_action_id ON public.initiative_agreement_note_designated_action USING btree (designated_action_id);


--
-- Name: ix_initiative_agreement_change_order_initiative_agreement_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_change_order_initiative_agreement_id ON public.initiative_agreement_change_order USING btree (initiative_agreement_id);


--
-- Name: ix_initiative_agreement_current_status_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_current_status_id ON public.initiative_agreement USING btree (current_status_id);


--
-- Name: ix_initiative_agreement_history_ia_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_history_ia_id ON public.initiative_agreement_history USING btree (initiative_agreement_id);


--
-- Name: ix_initiative_agreement_lifecycle_history_initiative_ag_4c58; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_lifecycle_history_initiative_ag_4c58 ON public.initiative_agreement_lifecycle_history USING btree (initiative_agreement_id);


--
-- Name: ix_initiative_agreement_lifecycle_status_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_lifecycle_status_id ON public.initiative_agreement USING btree (lifecycle_status_id);


--
-- Name: ix_initiative_agreement_note_initiative_agreement_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_note_initiative_agreement_id ON public.initiative_agreement_note USING btree (initiative_agreement_id);


--
-- Name: ix_initiative_agreement_note_pending_change_order_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_note_pending_change_order_id ON public.initiative_agreement_note USING btree (pending_change_order_id);


--
-- Name: ix_initiative_agreement_note_version_change_order_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_note_version_change_order_id ON public.initiative_agreement_note_version USING btree (change_order_id);


--
-- Name: ix_initiative_agreement_note_version_initiative_agreeme_81b7; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_note_version_initiative_agreeme_81b7 ON public.initiative_agreement_note_version USING btree (initiative_agreement_note_id);


--
-- Name: ix_initiative_agreement_record_kind; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_record_kind ON public.initiative_agreement USING btree (record_kind);


--
-- Name: ix_initiative_agreement_to_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_to_organization_id ON public.initiative_agreement USING btree (to_organization_id);


--
-- Name: ix_initiative_agreement_transaction_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_transaction_id ON public.initiative_agreement USING btree (transaction_id);


--
-- Name: ix_initiative_agreement_version_change_order_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_version_change_order_id ON public.initiative_agreement_version USING btree (change_order_id);


--
-- Name: ix_initiative_agreement_version_initiative_agreement_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_initiative_agreement_version_initiative_agreement_id ON public.initiative_agreement_version USING btree (initiative_agreement_id);


--
-- Name: ix_lcjfip_application_application_period_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_lcjfip_application_application_period_id ON public.lcjfip_application USING btree (application_period_id);


--
-- Name: ix_lcjfip_application_history_lcjfip_application_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_lcjfip_application_history_lcjfip_application_id ON public.lcjfip_application_history USING btree (lcjfip_application_id);


--
-- Name: ix_lcjfip_application_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_lcjfip_application_organization_id ON public.lcjfip_application USING btree (organization_id);


--
-- Name: ix_lcjfip_application_status_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_lcjfip_application_status_id ON public.lcjfip_application USING btree (status_id);


--
-- Name: ix_lcjfip_purchase_detail_lcjfip_application_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_lcjfip_purchase_detail_lcjfip_application_id ON public.lcjfip_purchase_detail USING btree (lcjfip_application_id);


--
-- Name: ix_mv_fse_reporting_base_pref_report_filters; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_mv_fse_reporting_base_pref_report_filters ON public.mv_fse_reporting_base_pref USING btree (organization_id, compliance_report_id, is_active, charging_equipment_status);


--
-- Name: ix_mv_fse_reporting_base_pref_report_sort; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_mv_fse_reporting_base_pref_report_sort ON public.mv_fse_reporting_base_pref USING btree (compliance_report_id, site_name, registration_number, charging_equipment_id);


--
-- Name: ix_notification_message_related_user_profile_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_notification_message_related_user_profile_id ON public.notification_message USING btree (related_user_profile_id);


--
-- Name: ix_notional_transfer_compliance_report_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_notional_transfer_compliance_report_id ON public.notional_transfer USING btree (compliance_report_id);


--
-- Name: ix_notional_transfer_group_uuid; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_notional_transfer_group_uuid ON public.notional_transfer USING btree (group_uuid);


--
-- Name: ix_organization_available_role_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_organization_available_role_organization_id ON public.organization_available_role USING btree (organization_id);


--
-- Name: ix_organization_available_role_role_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_organization_available_role_role_id ON public.organization_available_role USING btree (role_id);


--
-- Name: ix_organization_type_association_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_organization_type_association_organization_id ON public.organization_type_association USING btree (organization_id);


--
-- Name: ix_organization_type_association_organization_type_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_organization_type_association_organization_type_id ON public.organization_type_association USING btree (organization_type_id);


--
-- Name: ix_other_uses_compliance_report_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_other_uses_compliance_report_id ON public.other_uses USING btree (compliance_report_id);


--
-- Name: ix_other_uses_group_uuid; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_other_uses_group_uuid ON public.other_uses USING btree (group_uuid);


--
-- Name: ix_pathway_ci_application_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_pathway_ci_application_id ON public.pathway USING btree (ci_application_id);


--
-- Name: ix_pathway_fuel_code_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_pathway_fuel_code_id ON public.pathway USING btree (fuel_code_id);


--
-- Name: ix_pathway_fuel_production_facility_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_pathway_fuel_production_facility_id ON public.pathway USING btree (fuel_production_facility_id);


--
-- Name: ix_pathway_fuel_type_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_pathway_fuel_type_id ON public.pathway USING btree (fuel_type_id);


--
-- Name: ix_penalty_log_internal_comment_internal_comment_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_penalty_log_internal_comment_internal_comment_id ON public.penalty_log_internal_comment USING btree (internal_comment_id);


--
-- Name: ix_penalty_status_history_report_group_version; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_penalty_status_history_report_group_version ON public.compliance_report_penalty_status_history USING btree (compliance_report_group_uuid, version);


--
-- Name: ix_scheduled_tasks_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_scheduled_tasks_id ON public.scheduled_tasks USING btree (id);


--
-- Name: ix_scheduled_tasks_is_enabled; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_scheduled_tasks_is_enabled ON public.scheduled_tasks USING btree (is_enabled);


--
-- Name: ix_scheduled_tasks_name; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX ix_scheduled_tasks_name ON public.scheduled_tasks USING btree (name);


--
-- Name: ix_task_executions_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_task_executions_id ON public.task_executions USING btree (id);


--
-- Name: ix_task_executions_task_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_task_executions_task_id ON public.task_executions USING btree (task_id);


--
-- Name: ix_transaction_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_transaction_organization_id ON public.transaction USING btree (organization_id);


--
-- Name: ix_transfer_comment_transfer_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_transfer_comment_transfer_id ON public.transfer_comment USING btree (transfer_id);


--
-- Name: ix_transfer_current_status_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_transfer_current_status_id ON public.transfer USING btree (current_status_id);


--
-- Name: ix_transfer_from_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_transfer_from_organization_id ON public.transfer USING btree (from_organization_id);


--
-- Name: ix_transfer_from_transaction_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_transfer_from_transaction_id ON public.transfer USING btree (from_transaction_id);


--
-- Name: ix_transfer_history_transfer_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_transfer_history_transfer_id ON public.transfer_history USING btree (transfer_id);


--
-- Name: ix_transfer_to_organization_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_transfer_to_organization_id ON public.transfer USING btree (to_organization_id);


--
-- Name: ix_transfer_to_transaction_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX ix_transfer_to_transaction_id ON public.transfer USING btree (to_transaction_id);


--
-- Name: mv_compliance_report_count_idx; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX mv_compliance_report_count_idx ON public.mv_compliance_report_count USING btree (status);


--
-- Name: mv_credit_ledger_org_date_idx; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX mv_credit_ledger_org_date_idx ON public.mv_credit_ledger USING btree (organization_id, update_date DESC);


--
-- Name: mv_credit_ledger_org_year_idx; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE INDEX mv_credit_ledger_org_year_idx ON public.mv_credit_ledger USING btree (organization_id, compliance_period);


--
-- Name: mv_credit_ledger_tx_org_idx; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX mv_credit_ledger_tx_org_idx ON public.mv_credit_ledger USING btree (transaction_id, transaction_type, organization_id);


--
-- Name: mv_director_review_transaction_count_unique_idx; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX mv_director_review_transaction_count_unique_idx ON public.mv_director_review_transaction_count USING btree (transaction_type);


--
-- Name: mv_fuel_code_count_idx; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX mv_fuel_code_count_idx ON public.mv_fuel_code_count USING btree (status);


--
-- Name: mv_org_compliance_report_count_org_id_idx; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX mv_org_compliance_report_count_org_id_idx ON public.mv_org_compliance_report_count USING btree (organization_id);


--
-- Name: mv_transaction_aggregate_unique_idx; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX mv_transaction_aggregate_unique_idx ON public.mv_transaction_aggregate USING btree (transaction_id, transaction_type);


--
-- Name: mv_transaction_count_unique_idx; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX mv_transaction_count_unique_idx ON public.mv_transaction_count USING btree (transaction_type);


--
-- Name: uq_admin_adjustment_transaction_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX uq_admin_adjustment_transaction_id ON public.admin_adjustment USING btree (transaction_id) WHERE (transaction_id IS NOT NULL);


--
-- Name: uq_da_eoc_information_request_open; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX uq_da_eoc_information_request_open ON public.da_eoc_information_request USING btree (da_eoc_submission_id, evidence_requirement_id) WHERE ((status)::text = 'Requested'::text);


--
-- Name: uq_designated_action_transaction_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX uq_designated_action_transaction_id ON public.designated_action USING btree (transaction_id) WHERE (transaction_id IS NOT NULL);


--
-- Name: uq_document_folder_sibling_name; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX uq_document_folder_sibling_name ON public.document_folder USING btree (parent_type, parent_id, COALESCE(parent_folder_id, 0), lower((name)::text)) WHERE (deleted_date IS NULL);


--
-- Name: uq_initiative_agreement_change_order_one_draft; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX uq_initiative_agreement_change_order_one_draft ON public.initiative_agreement_change_order USING btree (initiative_agreement_id) WHERE ((status)::text = 'Draft'::text);


--
-- Name: uq_initiative_agreement_note_number_active; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX uq_initiative_agreement_note_number_active ON public.initiative_agreement_note USING btree (initiative_agreement_id, note_number) WHERE is_active;


--
-- Name: uq_initiative_agreement_transaction_id; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX uq_initiative_agreement_transaction_id ON public.initiative_agreement USING btree (transaction_id) WHERE (transaction_id IS NOT NULL);


--
-- Name: ux_mv_fse_reporting_base_pref_mv; Type: INDEX; Schema: public; Owner: lcfs
--

CREATE UNIQUE INDEX ux_mv_fse_reporting_base_pref_mv ON public.mv_fse_reporting_base_pref USING btree (compliance_report_id, charging_equipment_id, charging_equipment_version);


--
-- Name: additional_carbon_intensity audit_additional_carbon_intensity_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_additional_carbon_intensity_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.additional_carbon_intensity FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: admin_adjustment_document_association audit_admin_adjustment_document_association_insert_update_delet; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_admin_adjustment_document_association_insert_update_delet AFTER INSERT OR DELETE OR UPDATE ON public.admin_adjustment_document_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: admin_adjustment_history audit_admin_adjustment_history_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_admin_adjustment_history_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.admin_adjustment_history FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: admin_adjustment audit_admin_adjustment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_admin_adjustment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.admin_adjustment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: admin_adjustment_internal_comment audit_admin_adjustment_internal_comment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_admin_adjustment_internal_comment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.admin_adjustment_internal_comment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: admin_adjustment_status audit_admin_adjustment_status_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_admin_adjustment_status_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.admin_adjustment_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: aggregator_issuance audit_aggregator_issuance_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_aggregator_issuance_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.aggregator_issuance FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: allocation_agreement audit_allocation_agreement_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_allocation_agreement_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.allocation_agreement FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: allocation_transaction_type audit_allocation_transaction_type_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_allocation_transaction_type_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.allocation_transaction_type FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: category_carbon_intensity audit_category_carbon_intensity_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_category_carbon_intensity_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.category_carbon_intensity FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: charging_equipment audit_charging_equipment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_charging_equipment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.charging_equipment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: charging_equipment_intended_use_association audit_charging_equipment_intended_use_association_insert_update; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_charging_equipment_intended_use_association_insert_update AFTER INSERT OR DELETE OR UPDATE ON public.charging_equipment_intended_use_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: charging_equipment_intended_user_association audit_charging_equipment_intended_user_association_insert_updat; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_charging_equipment_intended_user_association_insert_updat AFTER INSERT OR DELETE OR UPDATE ON public.charging_equipment_intended_user_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: charging_equipment_snapshot_c7e4d9a1b2f6 audit_charging_equipment_snapshot_c7e4d9a1b2f6_insert_update_de; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_charging_equipment_snapshot_c7e4d9a1b2f6_insert_update_de AFTER INSERT OR DELETE OR UPDATE ON public.charging_equipment_snapshot_c7e4d9a1b2f6 FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: charging_equipment_status audit_charging_equipment_status_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_charging_equipment_status_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.charging_equipment_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: charging_power_output audit_charging_power_output_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_charging_power_output_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.charging_power_output FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: charging_site_document_association audit_charging_site_document_association_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_charging_site_document_association_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.charging_site_document_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: charging_site audit_charging_site_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_charging_site_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.charging_site FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: charging_site_status audit_charging_site_status_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_charging_site_status_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.charging_site_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: ci_application_document_association audit_ci_application_document_association_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_ci_application_document_association_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.ci_application_document_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: ci_application_fuel_code_association audit_ci_application_fuel_code_association_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_ci_application_fuel_code_association_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.ci_application_fuel_code_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: ci_application_history audit_ci_application_history_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_ci_application_history_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.ci_application_history FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: ci_application audit_ci_application_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_ci_application_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.ci_application FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: ci_application_internal_comment audit_ci_application_internal_comment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_ci_application_internal_comment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.ci_application_internal_comment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: ci_application_status audit_ci_application_status_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_ci_application_status_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.ci_application_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: comment_category audit_comment_category_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_comment_category_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.comment_category FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: compliance_period audit_compliance_period_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_compliance_period_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.compliance_period FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: compliance_report_charging_equipment audit_compliance_report_charging_equipment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_compliance_report_charging_equipment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report_charging_equipment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: compliance_report_document_association audit_compliance_report_document_association_insert_update_dele; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_compliance_report_document_association_insert_update_dele AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report_document_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: compliance_report_history audit_compliance_report_history_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_compliance_report_history_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report_history FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: compliance_report audit_compliance_report_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_compliance_report_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: compliance_report_internal_comment audit_compliance_report_internal_comment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_compliance_report_internal_comment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report_internal_comment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: compliance_report_organization_snapshot audit_compliance_report_organization_snapshot_insert_update_del; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_compliance_report_organization_snapshot_insert_update_del AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report_organization_snapshot FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: compliance_report_penalty_status_history audit_compliance_report_penalty_status_history_insert_update_de; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_compliance_report_penalty_status_history_insert_update_de AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report_penalty_status_history FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: compliance_report_status audit_compliance_report_status_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_compliance_report_status_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: compliance_report_summary audit_compliance_report_summary_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_compliance_report_summary_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report_summary FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: credit_market_audit_log audit_credit_market_audit_log_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_credit_market_audit_log_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.credit_market_audit_log FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: da_eoc_information_request_document_association audit_da_eoc_information_request_document_association_insert_up; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_da_eoc_information_request_document_association_insert_up AFTER INSERT OR DELETE OR UPDATE ON public.da_eoc_information_request_document_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: da_eoc_information_request audit_da_eoc_information_request_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_da_eoc_information_request_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.da_eoc_information_request FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: da_eoc_submission_document_association audit_da_eoc_submission_document_association_insert_update_dele; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_da_eoc_submission_document_association_insert_update_dele AFTER INSERT OR DELETE OR UPDATE ON public.da_eoc_submission_document_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: da_eoc_submission_history audit_da_eoc_submission_history_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_da_eoc_submission_history_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.da_eoc_submission_history FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: da_eoc_submission audit_da_eoc_submission_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_da_eoc_submission_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.da_eoc_submission FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: default_carbon_intensity audit_default_carbon_intensity_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_default_carbon_intensity_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.default_carbon_intensity FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: designated_action_document_association audit_designated_action_document_association_insert_update_dele; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_designated_action_document_association_insert_update_dele AFTER INSERT OR DELETE OR UPDATE ON public.designated_action_document_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: designated_action_history audit_designated_action_history_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_designated_action_history_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.designated_action_history FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: designated_action audit_designated_action_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_designated_action_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.designated_action FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: designated_action_internal_comment audit_designated_action_internal_comment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_designated_action_internal_comment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.designated_action_internal_comment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: designated_action_status audit_designated_action_status_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_designated_action_status_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.designated_action_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: designated_action_version audit_designated_action_version_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_designated_action_version_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.designated_action_version FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: document_folder audit_document_folder_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_document_folder_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.document_folder FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: document_folder_item audit_document_folder_item_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_document_folder_item_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.document_folder_item FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: document audit_document_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_document_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.document FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: end_use_type audit_end_use_type_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_end_use_type_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.end_use_type FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: end_user_type audit_end_user_type_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_end_user_type_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.end_user_type FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: energy_density audit_energy_density_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_energy_density_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.energy_density FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: energy_effectiveness_ratio audit_energy_effectiveness_ratio_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_energy_effectiveness_ratio_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.energy_effectiveness_ratio FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: evidence_requirement audit_evidence_requirement_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_evidence_requirement_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.evidence_requirement FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: evidence_requirement_version audit_evidence_requirement_version_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_evidence_requirement_version_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.evidence_requirement_version FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: evidence_submission audit_evidence_submission_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_evidence_submission_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.evidence_submission FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: evidence_submission_status audit_evidence_submission_status_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_evidence_submission_status_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.evidence_submission_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: expected_use_type audit_expected_use_type_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_expected_use_type_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.expected_use_type FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: feedstock_fuel_transport_mode audit_feedstock_fuel_transport_mode_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_feedstock_fuel_transport_mode_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.feedstock_fuel_transport_mode FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: final_supply_equipment audit_final_supply_equipment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_final_supply_equipment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.final_supply_equipment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: final_supply_equipment_reg_number audit_final_supply_equipment_reg_number_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_final_supply_equipment_reg_number_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.final_supply_equipment_reg_number FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: final_supply_intended_use_association audit_final_supply_intended_use_association_insert_update_delet; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_final_supply_intended_use_association_insert_update_delet AFTER INSERT OR DELETE OR UPDATE ON public.final_supply_intended_use_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: final_supply_intended_user_association audit_final_supply_intended_user_association_insert_update_dele; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_final_supply_intended_user_association_insert_update_dele AFTER INSERT OR DELETE OR UPDATE ON public.final_supply_intended_user_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: finished_fuel_transport_mode audit_finished_fuel_transport_mode_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_finished_fuel_transport_mode_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.finished_fuel_transport_mode FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: forms audit_forms_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_forms_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.forms FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: fse_reporting_mv_refresh_state audit_fse_reporting_mv_refresh_state_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_fse_reporting_mv_refresh_state_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.fse_reporting_mv_refresh_state FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: fuel_category audit_fuel_category_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_fuel_category_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.fuel_category FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: fuel_code_history audit_fuel_code_history_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_fuel_code_history_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.fuel_code_history FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: fuel_code audit_fuel_code_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_fuel_code_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.fuel_code FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: fuel_code_prefix audit_fuel_code_prefix_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_fuel_code_prefix_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.fuel_code_prefix FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: fuel_code_status audit_fuel_code_status_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_fuel_code_status_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.fuel_code_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: fuel_export audit_fuel_export_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_fuel_export_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.fuel_export FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: fuel_instance audit_fuel_instance_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_fuel_instance_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.fuel_instance FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: fuel_production_facility_document_association audit_fuel_production_facility_document_association_insert_upda; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_fuel_production_facility_document_association_insert_upda AFTER INSERT OR DELETE OR UPDATE ON public.fuel_production_facility_document_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: fuel_production_facility audit_fuel_production_facility_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_fuel_production_facility_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.fuel_production_facility FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: fuel_supply audit_fuel_supply_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_fuel_supply_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.fuel_supply FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: fuel_type audit_fuel_type_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_fuel_type_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.fuel_type FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: government_notification audit_government_notification_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_government_notification_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.government_notification FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: initiative_agreement_change_order audit_initiative_agreement_change_order_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_initiative_agreement_change_order_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement_change_order FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: initiative_agreement_document_association audit_initiative_agreement_document_association_insert_update_d; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_initiative_agreement_document_association_insert_update_d AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement_document_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: initiative_agreement_history audit_initiative_agreement_history_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_initiative_agreement_history_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement_history FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: initiative_agreement audit_initiative_agreement_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_initiative_agreement_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: initiative_agreement_internal_comment audit_initiative_agreement_internal_comment_insert_update_delet; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_initiative_agreement_internal_comment_insert_update_delet AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement_internal_comment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: initiative_agreement_lifecycle_history audit_initiative_agreement_lifecycle_history_insert_update_dele; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_initiative_agreement_lifecycle_history_insert_update_dele AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement_lifecycle_history FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: initiative_agreement_lifecycle_status audit_initiative_agreement_lifecycle_status_insert_update_delet; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_initiative_agreement_lifecycle_status_insert_update_delet AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement_lifecycle_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: initiative_agreement_note_designated_action audit_initiative_agreement_note_designated_action_insert_update; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_initiative_agreement_note_designated_action_insert_update AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement_note_designated_action FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: initiative_agreement_note audit_initiative_agreement_note_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_initiative_agreement_note_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement_note FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: initiative_agreement_note_version audit_initiative_agreement_note_version_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_initiative_agreement_note_version_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement_note_version FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: initiative_agreement_status audit_initiative_agreement_status_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_initiative_agreement_status_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: initiative_agreement_version audit_initiative_agreement_version_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_initiative_agreement_version_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement_version FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: internal_comment_document_association audit_internal_comment_document_association_insert_update_delet; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_internal_comment_document_association_insert_update_delet AFTER INSERT OR DELETE OR UPDATE ON public.internal_comment_document_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: internal_comment audit_internal_comment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_internal_comment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.internal_comment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_application_car_type audit_lcjfip_application_car_type_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_application_car_type_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_application_car_type FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_application_document_association audit_lcjfip_application_document_association_insert_update_del; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_application_document_association_insert_update_del AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_application_document_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_application_history audit_lcjfip_application_history_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_application_history_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_application_history FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_application audit_lcjfip_application_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_application_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_application FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_application_internal_comment audit_lcjfip_application_internal_comment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_application_internal_comment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_application_internal_comment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_application_period audit_lcjfip_application_period_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_application_period_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_application_period FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_application_status audit_lcjfip_application_status_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_application_status_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_application_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_car_type audit_lcjfip_car_type_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_car_type_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_car_type FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_certificate_type audit_lcjfip_certificate_type_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_certificate_type_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_certificate_type FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_feedstock_source audit_lcjfip_feedstock_source_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_feedstock_source_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_feedstock_source FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_incentive_option audit_lcjfip_incentive_option_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_incentive_option_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_incentive_option FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_incentive_rate audit_lcjfip_incentive_rate_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_incentive_rate_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_incentive_rate FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_purchase_detail_feedstock audit_lcjfip_purchase_detail_feedstock_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_purchase_detail_feedstock_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_purchase_detail_feedstock FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: lcjfip_purchase_detail audit_lcjfip_purchase_detail_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_lcjfip_purchase_detail_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.lcjfip_purchase_detail FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: level_of_equipment audit_level_of_equipment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_level_of_equipment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.level_of_equipment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: location audit_location_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_location_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.location FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: login_bg_image audit_login_bg_image_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_login_bg_image_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.login_bg_image FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: notification_channel audit_notification_channel_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_notification_channel_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.notification_channel FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: notification_channel_subscription audit_notification_channel_subscription_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_notification_channel_subscription_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.notification_channel_subscription FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: notification_message audit_notification_message_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_notification_message_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.notification_message FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: notification_type audit_notification_type_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_notification_type_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.notification_type FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: notional_transfer audit_notional_transfer_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_notional_transfer_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.notional_transfer FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: organization_address audit_organization_address_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_organization_address_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.organization_address FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: organization_attorney_address audit_organization_attorney_address_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_organization_attorney_address_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.organization_attorney_address FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: organization_available_role audit_organization_available_role_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_organization_available_role_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.organization_available_role FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: organization_company_overview_backup audit_organization_company_overview_backup_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_organization_company_overview_backup_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.organization_company_overview_backup FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: organization_early_issuance_by_year audit_organization_early_issuance_by_year_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_organization_early_issuance_by_year_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.organization_early_issuance_by_year FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: organization audit_organization_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_organization_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.organization FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: organization_internal_comment audit_organization_internal_comment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_organization_internal_comment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.organization_internal_comment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: organization_link_keys audit_organization_link_keys_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_organization_link_keys_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.organization_link_keys FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: organization_status audit_organization_status_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_organization_status_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.organization_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: organization_type_association audit_organization_type_association_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_organization_type_association_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.organization_type_association FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: organization_type audit_organization_type_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_organization_type_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.organization_type FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: other_uses audit_other_uses_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_other_uses_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.other_uses FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: pathway_application_type audit_pathway_application_type_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_pathway_application_type_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.pathway_application_type FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: pathway_feedstock_transport_mode audit_pathway_feedstock_transport_mode_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_pathway_feedstock_transport_mode_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.pathway_feedstock_transport_mode FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: pathway_finished_fuel_transport_mode audit_pathway_finished_fuel_transport_mode_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_pathway_finished_fuel_transport_mode_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.pathway_finished_fuel_transport_mode FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: pathway_fuel_code_type audit_pathway_fuel_code_type_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_pathway_fuel_code_type_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.pathway_fuel_code_type FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: pathway audit_pathway_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_pathway_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.pathway FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: penalty_log audit_penalty_log_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_penalty_log_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.penalty_log FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: penalty_log_internal_comment audit_penalty_log_internal_comment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_penalty_log_internal_comment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.penalty_log_internal_comment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: provision_of_the_act audit_provision_of_the_act_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_provision_of_the_act_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.provision_of_the_act FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: release_note_override audit_release_note_override_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_release_note_override_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.release_note_override FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: report_opening audit_report_opening_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_report_opening_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.report_opening FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: role audit_role_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_role_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.role FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: scheduled_tasks audit_scheduled_tasks_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_scheduled_tasks_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.scheduled_tasks FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: target_carbon_intensity audit_target_carbon_intensity_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_target_carbon_intensity_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.target_carbon_intensity FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: task_executions audit_task_executions_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_task_executions_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.task_executions FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: transaction audit_transaction_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_transaction_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.transaction FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: transfer_category audit_transfer_category_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_transfer_category_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.transfer_category FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: transfer_comment audit_transfer_comment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_transfer_comment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.transfer_comment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: transfer_history audit_transfer_history_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_transfer_history_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.transfer_history FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: transfer audit_transfer_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_transfer_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.transfer FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: transfer_internal_comment audit_transfer_internal_comment_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_transfer_internal_comment_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.transfer_internal_comment FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: transfer_status audit_transfer_status_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_transfer_status_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.transfer_status FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: transport_mode audit_transport_mode_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_transport_mode_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.transport_mode FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: unit_of_measure audit_unit_of_measure_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_unit_of_measure_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.unit_of_measure FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: user_login_history audit_user_login_history_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_user_login_history_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.user_login_history FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: user_profile audit_user_profile_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_user_profile_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.user_profile FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: user_role audit_user_role_insert_update_delete; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER audit_user_role_insert_update_delete AFTER INSERT OR DELETE OR UPDATE ON public.user_role FOR EACH ROW EXECUTE FUNCTION public.audit_trigger_func();


--
-- Name: charging_equipment refresh_fse_reporting_mvs_after_ce; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_fse_reporting_mvs_after_ce AFTER INSERT OR DELETE OR UPDATE ON public.charging_equipment FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_fse_reporting_base_views();


--
-- Name: charging_equipment_intended_use_association refresh_fse_reporting_mvs_after_ceiu; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_fse_reporting_mvs_after_ceiu AFTER INSERT OR DELETE OR UPDATE ON public.charging_equipment_intended_use_association FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_fse_reporting_base_views();


--
-- Name: charging_equipment_intended_user_association refresh_fse_reporting_mvs_after_ceuser; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_fse_reporting_mvs_after_ceuser AFTER INSERT OR DELETE OR UPDATE ON public.charging_equipment_intended_user_association FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_fse_reporting_base_views();


--
-- Name: compliance_report refresh_fse_reporting_mvs_after_cr; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_fse_reporting_mvs_after_cr AFTER INSERT OR DELETE OR UPDATE OF organization_id, compliance_report_group_uuid ON public.compliance_report FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_fse_reporting_base_views();


--
-- Name: compliance_report_charging_equipment refresh_fse_reporting_mvs_after_crce; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_fse_reporting_mvs_after_crce AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report_charging_equipment FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_fse_reporting_base_views();


--
-- Name: charging_site refresh_fse_reporting_mvs_after_cs; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_fse_reporting_mvs_after_cs AFTER INSERT OR DELETE OR UPDATE ON public.charging_site FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_fse_reporting_base_views();


--
-- Name: compliance_report refresh_mv_compliance_report_count_after_change; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_mv_compliance_report_count_after_change AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_mv_compliance_report_count();


--
-- Name: admin_adjustment refresh_mv_director_review_transaction_count_after_aa; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_mv_director_review_transaction_count_after_aa AFTER INSERT OR DELETE OR UPDATE ON public.admin_adjustment FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_mv_director_review_transaction_count();


--
-- Name: compliance_report refresh_mv_director_review_transaction_count_after_cr; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_mv_director_review_transaction_count_after_cr AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_mv_director_review_transaction_count();


--
-- Name: fuel_code refresh_mv_director_review_transaction_count_after_fc; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_mv_director_review_transaction_count_after_fc AFTER INSERT OR DELETE OR UPDATE ON public.fuel_code FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_mv_director_review_transaction_count();


--
-- Name: initiative_agreement refresh_mv_director_review_transaction_count_after_ia; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_mv_director_review_transaction_count_after_ia AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_mv_director_review_transaction_count();


--
-- Name: transfer refresh_mv_director_review_transaction_count_after_transfer; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_mv_director_review_transaction_count_after_transfer AFTER INSERT OR DELETE OR UPDATE ON public.transfer FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_mv_director_review_transaction_count();


--
-- Name: fuel_code refresh_mv_fuel_code_count_after_change; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_mv_fuel_code_count_after_change AFTER INSERT OR DELETE OR UPDATE ON public.fuel_code FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_mv_fuel_code_count();


--
-- Name: compliance_report refresh_mv_org_compliance_report_count_after_compliance_report; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_mv_org_compliance_report_count_after_compliance_report AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_mv_org_compliance_report_count();


--
-- Name: admin_adjustment refresh_mv_transaction_count_after_admin_adjustment; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_mv_transaction_count_after_admin_adjustment AFTER INSERT OR DELETE OR UPDATE ON public.admin_adjustment FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_mv_transaction_count();


--
-- Name: initiative_agreement refresh_mv_transaction_count_after_initiative_agreement; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_mv_transaction_count_after_initiative_agreement AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_mv_transaction_count();


--
-- Name: transfer refresh_mv_transaction_count_after_transfer; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_mv_transaction_count_after_transfer AFTER INSERT OR DELETE OR UPDATE ON public.transfer FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_mv_transaction_count();


--
-- Name: admin_adjustment refresh_transaction_view_after_admin_adjustment; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_transaction_view_after_admin_adjustment AFTER INSERT OR DELETE OR UPDATE ON public.admin_adjustment FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_transaction_aggregate();


--
-- Name: admin_adjustment_history refresh_transaction_view_after_admin_adjustment_history; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_transaction_view_after_admin_adjustment_history AFTER INSERT OR DELETE OR UPDATE ON public.admin_adjustment_history FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_transaction_aggregate();


--
-- Name: aggregator_issuance refresh_transaction_view_after_aggregator_issuance; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_transaction_view_after_aggregator_issuance AFTER INSERT OR DELETE OR UPDATE ON public.aggregator_issuance FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_transaction_aggregate();


--
-- Name: compliance_report refresh_transaction_view_after_compliance_report; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_transaction_view_after_compliance_report AFTER INSERT OR DELETE OR UPDATE ON public.compliance_report FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_transaction_aggregate();


--
-- Name: initiative_agreement refresh_transaction_view_after_initiative_agreement; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_transaction_view_after_initiative_agreement AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_transaction_aggregate();


--
-- Name: initiative_agreement_history refresh_transaction_view_after_initiative_agreement_history; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_transaction_view_after_initiative_agreement_history AFTER INSERT OR DELETE OR UPDATE ON public.initiative_agreement_history FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_transaction_aggregate();


--
-- Name: transaction refresh_transaction_view_after_transaction; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_transaction_view_after_transaction AFTER INSERT OR DELETE OR UPDATE ON public.transaction FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_transaction_aggregate();


--
-- Name: transfer refresh_transaction_view_after_transfer; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_transaction_view_after_transfer AFTER INSERT OR DELETE OR UPDATE ON public.transfer FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_transaction_aggregate();


--
-- Name: transfer_comment refresh_transaction_view_after_transfer_comment; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_transaction_view_after_transfer_comment AFTER INSERT OR DELETE OR UPDATE ON public.transfer_comment FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_transaction_aggregate();


--
-- Name: transfer_history refresh_transaction_view_after_transfer_history; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER refresh_transaction_view_after_transfer_history AFTER INSERT OR DELETE OR UPDATE ON public.transfer_history FOR EACH STATEMENT EXECUTE FUNCTION public.refresh_transaction_aggregate();


--
-- Name: transfer update_count_transfers_in_progress_trigger; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER update_count_transfers_in_progress_trigger AFTER INSERT OR DELETE OR UPDATE ON public.transfer FOR EACH ROW EXECUTE FUNCTION public.update_count_transfers_in_progress();


--
-- Name: transaction update_organization_balance_trigger; Type: TRIGGER; Schema: public; Owner: lcfs
--

CREATE TRIGGER update_organization_balance_trigger AFTER INSERT OR DELETE OR UPDATE ON public.transaction FOR EACH ROW EXECUTE FUNCTION public.update_organization_balance();


--
-- Name: additional_carbon_intensity fk_additional_carbon_intensity_end_use_type_id_end_use_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.additional_carbon_intensity
    ADD CONSTRAINT fk_additional_carbon_intensity_end_use_type_id_end_use_type FOREIGN KEY (end_use_type_id) REFERENCES public.end_use_type(end_use_type_id);


--
-- Name: additional_carbon_intensity fk_additional_carbon_intensity_fuel_type_id_fuel_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.additional_carbon_intensity
    ADD CONSTRAINT fk_additional_carbon_intensity_fuel_type_id_fuel_type FOREIGN KEY (fuel_type_id) REFERENCES public.fuel_type(fuel_type_id);


--
-- Name: additional_carbon_intensity fk_additional_carbon_intensity_uom_id_unit_of_measure; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.additional_carbon_intensity
    ADD CONSTRAINT fk_additional_carbon_intensity_uom_id_unit_of_measure FOREIGN KEY (uom_id) REFERENCES public.unit_of_measure(uom_id);


--
-- Name: additional_carbon_intensity fk_additional_ci_compliance_period; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.additional_carbon_intensity
    ADD CONSTRAINT fk_additional_ci_compliance_period FOREIGN KEY (compliance_period_id) REFERENCES public.compliance_period(compliance_period_id);


--
-- Name: admin_adjustment fk_admin_adjustment_current_status_id_admin_adjustment_status; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment
    ADD CONSTRAINT fk_admin_adjustment_current_status_id_admin_adjustment_status FOREIGN KEY (current_status_id) REFERENCES public.admin_adjustment_status(admin_adjustment_status_id);


--
-- Name: admin_adjustment_document_association fk_admin_adjustment_document_association_admin_adjustme_5886; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_document_association
    ADD CONSTRAINT fk_admin_adjustment_document_association_admin_adjustme_5886 FOREIGN KEY (admin_adjustment_id) REFERENCES public.admin_adjustment(admin_adjustment_id) ON DELETE CASCADE;


--
-- Name: admin_adjustment_document_association fk_admin_adjustment_document_association_document_id_document; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_document_association
    ADD CONSTRAINT fk_admin_adjustment_document_association_document_id_document FOREIGN KEY (document_id) REFERENCES public.document(document_id);


--
-- Name: admin_adjustment_history fk_admin_adjustment_history_admin_adjustment_id_admin_a_794b; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_history
    ADD CONSTRAINT fk_admin_adjustment_history_admin_adjustment_id_admin_a_794b FOREIGN KEY (admin_adjustment_id) REFERENCES public.admin_adjustment(admin_adjustment_id);


--
-- Name: admin_adjustment_history fk_admin_adjustment_history_admin_adjustment_status_id__ce6e; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_history
    ADD CONSTRAINT fk_admin_adjustment_history_admin_adjustment_status_id__ce6e FOREIGN KEY (admin_adjustment_status_id) REFERENCES public.admin_adjustment_status(admin_adjustment_status_id);


--
-- Name: admin_adjustment_history fk_admin_adjustment_history_user_profile_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_history
    ADD CONSTRAINT fk_admin_adjustment_history_user_profile_id_user_profile FOREIGN KEY (user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: admin_adjustment_internal_comment fk_admin_adjustment_internal_comment_admin_adjustment_i_9791; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_internal_comment
    ADD CONSTRAINT fk_admin_adjustment_internal_comment_admin_adjustment_i_9791 FOREIGN KEY (admin_adjustment_id) REFERENCES public.admin_adjustment(admin_adjustment_id);


--
-- Name: admin_adjustment_internal_comment fk_admin_adjustment_internal_comment_internal_comment_i_a887; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment_internal_comment
    ADD CONSTRAINT fk_admin_adjustment_internal_comment_internal_comment_i_a887 FOREIGN KEY (internal_comment_id) REFERENCES public.internal_comment(internal_comment_id);


--
-- Name: admin_adjustment fk_admin_adjustment_to_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment
    ADD CONSTRAINT fk_admin_adjustment_to_organization_id_organization FOREIGN KEY (to_organization_id) REFERENCES public.organization(organization_id);


--
-- Name: admin_adjustment fk_admin_adjustment_transaction_id_transaction; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.admin_adjustment
    ADD CONSTRAINT fk_admin_adjustment_transaction_id_transaction FOREIGN KEY (transaction_id) REFERENCES public.transaction(transaction_id);


--
-- Name: aggregator_issuance fk_aggregator_issuance_to_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.aggregator_issuance
    ADD CONSTRAINT fk_aggregator_issuance_to_organization_id_organization FOREIGN KEY (to_organization_id) REFERENCES public.organization(organization_id);


--
-- Name: aggregator_issuance fk_aggregator_issuance_transaction_id_transaction; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.aggregator_issuance
    ADD CONSTRAINT fk_aggregator_issuance_transaction_id_transaction FOREIGN KEY (transaction_id) REFERENCES public.transaction(transaction_id);


--
-- Name: allocation_agreement fk_allocation_agreement_allocation_transaction_type_id__0c98; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.allocation_agreement
    ADD CONSTRAINT fk_allocation_agreement_allocation_transaction_type_id__0c98 FOREIGN KEY (allocation_transaction_type_id) REFERENCES public.allocation_transaction_type(allocation_transaction_type_id);


--
-- Name: allocation_agreement fk_allocation_agreement_compliance_report_id_compliance_report; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.allocation_agreement
    ADD CONSTRAINT fk_allocation_agreement_compliance_report_id_compliance_report FOREIGN KEY (compliance_report_id) REFERENCES public.compliance_report(compliance_report_id);


--
-- Name: allocation_agreement fk_allocation_agreement_fuel_category_id_fuel_category; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.allocation_agreement
    ADD CONSTRAINT fk_allocation_agreement_fuel_category_id_fuel_category FOREIGN KEY (fuel_category_id) REFERENCES public.fuel_category(fuel_category_id);


--
-- Name: allocation_agreement fk_allocation_agreement_fuel_code_id_fuel_code; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.allocation_agreement
    ADD CONSTRAINT fk_allocation_agreement_fuel_code_id_fuel_code FOREIGN KEY (fuel_code_id) REFERENCES public.fuel_code(fuel_code_id);


--
-- Name: allocation_agreement fk_allocation_agreement_fuel_type_id_fuel_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.allocation_agreement
    ADD CONSTRAINT fk_allocation_agreement_fuel_type_id_fuel_type FOREIGN KEY (fuel_type_id) REFERENCES public.fuel_type(fuel_type_id);


--
-- Name: allocation_agreement fk_allocation_agreement_provision_of_the_act_id_provisi_e302; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.allocation_agreement
    ADD CONSTRAINT fk_allocation_agreement_provision_of_the_act_id_provisi_e302 FOREIGN KEY (provision_of_the_act_id) REFERENCES public.provision_of_the_act(provision_of_the_act_id);


--
-- Name: category_carbon_intensity fk_category_carbon_intensity_compliance_period_id_compl_00d9; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.category_carbon_intensity
    ADD CONSTRAINT fk_category_carbon_intensity_compliance_period_id_compl_00d9 FOREIGN KEY (compliance_period_id) REFERENCES public.compliance_period(compliance_period_id);


--
-- Name: category_carbon_intensity fk_category_carbon_intensity_fuel_category_id_fuel_category; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.category_carbon_intensity
    ADD CONSTRAINT fk_category_carbon_intensity_fuel_category_id_fuel_category FOREIGN KEY (fuel_category_id) REFERENCES public.fuel_category(fuel_category_id);


--
-- Name: charging_equipment fk_charging_equipment_charging_site_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment
    ADD CONSTRAINT fk_charging_equipment_charging_site_id FOREIGN KEY (charging_site_id) REFERENCES public.charging_site(charging_site_id);


--
-- Name: charging_equipment_intended_use_association fk_charging_equipment_intended_use_charging_equipment_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment_intended_use_association
    ADD CONSTRAINT fk_charging_equipment_intended_use_charging_equipment_id FOREIGN KEY (charging_equipment_id) REFERENCES public.charging_equipment(charging_equipment_id) ON DELETE CASCADE;


--
-- Name: charging_equipment_intended_use_association fk_charging_equipment_intended_use_end_use_type_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment_intended_use_association
    ADD CONSTRAINT fk_charging_equipment_intended_use_end_use_type_id FOREIGN KEY (end_use_type_id) REFERENCES public.end_use_type(end_use_type_id);


--
-- Name: charging_equipment_intended_user_association fk_charging_equipment_intended_user_association_chargin_6f35; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment_intended_user_association
    ADD CONSTRAINT fk_charging_equipment_intended_user_association_chargin_6f35 FOREIGN KEY (charging_equipment_id) REFERENCES public.charging_equipment(charging_equipment_id) ON DELETE CASCADE;


--
-- Name: charging_equipment_intended_user_association fk_charging_equipment_intended_user_association_end_use_9336; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment_intended_user_association
    ADD CONSTRAINT fk_charging_equipment_intended_user_association_end_use_9336 FOREIGN KEY (end_user_type_id) REFERENCES public.end_user_type(end_user_type_id) ON DELETE CASCADE;


--
-- Name: charging_equipment fk_charging_equipment_level_of_equipment_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment
    ADD CONSTRAINT fk_charging_equipment_level_of_equipment_id FOREIGN KEY (level_of_equipment_id) REFERENCES public.level_of_equipment(level_of_equipment_id);


--
-- Name: charging_equipment fk_charging_equipment_status_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_equipment
    ADD CONSTRAINT fk_charging_equipment_status_id FOREIGN KEY (status_id) REFERENCES public.charging_equipment_status(charging_equipment_status_id);


--
-- Name: charging_power_output fk_charging_power_output_end_use_type_id_end_use_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_power_output
    ADD CONSTRAINT fk_charging_power_output_end_use_type_id_end_use_type FOREIGN KEY (end_use_type_id) REFERENCES public.end_use_type(end_use_type_id);


--
-- Name: charging_power_output fk_charging_power_output_end_user_type_id_end_user_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_power_output
    ADD CONSTRAINT fk_charging_power_output_end_user_type_id_end_user_type FOREIGN KEY (end_user_type_id) REFERENCES public.end_user_type(end_user_type_id);


--
-- Name: charging_site fk_charging_site_allocating_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site
    ADD CONSTRAINT fk_charging_site_allocating_organization_id_organization FOREIGN KEY (allocating_organization_id) REFERENCES public.organization(organization_id);


--
-- Name: charging_site_document_association fk_charging_site_document_document_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site_document_association
    ADD CONSTRAINT fk_charging_site_document_document_id FOREIGN KEY (document_id) REFERENCES public.document(document_id) ON DELETE CASCADE;


--
-- Name: charging_site_document_association fk_charging_site_document_site_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site_document_association
    ADD CONSTRAINT fk_charging_site_document_site_id FOREIGN KEY (charging_site_id) REFERENCES public.charging_site(charging_site_id) ON DELETE CASCADE;


--
-- Name: charging_site fk_charging_site_organization_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site
    ADD CONSTRAINT fk_charging_site_organization_id FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: charging_site fk_charging_site_status_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_site
    ADD CONSTRAINT fk_charging_site_status_id FOREIGN KEY (status_id) REFERENCES public.charging_site_status(charging_site_status_id);


--
-- Name: ci_application_document_association fk_ci_app_doc_assoc_ci_application_id_ci_application; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_document_association
    ADD CONSTRAINT fk_ci_app_doc_assoc_ci_application_id_ci_application FOREIGN KEY (ci_application_id) REFERENCES public.ci_application(ci_application_id);


--
-- Name: ci_application fk_ci_application_approval_user_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application
    ADD CONSTRAINT fk_ci_application_approval_user_id_user_profile FOREIGN KEY (approval_user_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: ci_application fk_ci_application_assigned_analyst_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application
    ADD CONSTRAINT fk_ci_application_assigned_analyst_id_user_profile FOREIGN KEY (assigned_analyst_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: ci_application_document_association fk_ci_application_document_association_document_id_document; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_document_association
    ADD CONSTRAINT fk_ci_application_document_association_document_id_document FOREIGN KEY (document_id) REFERENCES public.document(document_id);


--
-- Name: ci_application_fuel_code_association fk_ci_application_fuel_code_association_ci_application__ce8a; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_fuel_code_association
    ADD CONSTRAINT fk_ci_application_fuel_code_association_ci_application__ce8a FOREIGN KEY (ci_application_id) REFERENCES public.ci_application(ci_application_id) ON DELETE CASCADE;


--
-- Name: ci_application_fuel_code_association fk_ci_application_fuel_code_association_fuel_code_id_fuel_code; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_fuel_code_association
    ADD CONSTRAINT fk_ci_application_fuel_code_association_fuel_code_id_fuel_code FOREIGN KEY (fuel_code_id) REFERENCES public.fuel_code(fuel_code_id) ON DELETE CASCADE;


--
-- Name: ci_application_fuel_code_association fk_ci_application_fuel_code_association_pathway_id_pathway; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_fuel_code_association
    ADD CONSTRAINT fk_ci_application_fuel_code_association_pathway_id_pathway FOREIGN KEY (pathway_id) REFERENCES public.pathway(pathway_id) ON DELETE SET NULL;


--
-- Name: ci_application fk_ci_application_fuel_production_facility_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application
    ADD CONSTRAINT fk_ci_application_fuel_production_facility_id FOREIGN KEY (fuel_production_facility_id) REFERENCES public.fuel_production_facility(fuel_production_facility_id) ON DELETE SET NULL;


--
-- Name: ci_application_history fk_ci_application_history_ci_application_id_ci_application; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_history
    ADD CONSTRAINT fk_ci_application_history_ci_application_id_ci_application FOREIGN KEY (ci_application_id) REFERENCES public.ci_application(ci_application_id);


--
-- Name: ci_application_history fk_ci_application_history_status_id_ci_application_status; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_history
    ADD CONSTRAINT fk_ci_application_history_status_id_ci_application_status FOREIGN KEY (status_id) REFERENCES public.ci_application_status(ci_application_status_id);


--
-- Name: ci_application_internal_comment fk_ci_application_internal_comment_ci_application_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_internal_comment
    ADD CONSTRAINT fk_ci_application_internal_comment_ci_application_id FOREIGN KEY (ci_application_id) REFERENCES public.ci_application(ci_application_id) ON DELETE CASCADE;


--
-- Name: ci_application_internal_comment fk_ci_application_internal_comment_internal_comment_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application_internal_comment
    ADD CONSTRAINT fk_ci_application_internal_comment_internal_comment_id FOREIGN KEY (internal_comment_id) REFERENCES public.internal_comment(internal_comment_id) ON DELETE CASCADE;


--
-- Name: ci_application fk_ci_application_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application
    ADD CONSTRAINT fk_ci_application_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: ci_application fk_ci_application_recommendation_user_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application
    ADD CONSTRAINT fk_ci_application_recommendation_user_id_user_profile FOREIGN KEY (recommendation_user_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: ci_application fk_ci_application_status_id_ci_application_status; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application
    ADD CONSTRAINT fk_ci_application_status_id_ci_application_status FOREIGN KEY (status_id) REFERENCES public.ci_application_status(ci_application_status_id);


--
-- Name: ci_application fk_ci_application_verification_1_user_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application
    ADD CONSTRAINT fk_ci_application_verification_1_user_id_user_profile FOREIGN KEY (verification_1_user_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: ci_application fk_ci_application_verification_2_user_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.ci_application
    ADD CONSTRAINT fk_ci_application_verification_2_user_id_user_profile FOREIGN KEY (verification_2_user_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: compliance_report fk_compliance_report_assigned_analyst_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report
    ADD CONSTRAINT fk_compliance_report_assigned_analyst_id_user_profile FOREIGN KEY (assigned_analyst_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: compliance_report_charging_equipment fk_compliance_report_charging_equipment_charging_equipm_79c6; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_charging_equipment
    ADD CONSTRAINT fk_compliance_report_charging_equipment_charging_equipm_79c6 FOREIGN KEY (charging_equipment_id) REFERENCES public.charging_equipment(charging_equipment_id) ON DELETE CASCADE;


--
-- Name: compliance_report_charging_equipment fk_compliance_report_charging_equipment_compliance_repo_0a5f; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_charging_equipment
    ADD CONSTRAINT fk_compliance_report_charging_equipment_compliance_repo_0a5f FOREIGN KEY (compliance_report_id) REFERENCES public.compliance_report(compliance_report_id) ON DELETE CASCADE;


--
-- Name: compliance_report_charging_equipment fk_compliance_report_charging_equipment_organization_id_bd66; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_charging_equipment
    ADD CONSTRAINT fk_compliance_report_charging_equipment_organization_id_bd66 FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: compliance_report fk_compliance_report_compliance_period_id_compliance_period; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report
    ADD CONSTRAINT fk_compliance_report_compliance_period_id_compliance_period FOREIGN KEY (compliance_period_id) REFERENCES public.compliance_period(compliance_period_id);


--
-- Name: compliance_report fk_compliance_report_current_status_id_compliance_report_status; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report
    ADD CONSTRAINT fk_compliance_report_current_status_id_compliance_report_status FOREIGN KEY (current_status_id) REFERENCES public.compliance_report_status(compliance_report_status_id);


--
-- Name: compliance_report_document_association fk_compliance_report_document_association_compliance_re_25af; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_document_association
    ADD CONSTRAINT fk_compliance_report_document_association_compliance_re_25af FOREIGN KEY (compliance_report_id) REFERENCES public.compliance_report(compliance_report_id) ON DELETE CASCADE;


--
-- Name: compliance_report_document_association fk_compliance_report_document_association_document_id_document; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_document_association
    ADD CONSTRAINT fk_compliance_report_document_association_document_id_document FOREIGN KEY (document_id) REFERENCES public.document(document_id);


--
-- Name: compliance_report_history fk_compliance_report_history_compliance_report_id_compl_9317; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_history
    ADD CONSTRAINT fk_compliance_report_history_compliance_report_id_compl_9317 FOREIGN KEY (compliance_report_id) REFERENCES public.compliance_report(compliance_report_id);


--
-- Name: compliance_report_history fk_compliance_report_history_status_id_compliance_report_status; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_history
    ADD CONSTRAINT fk_compliance_report_history_status_id_compliance_report_status FOREIGN KEY (status_id) REFERENCES public.compliance_report_status(compliance_report_status_id);


--
-- Name: compliance_report_history fk_compliance_report_history_user_profile_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_history
    ADD CONSTRAINT fk_compliance_report_history_user_profile_id_user_profile FOREIGN KEY (user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: compliance_report_internal_comment fk_compliance_report_internal_comment_compliance_report_e533; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_internal_comment
    ADD CONSTRAINT fk_compliance_report_internal_comment_compliance_report_e533 FOREIGN KEY (compliance_report_id) REFERENCES public.compliance_report(compliance_report_id);


--
-- Name: compliance_report_internal_comment fk_compliance_report_internal_comment_internal_comment__f894; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_internal_comment
    ADD CONSTRAINT fk_compliance_report_internal_comment_internal_comment__f894 FOREIGN KEY (internal_comment_id) REFERENCES public.internal_comment(internal_comment_id);


--
-- Name: compliance_report fk_compliance_report_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report
    ADD CONSTRAINT fk_compliance_report_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: compliance_report_organization_snapshot fk_compliance_report_organization_snapshot_compliance_r_c9ef; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_organization_snapshot
    ADD CONSTRAINT fk_compliance_report_organization_snapshot_compliance_r_c9ef FOREIGN KEY (compliance_report_id) REFERENCES public.compliance_report(compliance_report_id);


--
-- Name: compliance_report_penalty_status_history fk_compliance_report_penalty_status_history_summary_id__1c20; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_penalty_status_history
    ADD CONSTRAINT fk_compliance_report_penalty_status_history_summary_id__1c20 FOREIGN KEY (summary_id) REFERENCES public.compliance_report_summary(summary_id) ON DELETE CASCADE;


--
-- Name: compliance_report_penalty_status_history fk_compliance_report_penalty_status_history_user_profil_e3c8; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_penalty_status_history
    ADD CONSTRAINT fk_compliance_report_penalty_status_history_user_profil_e3c8 FOREIGN KEY (user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: compliance_report_summary fk_compliance_report_summary_compliance_report_id_compl_13bd; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_summary
    ADD CONSTRAINT fk_compliance_report_summary_compliance_report_id_compl_13bd FOREIGN KEY (compliance_report_id) REFERENCES public.compliance_report(compliance_report_id);


--
-- Name: compliance_report_summary fk_compliance_report_summary_penalty_override_user_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report_summary
    ADD CONSTRAINT fk_compliance_report_summary_penalty_override_user_user_profile FOREIGN KEY (penalty_override_user) REFERENCES public.user_profile(user_profile_id);


--
-- Name: compliance_report fk_compliance_report_transaction_id_transaction; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.compliance_report
    ADD CONSTRAINT fk_compliance_report_transaction_id_transaction FOREIGN KEY (transaction_id) REFERENCES public.transaction(transaction_id);


--
-- Name: charging_power_output fk_cpo_level_of_equipment_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.charging_power_output
    ADD CONSTRAINT fk_cpo_level_of_equipment_id FOREIGN KEY (level_of_equipment_id) REFERENCES public.level_of_equipment(level_of_equipment_id);


--
-- Name: credit_market_audit_log fk_credit_market_audit_log_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.credit_market_audit_log
    ADD CONSTRAINT fk_credit_market_audit_log_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: da_eoc_information_request fk_da_eoc_information_request_da_eoc_submission_id_da_e_7ce0; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_information_request
    ADD CONSTRAINT fk_da_eoc_information_request_da_eoc_submission_id_da_e_7ce0 FOREIGN KEY (da_eoc_submission_id) REFERENCES public.da_eoc_submission(da_eoc_submission_id);


--
-- Name: da_eoc_information_request_document_association fk_da_eoc_information_request_document_association_da_e_1204; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_information_request_document_association
    ADD CONSTRAINT fk_da_eoc_information_request_document_association_da_e_1204 FOREIGN KEY (da_eoc_information_request_id) REFERENCES public.da_eoc_information_request(da_eoc_information_request_id) ON DELETE CASCADE;


--
-- Name: da_eoc_information_request_document_association fk_da_eoc_information_request_document_association_docu_ddce; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_information_request_document_association
    ADD CONSTRAINT fk_da_eoc_information_request_document_association_docu_ddce FOREIGN KEY (document_id) REFERENCES public.document(document_id) ON DELETE CASCADE;


--
-- Name: da_eoc_information_request fk_da_eoc_information_request_evidence_requirement_id_e_043f; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_information_request
    ADD CONSTRAINT fk_da_eoc_information_request_evidence_requirement_id_e_043f FOREIGN KEY (evidence_requirement_id) REFERENCES public.evidence_requirement(evidence_requirement_id);


--
-- Name: da_eoc_information_request fk_da_eoc_information_request_requested_by_user_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_information_request
    ADD CONSTRAINT fk_da_eoc_information_request_requested_by_user_id_user_profile FOREIGN KEY (requested_by_user_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: da_eoc_information_request fk_da_eoc_information_request_submitted_by_user_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_information_request
    ADD CONSTRAINT fk_da_eoc_information_request_submitted_by_user_id_user_profile FOREIGN KEY (submitted_by_user_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: da_eoc_submission fk_da_eoc_submission_designated_action_id_designated_action; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_submission
    ADD CONSTRAINT fk_da_eoc_submission_designated_action_id_designated_action FOREIGN KEY (designated_action_id) REFERENCES public.designated_action(designated_action_id);


--
-- Name: da_eoc_submission_document_association fk_da_eoc_submission_document_association_da_eoc_submis_34cf; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_submission_document_association
    ADD CONSTRAINT fk_da_eoc_submission_document_association_da_eoc_submis_34cf FOREIGN KEY (da_eoc_submission_id) REFERENCES public.da_eoc_submission(da_eoc_submission_id) ON DELETE CASCADE;


--
-- Name: da_eoc_submission_document_association fk_da_eoc_submission_document_association_document_id_document; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_submission_document_association
    ADD CONSTRAINT fk_da_eoc_submission_document_association_document_id_document FOREIGN KEY (document_id) REFERENCES public.document(document_id);


--
-- Name: da_eoc_submission_history fk_da_eoc_submission_history_da_eoc_submission_id_da_eo_35b1; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_submission_history
    ADD CONSTRAINT fk_da_eoc_submission_history_da_eoc_submission_id_da_eo_35b1 FOREIGN KEY (da_eoc_submission_id) REFERENCES public.da_eoc_submission(da_eoc_submission_id);


--
-- Name: da_eoc_submission_history fk_da_eoc_submission_history_user_profile_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_submission_history
    ADD CONSTRAINT fk_da_eoc_submission_history_user_profile_id_user_profile FOREIGN KEY (user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: da_eoc_submission fk_da_eoc_submission_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.da_eoc_submission
    ADD CONSTRAINT fk_da_eoc_submission_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: default_carbon_intensity fk_default_carbon_intensity_compliance_period_id_compli_6e00; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.default_carbon_intensity
    ADD CONSTRAINT fk_default_carbon_intensity_compliance_period_id_compli_6e00 FOREIGN KEY (compliance_period_id) REFERENCES public.compliance_period(compliance_period_id);


--
-- Name: default_carbon_intensity fk_default_carbon_intensity_fuel_type_id_fuel_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.default_carbon_intensity
    ADD CONSTRAINT fk_default_carbon_intensity_fuel_type_id_fuel_type FOREIGN KEY (fuel_type_id) REFERENCES public.fuel_type(fuel_type_id);


--
-- Name: designated_action fk_designated_action_assigned_analyst_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action
    ADD CONSTRAINT fk_designated_action_assigned_analyst_id_user_profile FOREIGN KEY (assigned_analyst_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: designated_action fk_designated_action_current_status_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action
    ADD CONSTRAINT fk_designated_action_current_status_id FOREIGN KEY (current_status_id) REFERENCES public.designated_action_status(designated_action_status_id);


--
-- Name: designated_action_document_association fk_designated_action_document_association_designated_ac_b816; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_document_association
    ADD CONSTRAINT fk_designated_action_document_association_designated_ac_b816 FOREIGN KEY (designated_action_id) REFERENCES public.designated_action(designated_action_id) ON DELETE CASCADE;


--
-- Name: designated_action_document_association fk_designated_action_document_association_document_id_document; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_document_association
    ADD CONSTRAINT fk_designated_action_document_association_document_id_document FOREIGN KEY (document_id) REFERENCES public.document(document_id);


--
-- Name: designated_action_history fk_designated_action_history_designated_action_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_history
    ADD CONSTRAINT fk_designated_action_history_designated_action_id FOREIGN KEY (designated_action_id) REFERENCES public.designated_action(designated_action_id);


--
-- Name: designated_action_history fk_designated_action_history_status_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_history
    ADD CONSTRAINT fk_designated_action_history_status_id FOREIGN KEY (status_id) REFERENCES public.designated_action_status(designated_action_status_id);


--
-- Name: designated_action_history fk_designated_action_history_user_profile_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_history
    ADD CONSTRAINT fk_designated_action_history_user_profile_id FOREIGN KEY (user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: designated_action fk_designated_action_initiative_agreement_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action
    ADD CONSTRAINT fk_designated_action_initiative_agreement_id FOREIGN KEY (initiative_agreement_id) REFERENCES public.initiative_agreement(initiative_agreement_id);


--
-- Name: designated_action_internal_comment fk_designated_action_internal_comment_designated_action_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_internal_comment
    ADD CONSTRAINT fk_designated_action_internal_comment_designated_action_id FOREIGN KEY (designated_action_id) REFERENCES public.designated_action(designated_action_id);


--
-- Name: designated_action_internal_comment fk_designated_action_internal_comment_internal_comment_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_internal_comment
    ADD CONSTRAINT fk_designated_action_internal_comment_internal_comment_id FOREIGN KEY (internal_comment_id) REFERENCES public.internal_comment(internal_comment_id);


--
-- Name: designated_action fk_designated_action_pending_change_order_id_initiative_a54e; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action
    ADD CONSTRAINT fk_designated_action_pending_change_order_id_initiative_a54e FOREIGN KEY (pending_change_order_id) REFERENCES public.initiative_agreement_change_order(initiative_agreement_change_order_id);


--
-- Name: designated_action fk_designated_action_transaction_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action
    ADD CONSTRAINT fk_designated_action_transaction_id FOREIGN KEY (transaction_id) REFERENCES public.transaction(transaction_id);


--
-- Name: designated_action_version fk_designated_action_version_change_order_id_initiative_fbc8; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_version
    ADD CONSTRAINT fk_designated_action_version_change_order_id_initiative_fbc8 FOREIGN KEY (change_order_id) REFERENCES public.initiative_agreement_change_order(initiative_agreement_change_order_id);


--
-- Name: designated_action_version fk_designated_action_version_designated_action_id_desig_d83c; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.designated_action_version
    ADD CONSTRAINT fk_designated_action_version_designated_action_id_desig_d83c FOREIGN KEY (designated_action_id) REFERENCES public.designated_action(designated_action_id);


--
-- Name: document_folder_item fk_document_folder_item_document_id_document; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.document_folder_item
    ADD CONSTRAINT fk_document_folder_item_document_id_document FOREIGN KEY (document_id) REFERENCES public.document(document_id) ON DELETE CASCADE;


--
-- Name: document_folder_item fk_document_folder_item_folder_id_document_folder; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.document_folder_item
    ADD CONSTRAINT fk_document_folder_item_folder_id_document_folder FOREIGN KEY (folder_id) REFERENCES public.document_folder(folder_id) ON DELETE CASCADE;


--
-- Name: document_folder fk_document_folder_parent_folder_id_document_folder; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.document_folder
    ADD CONSTRAINT fk_document_folder_parent_folder_id_document_folder FOREIGN KEY (parent_folder_id) REFERENCES public.document_folder(folder_id) ON DELETE CASCADE;


--
-- Name: energy_effectiveness_ratio fk_eer_compliance_period; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_effectiveness_ratio
    ADD CONSTRAINT fk_eer_compliance_period FOREIGN KEY (compliance_period_id) REFERENCES public.compliance_period(compliance_period_id);


--
-- Name: energy_density fk_energy_density_compliance_period; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_density
    ADD CONSTRAINT fk_energy_density_compliance_period FOREIGN KEY (compliance_period_id) REFERENCES public.compliance_period(compliance_period_id);


--
-- Name: energy_density fk_energy_density_fuel_type_id_fuel_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_density
    ADD CONSTRAINT fk_energy_density_fuel_type_id_fuel_type FOREIGN KEY (fuel_type_id) REFERENCES public.fuel_type(fuel_type_id);


--
-- Name: energy_density fk_energy_density_uom_id_unit_of_measure; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_density
    ADD CONSTRAINT fk_energy_density_uom_id_unit_of_measure FOREIGN KEY (uom_id) REFERENCES public.unit_of_measure(uom_id);


--
-- Name: energy_effectiveness_ratio fk_energy_effectiveness_ratio_end_use_type_id_end_use_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_effectiveness_ratio
    ADD CONSTRAINT fk_energy_effectiveness_ratio_end_use_type_id_end_use_type FOREIGN KEY (end_use_type_id) REFERENCES public.end_use_type(end_use_type_id);


--
-- Name: energy_effectiveness_ratio fk_energy_effectiveness_ratio_fuel_category_id_fuel_category; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_effectiveness_ratio
    ADD CONSTRAINT fk_energy_effectiveness_ratio_fuel_category_id_fuel_category FOREIGN KEY (fuel_category_id) REFERENCES public.fuel_category(fuel_category_id);


--
-- Name: energy_effectiveness_ratio fk_energy_effectiveness_ratio_fuel_type_id_fuel_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.energy_effectiveness_ratio
    ADD CONSTRAINT fk_energy_effectiveness_ratio_fuel_type_id_fuel_type FOREIGN KEY (fuel_type_id) REFERENCES public.fuel_type(fuel_type_id);


--
-- Name: evidence_requirement fk_evidence_requirement_designated_action_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_requirement
    ADD CONSTRAINT fk_evidence_requirement_designated_action_id FOREIGN KEY (designated_action_id) REFERENCES public.designated_action(designated_action_id);


--
-- Name: evidence_requirement fk_evidence_requirement_pending_change_order_id_initiat_cdc8; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_requirement
    ADD CONSTRAINT fk_evidence_requirement_pending_change_order_id_initiat_cdc8 FOREIGN KEY (pending_change_order_id) REFERENCES public.initiative_agreement_change_order(initiative_agreement_change_order_id);


--
-- Name: evidence_requirement fk_evidence_requirement_reviewed_by_user_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_requirement
    ADD CONSTRAINT fk_evidence_requirement_reviewed_by_user_id_user_profile FOREIGN KEY (reviewed_by_user_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: evidence_requirement_version fk_evidence_requirement_version_change_order_id_initiat_f53a; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_requirement_version
    ADD CONSTRAINT fk_evidence_requirement_version_change_order_id_initiat_f53a FOREIGN KEY (change_order_id) REFERENCES public.initiative_agreement_change_order(initiative_agreement_change_order_id);


--
-- Name: evidence_requirement_version fk_evidence_requirement_version_evidence_requirement_id_5dec; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_requirement_version
    ADD CONSTRAINT fk_evidence_requirement_version_evidence_requirement_id_5dec FOREIGN KEY (evidence_requirement_id) REFERENCES public.evidence_requirement(evidence_requirement_id);


--
-- Name: evidence_submission fk_evidence_submission_current_status_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_submission
    ADD CONSTRAINT fk_evidence_submission_current_status_id FOREIGN KEY (current_status_id) REFERENCES public.evidence_submission_status(evidence_submission_status_id);


--
-- Name: evidence_submission fk_evidence_submission_designated_action_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_submission
    ADD CONSTRAINT fk_evidence_submission_designated_action_id FOREIGN KEY (designated_action_id) REFERENCES public.designated_action(designated_action_id);


--
-- Name: evidence_submission fk_evidence_submission_submitted_by_user_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.evidence_submission
    ADD CONSTRAINT fk_evidence_submission_submitted_by_user_id_user_profile FOREIGN KEY (submitted_by_user_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: feedstock_fuel_transport_mode fk_feedstock_fuel_transport_mode_fuel_code_id_fuel_code; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.feedstock_fuel_transport_mode
    ADD CONSTRAINT fk_feedstock_fuel_transport_mode_fuel_code_id_fuel_code FOREIGN KEY (fuel_code_id) REFERENCES public.fuel_code(fuel_code_id) ON DELETE CASCADE;


--
-- Name: feedstock_fuel_transport_mode fk_feedstock_fuel_transport_mode_transport_mode_id_tran_3c00; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.feedstock_fuel_transport_mode
    ADD CONSTRAINT fk_feedstock_fuel_transport_mode_transport_mode_id_tran_3c00 FOREIGN KEY (transport_mode_id) REFERENCES public.transport_mode(transport_mode_id) ON DELETE CASCADE;


--
-- Name: final_supply_equipment fk_final_supply_equipment_compliance_report_id_complian_10b2; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.final_supply_equipment
    ADD CONSTRAINT fk_final_supply_equipment_compliance_report_id_complian_10b2 FOREIGN KEY (compliance_report_id) REFERENCES public.compliance_report(compliance_report_id);


--
-- Name: final_supply_equipment fk_final_supply_equipment_level_of_equipment_id_level_o_7493; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.final_supply_equipment
    ADD CONSTRAINT fk_final_supply_equipment_level_of_equipment_id_level_o_7493 FOREIGN KEY (level_of_equipment_id) REFERENCES public.level_of_equipment(level_of_equipment_id);


--
-- Name: final_supply_intended_use_association fk_final_supply_intended_use_association_end_use_type_i_e6eb; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.final_supply_intended_use_association
    ADD CONSTRAINT fk_final_supply_intended_use_association_end_use_type_i_e6eb FOREIGN KEY (end_use_type_id) REFERENCES public.end_use_type(end_use_type_id);


--
-- Name: final_supply_intended_use_association fk_final_supply_intended_use_association_final_supply_e_87ff; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.final_supply_intended_use_association
    ADD CONSTRAINT fk_final_supply_intended_use_association_final_supply_e_87ff FOREIGN KEY (final_supply_equipment_id) REFERENCES public.final_supply_equipment(final_supply_equipment_id) ON DELETE CASCADE;


--
-- Name: final_supply_intended_user_association fk_final_supply_intended_user_association_end_user_type_8eec; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.final_supply_intended_user_association
    ADD CONSTRAINT fk_final_supply_intended_user_association_end_user_type_8eec FOREIGN KEY (end_user_type_id) REFERENCES public.end_user_type(end_user_type_id);


--
-- Name: final_supply_intended_user_association fk_final_supply_intended_user_association_final_supply__a504; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.final_supply_intended_user_association
    ADD CONSTRAINT fk_final_supply_intended_user_association_final_supply__a504 FOREIGN KEY (final_supply_equipment_id) REFERENCES public.final_supply_equipment(final_supply_equipment_id) ON DELETE CASCADE;


--
-- Name: finished_fuel_transport_mode fk_finished_fuel_transport_mode_fuel_code_id_fuel_code; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.finished_fuel_transport_mode
    ADD CONSTRAINT fk_finished_fuel_transport_mode_fuel_code_id_fuel_code FOREIGN KEY (fuel_code_id) REFERENCES public.fuel_code(fuel_code_id) ON DELETE CASCADE;


--
-- Name: finished_fuel_transport_mode fk_finished_fuel_transport_mode_transport_mode_id_trans_d6f9; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.finished_fuel_transport_mode
    ADD CONSTRAINT fk_finished_fuel_transport_mode_transport_mode_id_trans_d6f9 FOREIGN KEY (transport_mode_id) REFERENCES public.transport_mode(transport_mode_id) ON DELETE CASCADE;


--
-- Name: fuel_code_additional_attribute fk_fuel_code_additional_attribute_additional_attribute__67bb; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_additional_attribute
    ADD CONSTRAINT fk_fuel_code_additional_attribute_additional_attribute__67bb FOREIGN KEY (additional_attribute_id) REFERENCES public.additional_attribute(additional_attribute_id) ON DELETE CASCADE;


--
-- Name: fuel_code_additional_attribute fk_fuel_code_additional_attribute_fuel_code_id_fuel_code; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_additional_attribute
    ADD CONSTRAINT fk_fuel_code_additional_attribute_fuel_code_id_fuel_code FOREIGN KEY (fuel_code_id) REFERENCES public.fuel_code(fuel_code_id) ON DELETE CASCADE;


--
-- Name: fuel_code fk_fuel_code_fuel_production_facility_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code
    ADD CONSTRAINT fk_fuel_code_fuel_production_facility_id FOREIGN KEY (fuel_production_facility_id) REFERENCES public.fuel_production_facility(fuel_production_facility_id) ON DELETE SET NULL;


--
-- Name: fuel_code fk_fuel_code_fuel_status_id_fuel_code_status; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code
    ADD CONSTRAINT fk_fuel_code_fuel_status_id_fuel_code_status FOREIGN KEY (fuel_status_id) REFERENCES public.fuel_code_status(fuel_code_status_id);


--
-- Name: fuel_code fk_fuel_code_fuel_type_id_fuel_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code
    ADD CONSTRAINT fk_fuel_code_fuel_type_id_fuel_type FOREIGN KEY (fuel_type_id) REFERENCES public.fuel_type(fuel_type_id);


--
-- Name: fuel_code_history fk_fuel_code_history_fuel_code_id_fuel_code; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_history
    ADD CONSTRAINT fk_fuel_code_history_fuel_code_id_fuel_code FOREIGN KEY (fuel_code_id) REFERENCES public.fuel_code(fuel_code_id);


--
-- Name: fuel_code_history fk_fuel_code_history_fuel_status_id_fuel_code_status; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code_history
    ADD CONSTRAINT fk_fuel_code_history_fuel_status_id_fuel_code_status FOREIGN KEY (fuel_status_id) REFERENCES public.fuel_code_status(fuel_code_status_id);


--
-- Name: fuel_code fk_fuel_code_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code
    ADD CONSTRAINT fk_fuel_code_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id) ON DELETE SET NULL;


--
-- Name: fuel_code fk_fuel_code_prefix_id_fuel_code_prefix; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_code
    ADD CONSTRAINT fk_fuel_code_prefix_id_fuel_code_prefix FOREIGN KEY (prefix_id) REFERENCES public.fuel_code_prefix(fuel_code_prefix_id);


--
-- Name: fuel_export fk_fuel_export_compliance_report_id_compliance_report; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_export
    ADD CONSTRAINT fk_fuel_export_compliance_report_id_compliance_report FOREIGN KEY (compliance_report_id) REFERENCES public.compliance_report(compliance_report_id);


--
-- Name: fuel_export fk_fuel_export_end_use_id_end_use_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_export
    ADD CONSTRAINT fk_fuel_export_end_use_id_end_use_type FOREIGN KEY (end_use_id) REFERENCES public.end_use_type(end_use_type_id);


--
-- Name: fuel_export fk_fuel_export_fuel_category_id_fuel_category; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_export
    ADD CONSTRAINT fk_fuel_export_fuel_category_id_fuel_category FOREIGN KEY (fuel_category_id) REFERENCES public.fuel_category(fuel_category_id);


--
-- Name: fuel_export fk_fuel_export_fuel_code_id_fuel_code; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_export
    ADD CONSTRAINT fk_fuel_export_fuel_code_id_fuel_code FOREIGN KEY (fuel_code_id) REFERENCES public.fuel_code(fuel_code_id);


--
-- Name: fuel_export fk_fuel_export_fuel_type_id_fuel_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_export
    ADD CONSTRAINT fk_fuel_export_fuel_type_id_fuel_type FOREIGN KEY (fuel_type_id) REFERENCES public.fuel_type(fuel_type_id);


--
-- Name: fuel_export fk_fuel_export_provision_of_the_act_id_provision_of_the_act; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_export
    ADD CONSTRAINT fk_fuel_export_provision_of_the_act_id_provision_of_the_act FOREIGN KEY (provision_of_the_act_id) REFERENCES public.provision_of_the_act(provision_of_the_act_id);


--
-- Name: fuel_instance fk_fuel_instance_fuel_category_id_fuel_category; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_instance
    ADD CONSTRAINT fk_fuel_instance_fuel_category_id_fuel_category FOREIGN KEY (fuel_category_id) REFERENCES public.fuel_category(fuel_category_id);


--
-- Name: fuel_instance fk_fuel_instance_fuel_type_id_fuel_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_instance
    ADD CONSTRAINT fk_fuel_instance_fuel_type_id_fuel_type FOREIGN KEY (fuel_type_id) REFERENCES public.fuel_type(fuel_type_id);


--
-- Name: fuel_production_facility_document_association fk_fuel_production_facility_document_association_docume_367a; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_production_facility_document_association
    ADD CONSTRAINT fk_fuel_production_facility_document_association_docume_367a FOREIGN KEY (document_id) REFERENCES public.document(document_id);


--
-- Name: fuel_production_facility_document_association fk_fuel_production_facility_document_association_fuel_p_d6ab; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_production_facility_document_association
    ADD CONSTRAINT fk_fuel_production_facility_document_association_fuel_p_d6ab FOREIGN KEY (fuel_production_facility_id) REFERENCES public.fuel_production_facility(fuel_production_facility_id);


--
-- Name: fuel_production_facility fk_fuel_production_facility_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_production_facility
    ADD CONSTRAINT fk_fuel_production_facility_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id) ON DELETE SET NULL;


--
-- Name: fuel_supply fk_fuel_supply_compliance_report_id_compliance_report; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_supply
    ADD CONSTRAINT fk_fuel_supply_compliance_report_id_compliance_report FOREIGN KEY (compliance_report_id) REFERENCES public.compliance_report(compliance_report_id);


--
-- Name: fuel_supply fk_fuel_supply_end_use_id_end_use_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_supply
    ADD CONSTRAINT fk_fuel_supply_end_use_id_end_use_type FOREIGN KEY (end_use_id) REFERENCES public.end_use_type(end_use_type_id);


--
-- Name: fuel_supply fk_fuel_supply_fuel_category_id_fuel_category; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_supply
    ADD CONSTRAINT fk_fuel_supply_fuel_category_id_fuel_category FOREIGN KEY (fuel_category_id) REFERENCES public.fuel_category(fuel_category_id);


--
-- Name: fuel_supply fk_fuel_supply_fuel_code_id_fuel_code; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_supply
    ADD CONSTRAINT fk_fuel_supply_fuel_code_id_fuel_code FOREIGN KEY (fuel_code_id) REFERENCES public.fuel_code(fuel_code_id);


--
-- Name: fuel_supply fk_fuel_supply_fuel_type_id_fuel_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_supply
    ADD CONSTRAINT fk_fuel_supply_fuel_type_id_fuel_type FOREIGN KEY (fuel_type_id) REFERENCES public.fuel_type(fuel_type_id);


--
-- Name: fuel_supply fk_fuel_supply_provision_of_the_act_id_provision_of_the_act; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_supply
    ADD CONSTRAINT fk_fuel_supply_provision_of_the_act_id_provision_of_the_act FOREIGN KEY (provision_of_the_act_id) REFERENCES public.provision_of_the_act(provision_of_the_act_id);


--
-- Name: fuel_type fk_fuel_type_provision_1_id_provision_of_the_act; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_type
    ADD CONSTRAINT fk_fuel_type_provision_1_id_provision_of_the_act FOREIGN KEY (provision_1_id) REFERENCES public.provision_of_the_act(provision_of_the_act_id);


--
-- Name: fuel_type fk_fuel_type_provision_2_id_provision_of_the_act; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.fuel_type
    ADD CONSTRAINT fk_fuel_type_provision_2_id_provision_of_the_act FOREIGN KEY (provision_2_id) REFERENCES public.provision_of_the_act(provision_of_the_act_id);


--
-- Name: initiative_agreement_note_designated_action fk_ia_note_da_action_agreement_group; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note_designated_action
    ADD CONSTRAINT fk_ia_note_da_action_agreement_group FOREIGN KEY (designated_action_id, initiative_agreement_id, designated_action_group_uuid) REFERENCES public.designated_action(designated_action_id, initiative_agreement_id, group_uuid) ON DELETE CASCADE;


--
-- Name: initiative_agreement_note_designated_action fk_ia_note_da_note_agreement; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note_designated_action
    ADD CONSTRAINT fk_ia_note_da_note_agreement FOREIGN KEY (initiative_agreement_note_id, initiative_agreement_id) REFERENCES public.initiative_agreement_note(initiative_agreement_note_id, initiative_agreement_id) ON DELETE CASCADE;


--
-- Name: initiative_agreement_change_order fk_initiative_agreement_change_order_accepted_by_user_i_ae95; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_change_order
    ADD CONSTRAINT fk_initiative_agreement_change_order_accepted_by_user_i_ae95 FOREIGN KEY (accepted_by_user_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: initiative_agreement_change_order fk_initiative_agreement_change_order_discarded_by_user__1623; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_change_order
    ADD CONSTRAINT fk_initiative_agreement_change_order_discarded_by_user__1623 FOREIGN KEY (discarded_by_user_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: initiative_agreement_change_order fk_initiative_agreement_change_order_initiative_agreeme_721a; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_change_order
    ADD CONSTRAINT fk_initiative_agreement_change_order_initiative_agreeme_721a FOREIGN KEY (initiative_agreement_id) REFERENCES public.initiative_agreement(initiative_agreement_id);


--
-- Name: initiative_agreement_change_order fk_initiative_agreement_change_order_started_by_user_id_124e; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_change_order
    ADD CONSTRAINT fk_initiative_agreement_change_order_started_by_user_id_124e FOREIGN KEY (started_by_user_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: initiative_agreement fk_initiative_agreement_current_status_id_initiative_ag_8144; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement
    ADD CONSTRAINT fk_initiative_agreement_current_status_id_initiative_ag_8144 FOREIGN KEY (current_status_id) REFERENCES public.initiative_agreement_status(initiative_agreement_status_id);


--
-- Name: initiative_agreement_document_association fk_initiative_agreement_document_association_document_i_b52d; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_document_association
    ADD CONSTRAINT fk_initiative_agreement_document_association_document_i_b52d FOREIGN KEY (document_id) REFERENCES public.document(document_id);


--
-- Name: initiative_agreement_document_association fk_initiative_agreement_document_association_initiative_0a59; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_document_association
    ADD CONSTRAINT fk_initiative_agreement_document_association_initiative_0a59 FOREIGN KEY (initiative_agreement_id) REFERENCES public.initiative_agreement(initiative_agreement_id) ON DELETE CASCADE;


--
-- Name: initiative_agreement_history fk_initiative_agreement_history_initiative_agreement_id_3c2d; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_history
    ADD CONSTRAINT fk_initiative_agreement_history_initiative_agreement_id_3c2d FOREIGN KEY (initiative_agreement_id) REFERENCES public.initiative_agreement(initiative_agreement_id);


--
-- Name: initiative_agreement_history fk_initiative_agreement_history_initiative_agreement_st_b284; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_history
    ADD CONSTRAINT fk_initiative_agreement_history_initiative_agreement_st_b284 FOREIGN KEY (initiative_agreement_status_id) REFERENCES public.initiative_agreement_status(initiative_agreement_status_id);


--
-- Name: initiative_agreement_history fk_initiative_agreement_history_user_profile_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_history
    ADD CONSTRAINT fk_initiative_agreement_history_user_profile_id_user_profile FOREIGN KEY (user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: initiative_agreement_internal_comment fk_initiative_agreement_internal_comment_initiative_agr_bd1e; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_internal_comment
    ADD CONSTRAINT fk_initiative_agreement_internal_comment_initiative_agr_bd1e FOREIGN KEY (initiative_agreement_id) REFERENCES public.initiative_agreement(initiative_agreement_id);


--
-- Name: initiative_agreement_internal_comment fk_initiative_agreement_internal_comment_internal_comme_a591; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_internal_comment
    ADD CONSTRAINT fk_initiative_agreement_internal_comment_internal_comme_a591 FOREIGN KEY (internal_comment_id) REFERENCES public.internal_comment(internal_comment_id);


--
-- Name: initiative_agreement_lifecycle_history fk_initiative_agreement_lifecycle_history_initiative_ag_a81f; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_lifecycle_history
    ADD CONSTRAINT fk_initiative_agreement_lifecycle_history_initiative_ag_a81f FOREIGN KEY (initiative_agreement_id) REFERENCES public.initiative_agreement(initiative_agreement_id);


--
-- Name: initiative_agreement_lifecycle_history fk_initiative_agreement_lifecycle_history_lifecycle_sta_4298; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_lifecycle_history
    ADD CONSTRAINT fk_initiative_agreement_lifecycle_history_lifecycle_sta_4298 FOREIGN KEY (lifecycle_status_id) REFERENCES public.initiative_agreement_lifecycle_status(initiative_agreement_lifecycle_status_id);


--
-- Name: initiative_agreement_lifecycle_history fk_initiative_agreement_lifecycle_history_user_profile__70ed; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_lifecycle_history
    ADD CONSTRAINT fk_initiative_agreement_lifecycle_history_user_profile__70ed FOREIGN KEY (user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: initiative_agreement fk_initiative_agreement_lifecycle_status_id_initiative__34bb; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement
    ADD CONSTRAINT fk_initiative_agreement_lifecycle_status_id_initiative__34bb FOREIGN KEY (lifecycle_status_id) REFERENCES public.initiative_agreement_lifecycle_status(initiative_agreement_lifecycle_status_id);


--
-- Name: initiative_agreement_note fk_initiative_agreement_note_initiative_agreement_id_in_7de7; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note
    ADD CONSTRAINT fk_initiative_agreement_note_initiative_agreement_id_in_7de7 FOREIGN KEY (initiative_agreement_id) REFERENCES public.initiative_agreement(initiative_agreement_id) ON DELETE CASCADE;


--
-- Name: initiative_agreement_note fk_initiative_agreement_note_pending_change_order_id_in_3cdf; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note
    ADD CONSTRAINT fk_initiative_agreement_note_pending_change_order_id_in_3cdf FOREIGN KEY (pending_change_order_id) REFERENCES public.initiative_agreement_change_order(initiative_agreement_change_order_id);


--
-- Name: initiative_agreement_note_version fk_initiative_agreement_note_version_change_order_id_in_7aea; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note_version
    ADD CONSTRAINT fk_initiative_agreement_note_version_change_order_id_in_7aea FOREIGN KEY (change_order_id) REFERENCES public.initiative_agreement_change_order(initiative_agreement_change_order_id);


--
-- Name: initiative_agreement_note_version fk_initiative_agreement_note_version_initiative_agreeme_41cf; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_note_version
    ADD CONSTRAINT fk_initiative_agreement_note_version_initiative_agreeme_41cf FOREIGN KEY (initiative_agreement_note_id) REFERENCES public.initiative_agreement_note(initiative_agreement_note_id) ON DELETE CASCADE;


--
-- Name: initiative_agreement fk_initiative_agreement_to_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement
    ADD CONSTRAINT fk_initiative_agreement_to_organization_id_organization FOREIGN KEY (to_organization_id) REFERENCES public.organization(organization_id);


--
-- Name: initiative_agreement fk_initiative_agreement_transaction_id_transaction; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement
    ADD CONSTRAINT fk_initiative_agreement_transaction_id_transaction FOREIGN KEY (transaction_id) REFERENCES public.transaction(transaction_id);


--
-- Name: initiative_agreement_version fk_initiative_agreement_version_change_order_id_initiat_7db5; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_version
    ADD CONSTRAINT fk_initiative_agreement_version_change_order_id_initiat_7db5 FOREIGN KEY (change_order_id) REFERENCES public.initiative_agreement_change_order(initiative_agreement_change_order_id);


--
-- Name: initiative_agreement_version fk_initiative_agreement_version_initiative_agreement_id_5160; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.initiative_agreement_version
    ADD CONSTRAINT fk_initiative_agreement_version_initiative_agreement_id_5160 FOREIGN KEY (initiative_agreement_id) REFERENCES public.initiative_agreement(initiative_agreement_id);


--
-- Name: internal_comment fk_internal_comment_comment_category_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.internal_comment
    ADD CONSTRAINT fk_internal_comment_comment_category_id FOREIGN KEY (comment_category_id) REFERENCES public.comment_category(comment_category_id);


--
-- Name: internal_comment_document_association fk_internal_comment_document_document_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.internal_comment_document_association
    ADD CONSTRAINT fk_internal_comment_document_document_id FOREIGN KEY (document_id) REFERENCES public.document(document_id) ON DELETE CASCADE;


--
-- Name: internal_comment_document_association fk_internal_comment_document_internal_comment_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.internal_comment_document_association
    ADD CONSTRAINT fk_internal_comment_document_internal_comment_id FOREIGN KEY (internal_comment_id) REFERENCES public.internal_comment(internal_comment_id) ON DELETE CASCADE;


--
-- Name: internal_comment fk_internal_comment_organization_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.internal_comment
    ADD CONSTRAINT fk_internal_comment_organization_id FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: lcjfip_application fk_lcjfip_application_application_period_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application
    ADD CONSTRAINT fk_lcjfip_application_application_period_id FOREIGN KEY (application_period_id) REFERENCES public.lcjfip_application_period(lcjfip_application_period_id);


--
-- Name: lcjfip_application_car_type fk_lcjfip_application_car_type_car_type_id_lcjfip_car_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_car_type
    ADD CONSTRAINT fk_lcjfip_application_car_type_car_type_id_lcjfip_car_type FOREIGN KEY (car_type_id) REFERENCES public.lcjfip_car_type(lcjfip_car_type_id);


--
-- Name: lcjfip_application_car_type fk_lcjfip_application_car_type_lcjfip_application_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_car_type
    ADD CONSTRAINT fk_lcjfip_application_car_type_lcjfip_application_id FOREIGN KEY (lcjfip_application_id) REFERENCES public.lcjfip_application(lcjfip_application_id) ON DELETE CASCADE;


--
-- Name: lcjfip_application fk_lcjfip_application_certificate_type_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application
    ADD CONSTRAINT fk_lcjfip_application_certificate_type_id FOREIGN KEY (certificate_type_id) REFERENCES public.lcjfip_certificate_type(lcjfip_certificate_type_id);


--
-- Name: lcjfip_application fk_lcjfip_application_contact_user_profile_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application
    ADD CONSTRAINT fk_lcjfip_application_contact_user_profile_id_user_profile FOREIGN KEY (contact_user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: lcjfip_application_document_association fk_lcjfip_application_document_document_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_document_association
    ADD CONSTRAINT fk_lcjfip_application_document_document_id FOREIGN KEY (document_id) REFERENCES public.document(document_id) ON DELETE CASCADE;


--
-- Name: lcjfip_application_document_association fk_lcjfip_application_document_lcjfip_application_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_document_association
    ADD CONSTRAINT fk_lcjfip_application_document_lcjfip_application_id FOREIGN KEY (lcjfip_application_id) REFERENCES public.lcjfip_application(lcjfip_application_id) ON DELETE CASCADE;


--
-- Name: lcjfip_application fk_lcjfip_application_fuel_code_id_fuel_code; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application
    ADD CONSTRAINT fk_lcjfip_application_fuel_code_id_fuel_code FOREIGN KEY (fuel_code_id) REFERENCES public.fuel_code(fuel_code_id) ON DELETE SET NULL;


--
-- Name: lcjfip_application fk_lcjfip_application_fuel_supplier_organization_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application
    ADD CONSTRAINT fk_lcjfip_application_fuel_supplier_organization_id FOREIGN KEY (fuel_supplier_organization_id) REFERENCES public.organization(organization_id);


--
-- Name: lcjfip_application_history fk_lcjfip_application_history_lcjfip_application_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_history
    ADD CONSTRAINT fk_lcjfip_application_history_lcjfip_application_id FOREIGN KEY (lcjfip_application_id) REFERENCES public.lcjfip_application(lcjfip_application_id) ON DELETE CASCADE;


--
-- Name: lcjfip_application_history fk_lcjfip_application_history_status_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_history
    ADD CONSTRAINT fk_lcjfip_application_history_status_id FOREIGN KEY (status_id) REFERENCES public.lcjfip_application_status(lcjfip_application_status_id);


--
-- Name: lcjfip_application_history fk_lcjfip_application_history_user_profile_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_history
    ADD CONSTRAINT fk_lcjfip_application_history_user_profile_id_user_profile FOREIGN KEY (user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: lcjfip_application fk_lcjfip_application_incentive_option_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application
    ADD CONSTRAINT fk_lcjfip_application_incentive_option_id FOREIGN KEY (incentive_option_id) REFERENCES public.lcjfip_incentive_option(lcjfip_incentive_option_id);


--
-- Name: lcjfip_application_internal_comment fk_lcjfip_application_internal_comment_internal_comment_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_internal_comment
    ADD CONSTRAINT fk_lcjfip_application_internal_comment_internal_comment_id FOREIGN KEY (internal_comment_id) REFERENCES public.internal_comment(internal_comment_id) ON DELETE CASCADE;


--
-- Name: lcjfip_application_internal_comment fk_lcjfip_application_internal_comment_lcjfip_application_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application_internal_comment
    ADD CONSTRAINT fk_lcjfip_application_internal_comment_lcjfip_application_id FOREIGN KEY (lcjfip_application_id) REFERENCES public.lcjfip_application(lcjfip_application_id) ON DELETE CASCADE;


--
-- Name: lcjfip_application fk_lcjfip_application_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application
    ADD CONSTRAINT fk_lcjfip_application_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: lcjfip_application fk_lcjfip_application_signed_by_user_profile_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application
    ADD CONSTRAINT fk_lcjfip_application_signed_by_user_profile_id_user_profile FOREIGN KEY (signed_by_user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: lcjfip_application fk_lcjfip_application_status_id_lcjfip_application_status; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_application
    ADD CONSTRAINT fk_lcjfip_application_status_id_lcjfip_application_status FOREIGN KEY (status_id) REFERENCES public.lcjfip_application_status(lcjfip_application_status_id);


--
-- Name: lcjfip_purchase_detail_feedstock fk_lcjfip_purchase_detail_feedstock_feedstock_source_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_purchase_detail_feedstock
    ADD CONSTRAINT fk_lcjfip_purchase_detail_feedstock_feedstock_source_id FOREIGN KEY (feedstock_source_id) REFERENCES public.lcjfip_feedstock_source(lcjfip_feedstock_source_id);


--
-- Name: lcjfip_purchase_detail_feedstock fk_lcjfip_purchase_detail_feedstock_lcjfip_purchase_detail_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_purchase_detail_feedstock
    ADD CONSTRAINT fk_lcjfip_purchase_detail_feedstock_lcjfip_purchase_detail_id FOREIGN KEY (lcjfip_purchase_detail_id) REFERENCES public.lcjfip_purchase_detail(lcjfip_purchase_detail_id) ON DELETE CASCADE;


--
-- Name: lcjfip_purchase_detail fk_lcjfip_purchase_detail_lcjfip_application_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.lcjfip_purchase_detail
    ADD CONSTRAINT fk_lcjfip_purchase_detail_lcjfip_application_id FOREIGN KEY (lcjfip_application_id) REFERENCES public.lcjfip_application(lcjfip_application_id) ON DELETE CASCADE;


--
-- Name: notification_channel_subscription fk_notification_channel_subscription_notification_chann_59d0; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_channel_subscription
    ADD CONSTRAINT fk_notification_channel_subscription_notification_chann_59d0 FOREIGN KEY (notification_channel_id) REFERENCES public.notification_channel(notification_channel_id);


--
-- Name: notification_channel_subscription fk_notification_channel_subscription_notification_type__27b7; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_channel_subscription
    ADD CONSTRAINT fk_notification_channel_subscription_notification_type__27b7 FOREIGN KEY (notification_type_id) REFERENCES public.notification_type(notification_type_id);


--
-- Name: notification_channel_subscription fk_notification_channel_subscription_user_profile_id_us_2342; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_channel_subscription
    ADD CONSTRAINT fk_notification_channel_subscription_user_profile_id_us_2342 FOREIGN KEY (user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: notification_message fk_notification_message_notification_type_id_notification_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_message
    ADD CONSTRAINT fk_notification_message_notification_type_id_notification_type FOREIGN KEY (notification_type_id) REFERENCES public.notification_type(notification_type_id);


--
-- Name: notification_message fk_notification_message_origin_user_profile_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_message
    ADD CONSTRAINT fk_notification_message_origin_user_profile_id_user_profile FOREIGN KEY (origin_user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: notification_message fk_notification_message_related_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_message
    ADD CONSTRAINT fk_notification_message_related_organization_id_organization FOREIGN KEY (related_organization_id) REFERENCES public.organization(organization_id);


--
-- Name: notification_message fk_notification_message_related_user_profile_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_message
    ADD CONSTRAINT fk_notification_message_related_user_profile_id_user_profile FOREIGN KEY (related_user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: notification_type fk_notification_type_role_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notification_type
    ADD CONSTRAINT fk_notification_type_role_id FOREIGN KEY (role_id) REFERENCES public.role(role_id) ON DELETE SET NULL;


--
-- Name: notional_transfer fk_notional_transfer_compliance_report_id_compliance_report; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notional_transfer
    ADD CONSTRAINT fk_notional_transfer_compliance_report_id_compliance_report FOREIGN KEY (compliance_report_id) REFERENCES public.compliance_report(compliance_report_id);


--
-- Name: notional_transfer fk_notional_transfer_fuel_category_id_fuel_category; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.notional_transfer
    ADD CONSTRAINT fk_notional_transfer_fuel_category_id_fuel_category FOREIGN KEY (fuel_category_id) REFERENCES public.fuel_category(fuel_category_id);


--
-- Name: organization_available_role fk_organization_available_role_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_available_role
    ADD CONSTRAINT fk_organization_available_role_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id) ON DELETE CASCADE;


--
-- Name: organization_available_role fk_organization_available_role_role_id_role; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_available_role
    ADD CONSTRAINT fk_organization_available_role_role_id_role FOREIGN KEY (role_id) REFERENCES public.role(role_id) ON DELETE CASCADE;


--
-- Name: organization_early_issuance_by_year fk_organization_early_issuance_by_year_compliance_period_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_early_issuance_by_year
    ADD CONSTRAINT fk_organization_early_issuance_by_year_compliance_period_id FOREIGN KEY (compliance_period_id) REFERENCES public.compliance_period(compliance_period_id);


--
-- Name: organization_early_issuance_by_year fk_organization_early_issuance_by_year_organization_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_early_issuance_by_year
    ADD CONSTRAINT fk_organization_early_issuance_by_year_organization_id FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: organization_internal_comment fk_organization_internal_comment_internal_comment_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_internal_comment
    ADD CONSTRAINT fk_organization_internal_comment_internal_comment_id FOREIGN KEY (internal_comment_id) REFERENCES public.internal_comment(internal_comment_id) ON DELETE CASCADE;


--
-- Name: organization_internal_comment fk_organization_internal_comment_organization_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_internal_comment
    ADD CONSTRAINT fk_organization_internal_comment_organization_id FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id) ON DELETE CASCADE;


--
-- Name: organization_link_keys fk_organization_link_keys_form_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_link_keys
    ADD CONSTRAINT fk_organization_link_keys_form_id FOREIGN KEY (form_id) REFERENCES public.forms(form_id);


--
-- Name: organization_link_keys fk_organization_link_keys_organization_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_link_keys
    ADD CONSTRAINT fk_organization_link_keys_organization_id FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: organization fk_organization_organization_address_id_organization_address; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization
    ADD CONSTRAINT fk_organization_organization_address_id_organization_address FOREIGN KEY (organization_address_id) REFERENCES public.organization_address(organization_address_id);


--
-- Name: organization fk_organization_organization_attorney_address_id_organi_94fd; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization
    ADD CONSTRAINT fk_organization_organization_attorney_address_id_organi_94fd FOREIGN KEY (organization_attorney_address_id) REFERENCES public.organization_attorney_address(organization_attorney_address_id);


--
-- Name: organization fk_organization_organization_status_id_organization_status; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization
    ADD CONSTRAINT fk_organization_organization_status_id_organization_status FOREIGN KEY (organization_status_id) REFERENCES public.organization_status(organization_status_id);


--
-- Name: organization fk_organization_organization_type_id_organization_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization
    ADD CONSTRAINT fk_organization_organization_type_id_organization_type FOREIGN KEY (organization_type_id) REFERENCES public.organization_type(organization_type_id);


--
-- Name: organization_type_association fk_organization_type_association_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_type_association
    ADD CONSTRAINT fk_organization_type_association_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id) ON DELETE CASCADE;


--
-- Name: organization_type_association fk_organization_type_association_organization_type_id_o_7b84; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.organization_type_association
    ADD CONSTRAINT fk_organization_type_association_organization_type_id_o_7b84 FOREIGN KEY (organization_type_id) REFERENCES public.organization_type(organization_type_id) ON DELETE CASCADE;


--
-- Name: other_uses fk_other_uses_compliance_report_id_compliance_report; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.other_uses
    ADD CONSTRAINT fk_other_uses_compliance_report_id_compliance_report FOREIGN KEY (compliance_report_id) REFERENCES public.compliance_report(compliance_report_id);


--
-- Name: other_uses fk_other_uses_expected_use_id_expected_use_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.other_uses
    ADD CONSTRAINT fk_other_uses_expected_use_id_expected_use_type FOREIGN KEY (expected_use_id) REFERENCES public.expected_use_type(expected_use_type_id);


--
-- Name: other_uses fk_other_uses_fuel_category_id_fuel_category; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.other_uses
    ADD CONSTRAINT fk_other_uses_fuel_category_id_fuel_category FOREIGN KEY (fuel_category_id) REFERENCES public.fuel_category(fuel_category_id);


--
-- Name: other_uses fk_other_uses_fuel_code_id_fuel_code; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.other_uses
    ADD CONSTRAINT fk_other_uses_fuel_code_id_fuel_code FOREIGN KEY (fuel_code_id) REFERENCES public.fuel_code(fuel_code_id);


--
-- Name: other_uses fk_other_uses_fuel_type_id_fuel_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.other_uses
    ADD CONSTRAINT fk_other_uses_fuel_type_id_fuel_type FOREIGN KEY (fuel_type_id) REFERENCES public.fuel_type(fuel_type_id);


--
-- Name: other_uses fk_other_uses_provision_of_the_act_id_provision_of_the_act; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.other_uses
    ADD CONSTRAINT fk_other_uses_provision_of_the_act_id_provision_of_the_act FOREIGN KEY (provision_of_the_act_id) REFERENCES public.provision_of_the_act(provision_of_the_act_id);


--
-- Name: pathway_additional_attribute fk_pathway_additional_attribute_additional_attribute_id_76d1; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_additional_attribute
    ADD CONSTRAINT fk_pathway_additional_attribute_additional_attribute_id_76d1 FOREIGN KEY (additional_attribute_id) REFERENCES public.additional_attribute(additional_attribute_id) ON DELETE CASCADE;


--
-- Name: pathway_additional_attribute fk_pathway_additional_attribute_pathway_id_pathway; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_additional_attribute
    ADD CONSTRAINT fk_pathway_additional_attribute_pathway_id_pathway FOREIGN KEY (pathway_id) REFERENCES public.pathway(pathway_id) ON DELETE CASCADE;


--
-- Name: pathway fk_pathway_application_type_id_pathway_application_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway
    ADD CONSTRAINT fk_pathway_application_type_id_pathway_application_type FOREIGN KEY (application_type_id) REFERENCES public.pathway_application_type(pathway_application_type_id);


--
-- Name: pathway fk_pathway_ci_application_id_ci_application; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway
    ADD CONSTRAINT fk_pathway_ci_application_id_ci_application FOREIGN KEY (ci_application_id) REFERENCES public.ci_application(ci_application_id);


--
-- Name: pathway_feedstock_transport_mode fk_pathway_feedstock_transport_mode_pathway_id_pathway; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_feedstock_transport_mode
    ADD CONSTRAINT fk_pathway_feedstock_transport_mode_pathway_id_pathway FOREIGN KEY (pathway_id) REFERENCES public.pathway(pathway_id) ON DELETE CASCADE;


--
-- Name: pathway_feedstock_transport_mode fk_pathway_feedstock_transport_mode_transport_mode_id_t_5101; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_feedstock_transport_mode
    ADD CONSTRAINT fk_pathway_feedstock_transport_mode_transport_mode_id_t_5101 FOREIGN KEY (transport_mode_id) REFERENCES public.transport_mode(transport_mode_id) ON DELETE CASCADE;


--
-- Name: pathway_finished_fuel_transport_mode fk_pathway_finished_fuel_transport_mode_pathway_id_pathway; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_finished_fuel_transport_mode
    ADD CONSTRAINT fk_pathway_finished_fuel_transport_mode_pathway_id_pathway FOREIGN KEY (pathway_id) REFERENCES public.pathway(pathway_id) ON DELETE CASCADE;


--
-- Name: pathway_finished_fuel_transport_mode fk_pathway_finished_fuel_transport_mode_transport_mode__c59f; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway_finished_fuel_transport_mode
    ADD CONSTRAINT fk_pathway_finished_fuel_transport_mode_transport_mode__c59f FOREIGN KEY (transport_mode_id) REFERENCES public.transport_mode(transport_mode_id) ON DELETE CASCADE;


--
-- Name: pathway fk_pathway_fuel_code_id_fuel_code; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway
    ADD CONSTRAINT fk_pathway_fuel_code_id_fuel_code FOREIGN KEY (fuel_code_id) REFERENCES public.fuel_code(fuel_code_id);


--
-- Name: pathway fk_pathway_fuel_code_type_id_pathway_fuel_code_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway
    ADD CONSTRAINT fk_pathway_fuel_code_type_id_pathway_fuel_code_type FOREIGN KEY (fuel_code_type_id) REFERENCES public.pathway_fuel_code_type(pathway_fuel_code_type_id);


--
-- Name: pathway fk_pathway_fuel_production_facility_id; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway
    ADD CONSTRAINT fk_pathway_fuel_production_facility_id FOREIGN KEY (fuel_production_facility_id) REFERENCES public.fuel_production_facility(fuel_production_facility_id) ON DELETE SET NULL;


--
-- Name: pathway fk_pathway_fuel_type_id_fuel_type; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.pathway
    ADD CONSTRAINT fk_pathway_fuel_type_id_fuel_type FOREIGN KEY (fuel_type_id) REFERENCES public.fuel_type(fuel_type_id);


--
-- Name: penalty_log fk_penalty_log_compliance_period_id_compliance_period; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.penalty_log
    ADD CONSTRAINT fk_penalty_log_compliance_period_id_compliance_period FOREIGN KEY (compliance_period_id) REFERENCES public.compliance_period(compliance_period_id);


--
-- Name: penalty_log_internal_comment fk_penalty_log_internal_comment_internal_comment_id_int_152e; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.penalty_log_internal_comment
    ADD CONSTRAINT fk_penalty_log_internal_comment_internal_comment_id_int_152e FOREIGN KEY (internal_comment_id) REFERENCES public.internal_comment(internal_comment_id) ON DELETE CASCADE;


--
-- Name: penalty_log_internal_comment fk_penalty_log_internal_comment_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.penalty_log_internal_comment
    ADD CONSTRAINT fk_penalty_log_internal_comment_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: penalty_log fk_penalty_log_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.penalty_log
    ADD CONSTRAINT fk_penalty_log_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: target_carbon_intensity fk_target_carbon_intensity_compliance_period_id_complia_25d1; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.target_carbon_intensity
    ADD CONSTRAINT fk_target_carbon_intensity_compliance_period_id_complia_25d1 FOREIGN KEY (compliance_period_id) REFERENCES public.compliance_period(compliance_period_id);


--
-- Name: target_carbon_intensity fk_target_carbon_intensity_fuel_category_id_fuel_category; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.target_carbon_intensity
    ADD CONSTRAINT fk_target_carbon_intensity_fuel_category_id_fuel_category FOREIGN KEY (fuel_category_id) REFERENCES public.fuel_category(fuel_category_id);


--
-- Name: transaction fk_transaction_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transaction
    ADD CONSTRAINT fk_transaction_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: transfer_comment fk_transfer_comment_transfer_id_transfer; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_comment
    ADD CONSTRAINT fk_transfer_comment_transfer_id_transfer FOREIGN KEY (transfer_id) REFERENCES public.transfer(transfer_id);


--
-- Name: transfer fk_transfer_current_status_id_transfer_status; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer
    ADD CONSTRAINT fk_transfer_current_status_id_transfer_status FOREIGN KEY (current_status_id) REFERENCES public.transfer_status(transfer_status_id);


--
-- Name: transfer fk_transfer_from_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer
    ADD CONSTRAINT fk_transfer_from_organization_id_organization FOREIGN KEY (from_organization_id) REFERENCES public.organization(organization_id);


--
-- Name: transfer fk_transfer_from_transaction_id_transaction; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer
    ADD CONSTRAINT fk_transfer_from_transaction_id_transaction FOREIGN KEY (from_transaction_id) REFERENCES public.transaction(transaction_id);


--
-- Name: transfer_history fk_transfer_history_transfer_id_transfer; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_history
    ADD CONSTRAINT fk_transfer_history_transfer_id_transfer FOREIGN KEY (transfer_id) REFERENCES public.transfer(transfer_id);


--
-- Name: transfer_history fk_transfer_history_transfer_status_id_transfer_status; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_history
    ADD CONSTRAINT fk_transfer_history_transfer_status_id_transfer_status FOREIGN KEY (transfer_status_id) REFERENCES public.transfer_status(transfer_status_id);


--
-- Name: transfer_history fk_transfer_history_user_profile_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_history
    ADD CONSTRAINT fk_transfer_history_user_profile_id_user_profile FOREIGN KEY (user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: transfer_internal_comment fk_transfer_internal_comment_internal_comment_id_intern_3998; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_internal_comment
    ADD CONSTRAINT fk_transfer_internal_comment_internal_comment_id_intern_3998 FOREIGN KEY (internal_comment_id) REFERENCES public.internal_comment(internal_comment_id);


--
-- Name: transfer_internal_comment fk_transfer_internal_comment_transfer_id_transfer; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer_internal_comment
    ADD CONSTRAINT fk_transfer_internal_comment_transfer_id_transfer FOREIGN KEY (transfer_id) REFERENCES public.transfer(transfer_id);


--
-- Name: transfer fk_transfer_to_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer
    ADD CONSTRAINT fk_transfer_to_organization_id_organization FOREIGN KEY (to_organization_id) REFERENCES public.organization(organization_id);


--
-- Name: transfer fk_transfer_to_transaction_id_transaction; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer
    ADD CONSTRAINT fk_transfer_to_transaction_id_transaction FOREIGN KEY (to_transaction_id) REFERENCES public.transaction(transaction_id);


--
-- Name: transfer fk_transfer_transfer_category_id_transfer_category; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.transfer
    ADD CONSTRAINT fk_transfer_transfer_category_id_transfer_category FOREIGN KEY (transfer_category_id) REFERENCES public.transfer_category(transfer_category_id);


--
-- Name: user_profile fk_user_profile_organization_id_organization; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.user_profile
    ADD CONSTRAINT fk_user_profile_organization_id_organization FOREIGN KEY (organization_id) REFERENCES public.organization(organization_id);


--
-- Name: user_role fk_user_role_role_id_role; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.user_role
    ADD CONSTRAINT fk_user_role_role_id_role FOREIGN KEY (role_id) REFERENCES public.role(role_id);


--
-- Name: user_role fk_user_role_user_profile_id_user_profile; Type: FK CONSTRAINT; Schema: public; Owner: lcfs
--

ALTER TABLE ONLY public.user_role
    ADD CONSTRAINT fk_user_role_user_profile_id_user_profile FOREIGN KEY (user_profile_id) REFERENCES public.user_profile(user_profile_id);


--
-- Name: TABLE additional_attribute; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.additional_attribute TO basic_lcfs_reporting_role;


--
-- Name: TABLE aggregator_issuance; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.aggregator_issuance TO basic_lcfs_reporting_role;


--
-- Name: TABLE charging_equipment; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.charging_equipment TO basic_lcfs_reporting_role;


--
-- Name: TABLE charging_equipment_intended_use_association; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.charging_equipment_intended_use_association TO basic_lcfs_reporting_role;


--
-- Name: TABLE charging_equipment_intended_user_association; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.charging_equipment_intended_user_association TO basic_lcfs_reporting_role;


--
-- Name: TABLE charging_equipment_snapshot_c7e4d9a1b2f6; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.charging_equipment_snapshot_c7e4d9a1b2f6 TO basic_lcfs_reporting_role;


--
-- Name: TABLE charging_equipment_status; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.charging_equipment_status TO basic_lcfs_reporting_role;


--
-- Name: TABLE charging_power_output; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.charging_power_output TO basic_lcfs_reporting_role;


--
-- Name: TABLE charging_site; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.charging_site TO basic_lcfs_reporting_role;


--
-- Name: TABLE charging_site_document_association; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.charging_site_document_association TO basic_lcfs_reporting_role;


--
-- Name: TABLE charging_site_status; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.charging_site_status TO basic_lcfs_reporting_role;


--
-- Name: TABLE ci_application; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.ci_application TO basic_lcfs_reporting_role;


--
-- Name: TABLE ci_application_document_association; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.ci_application_document_association TO basic_lcfs_reporting_role;


--
-- Name: TABLE ci_application_fuel_code_association; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.ci_application_fuel_code_association TO basic_lcfs_reporting_role;


--
-- Name: TABLE ci_application_history; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.ci_application_history TO basic_lcfs_reporting_role;


--
-- Name: TABLE ci_application_internal_comment; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.ci_application_internal_comment TO basic_lcfs_reporting_role;


--
-- Name: TABLE ci_application_status; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.ci_application_status TO basic_lcfs_reporting_role;


--
-- Name: TABLE comment_category; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.comment_category TO basic_lcfs_reporting_role;


--
-- Name: TABLE compliance_report_charging_equipment; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.compliance_report_charging_equipment TO basic_lcfs_reporting_role;


--
-- Name: TABLE compliance_report_penalty_status_history; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.compliance_report_penalty_status_history TO basic_lcfs_reporting_role;


--
-- Name: TABLE credit_market_audit_log; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.credit_market_audit_log TO basic_lcfs_reporting_role;


--
-- Name: TABLE da_eoc_information_request; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.da_eoc_information_request TO basic_lcfs_reporting_role;


--
-- Name: TABLE da_eoc_information_request_document_association; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.da_eoc_information_request_document_association TO basic_lcfs_reporting_role;


--
-- Name: TABLE da_eoc_submission; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.da_eoc_submission TO basic_lcfs_reporting_role;


--
-- Name: TABLE da_eoc_submission_document_association; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.da_eoc_submission_document_association TO basic_lcfs_reporting_role;


--
-- Name: TABLE da_eoc_submission_history; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.da_eoc_submission_history TO basic_lcfs_reporting_role;


--
-- Name: TABLE designated_action; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.designated_action TO basic_lcfs_reporting_role;


--
-- Name: TABLE designated_action_document_association; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.designated_action_document_association TO basic_lcfs_reporting_role;


--
-- Name: TABLE designated_action_history; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.designated_action_history TO basic_lcfs_reporting_role;


--
-- Name: TABLE designated_action_internal_comment; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.designated_action_internal_comment TO basic_lcfs_reporting_role;


--
-- Name: TABLE designated_action_status; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.designated_action_status TO basic_lcfs_reporting_role;


--
-- Name: TABLE designated_action_version; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.designated_action_version TO basic_lcfs_reporting_role;


--
-- Name: TABLE document_folder; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.document_folder TO basic_lcfs_reporting_role;


--
-- Name: TABLE document_folder_item; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.document_folder_item TO basic_lcfs_reporting_role;


--
-- Name: TABLE evidence_requirement; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.evidence_requirement TO basic_lcfs_reporting_role;


--
-- Name: TABLE evidence_requirement_version; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.evidence_requirement_version TO basic_lcfs_reporting_role;


--
-- Name: TABLE evidence_submission; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.evidence_submission TO basic_lcfs_reporting_role;


--
-- Name: TABLE evidence_submission_status; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.evidence_submission_status TO basic_lcfs_reporting_role;


--
-- Name: TABLE forms; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.forms TO basic_lcfs_reporting_role;


--
-- Name: TABLE fse_reporting_mv_refresh_state; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.fse_reporting_mv_refresh_state TO basic_lcfs_reporting_role;


--
-- Name: TABLE fuel_category; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.fuel_category TO basic_lcfs_reporting_role;


--
-- Name: TABLE fuel_code; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.fuel_code TO basic_lcfs_reporting_role;


--
-- Name: TABLE fuel_code_additional_attribute; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.fuel_code_additional_attribute TO basic_lcfs_reporting_role;


--
-- Name: TABLE fuel_code_history; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.fuel_code_history TO basic_lcfs_reporting_role;


--
-- Name: TABLE fuel_code_prefix; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.fuel_code_prefix TO basic_lcfs_reporting_role;


--
-- Name: TABLE fuel_code_status; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.fuel_code_status TO basic_lcfs_reporting_role;


--
-- Name: TABLE fuel_production_facility; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.fuel_production_facility TO basic_lcfs_reporting_role;


--
-- Name: TABLE fuel_production_facility_document_association; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.fuel_production_facility_document_association TO basic_lcfs_reporting_role;


--
-- Name: TABLE fuel_type; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.fuel_type TO basic_lcfs_reporting_role;


--
-- Name: TABLE government_notification; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.government_notification TO basic_lcfs_reporting_role;


--
-- Name: TABLE initiative_agreement_change_order; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.initiative_agreement_change_order TO basic_lcfs_reporting_role;


--
-- Name: TABLE initiative_agreement_lifecycle_history; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.initiative_agreement_lifecycle_history TO basic_lcfs_reporting_role;


--
-- Name: TABLE initiative_agreement_lifecycle_status; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.initiative_agreement_lifecycle_status TO basic_lcfs_reporting_role;


--
-- Name: TABLE initiative_agreement_note; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.initiative_agreement_note TO basic_lcfs_reporting_role;


--
-- Name: TABLE initiative_agreement_note_designated_action; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.initiative_agreement_note_designated_action TO basic_lcfs_reporting_role;


--
-- Name: TABLE initiative_agreement_note_version; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.initiative_agreement_note_version TO basic_lcfs_reporting_role;


--
-- Name: TABLE initiative_agreement_version; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.initiative_agreement_version TO basic_lcfs_reporting_role;


--
-- Name: TABLE internal_comment_document_association; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.internal_comment_document_association TO basic_lcfs_reporting_role;


--
-- Name: TABLE login_bg_image; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.login_bg_image TO basic_lcfs_reporting_role;


--
-- Name: TABLE mv_compliance_report_count; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.mv_compliance_report_count TO basic_lcfs_reporting_role;


--
-- Name: TABLE mv_transaction_aggregate; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.mv_transaction_aggregate TO basic_lcfs_reporting_role;


--
-- Name: TABLE mv_credit_ledger; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.mv_credit_ledger TO basic_lcfs_reporting_role;


--
-- Name: TABLE mv_director_review_transaction_count; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.mv_director_review_transaction_count TO basic_lcfs_reporting_role;


--
-- Name: TABLE v_fse_reporting_base; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.v_fse_reporting_base TO basic_lcfs_reporting_role;


--
-- Name: TABLE mv_fse_reporting_base_pref; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.mv_fse_reporting_base_pref TO basic_lcfs_reporting_role;


--
-- Name: TABLE mv_fuel_code_count; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.mv_fuel_code_count TO basic_lcfs_reporting_role;


--
-- Name: TABLE mv_org_compliance_report_count; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.mv_org_compliance_report_count TO basic_lcfs_reporting_role;


--
-- Name: TABLE mv_transaction_count; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.mv_transaction_count TO basic_lcfs_reporting_role;


--
-- Name: TABLE organization_available_role; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.organization_available_role TO basic_lcfs_reporting_role;


--
-- Name: TABLE organization_company_overview_backup; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.organization_company_overview_backup TO basic_lcfs_reporting_role;


--
-- Name: TABLE organization_early_issuance_by_year; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.organization_early_issuance_by_year TO basic_lcfs_reporting_role;


--
-- Name: TABLE organization_internal_comment; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.organization_internal_comment TO basic_lcfs_reporting_role;


--
-- Name: TABLE organization_link_keys; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.organization_link_keys TO basic_lcfs_reporting_role;


--
-- Name: TABLE organization_type_association; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.organization_type_association TO basic_lcfs_reporting_role;


--
-- Name: TABLE pathway; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.pathway TO basic_lcfs_reporting_role;


--
-- Name: TABLE pathway_additional_attribute; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.pathway_additional_attribute TO basic_lcfs_reporting_role;


--
-- Name: TABLE pathway_application_type; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.pathway_application_type TO basic_lcfs_reporting_role;


--
-- Name: TABLE pathway_feedstock_transport_mode; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.pathway_feedstock_transport_mode TO basic_lcfs_reporting_role;


--
-- Name: TABLE pathway_finished_fuel_transport_mode; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.pathway_finished_fuel_transport_mode TO basic_lcfs_reporting_role;


--
-- Name: TABLE pathway_fuel_code_type; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.pathway_fuel_code_type TO basic_lcfs_reporting_role;


--
-- Name: TABLE penalty_log; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.penalty_log TO basic_lcfs_reporting_role;


--
-- Name: TABLE penalty_log_internal_comment; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.penalty_log_internal_comment TO basic_lcfs_reporting_role;


--
-- Name: TABLE release_note_override; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.release_note_override TO basic_lcfs_reporting_role;


--
-- Name: TABLE report_opening; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.report_opening TO basic_lcfs_reporting_role;


--
-- Name: TABLE scheduled_job_lease; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.scheduled_job_lease TO basic_lcfs_reporting_role;


--
-- Name: TABLE scheduled_tasks; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.scheduled_tasks TO basic_lcfs_reporting_role;


--
-- Name: TABLE task_executions; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.task_executions TO basic_lcfs_reporting_role;


--
-- Name: TABLE transaction_status_view; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.transaction_status_view TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_allocation_agreement_duplicate_check; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_allocation_agreement_duplicate_check TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_user_login_analytics_base; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_user_login_analytics_base TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_bceid_daily_login_summary; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_bceid_daily_login_summary TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_bceid_user_statistics; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_bceid_user_statistics TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_compliance_report_analytics_base; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_compliance_report_analytics_base TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_compliance_report_chained; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_compliance_report_chained TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_electricity_allocation_fse_match; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_electricity_allocation_fse_match TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_fse_base; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_fse_base TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_fse_duplicate_check; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_fse_duplicate_check TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_fuel_code_base; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_fuel_code_base TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_fuels_other_use_base; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_fuels_other_use_base TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_lcjfip_application_base; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_lcjfip_application_base TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_lcjfip_purchase_detail_base; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_lcjfip_purchase_detail_base TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_login_failures_analysis; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_login_failures_analysis TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_notional_transfer_base; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_notional_transfer_base TO basic_lcfs_reporting_role;


--
-- Name: TABLE vw_reports_waiting_review; Type: ACL; Schema: public; Owner: lcfs
--

GRANT SELECT ON TABLE public.vw_reports_waiting_review TO basic_lcfs_reporting_role;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: public; Owner: lcfs
--

ALTER DEFAULT PRIVILEGES FOR ROLE lcfs IN SCHEMA public GRANT SELECT ON TABLES TO basic_lcfs_reporting_role;


--
-- PostgreSQL database dump complete
--

\unrestrict b5rwBVLnt4opeZ6FIS7CayQavZvTqvZwr5qV5uoWMTbg7KMoBq9hxRLaUKOnOtO

