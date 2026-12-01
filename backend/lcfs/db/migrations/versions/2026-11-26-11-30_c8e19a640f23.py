"""Serialize audit primary keys as JSON values.

Revision ID: c8e19a640f23
Revises: d009f44301a9
"""

from alembic import op

revision = "c8e19a640f23"
down_revision = "d009f44301a9"
branch_labels = None
depends_on = None


def _set_audit_trigger(*, serialize_key: bool) -> None:
    new_key = (
        "v_row_id := v_new_values -> v_pk_col;"
        if serialize_key
        else "EXECUTE format('SELECT ($1).%I', v_pk_col) INTO v_row_id USING NEW;"
    )
    old_key = (
        "v_row_id := v_old_values -> v_pk_col;"
        if serialize_key
        else "EXECUTE format('SELECT ($1).%I', v_pk_col) INTO v_row_id USING OLD;"
    )
    op.execute(f"""
        CREATE OR REPLACE FUNCTION audit_trigger_func()
        RETURNS TRIGGER AS $$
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
                {new_key}
            ELSIF (TG_OP = 'UPDATE') THEN
                v_operation := 'UPDATE';
                v_old_values := to_jsonb(OLD);
                v_new_values := to_jsonb(NEW);
                v_delta := generate_json_delta(v_old_values, v_new_values);
                {new_key}
            ELSIF (TG_OP = 'DELETE') THEN
                v_operation := 'DELETE';
                v_old_values := to_jsonb(OLD);
                {old_key}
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
        $$ LANGUAGE plpgsql;
        """)


def upgrade() -> None:
    _set_audit_trigger(serialize_key=True)


def downgrade() -> None:
    _set_audit_trigger(serialize_key=False)
