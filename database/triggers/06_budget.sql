BEGIN;

-- Running upgrade ec143976910c -> dd612a52d902

CREATE OR REPLACE FUNCTION finance.block_update()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION 'PFMS: % is not allowed on %.%; rows are never changed',
            TG_OP, TG_TABLE_SCHEMA, TG_TABLE_NAME
            USING ERRCODE = 'insufficient_privilege';
        END;
        $$;;

CREATE TRIGGER trg_budget_block_delete
                BEFORE DELETE ON finance.budget
                FOR EACH STATEMENT
                EXECUTE FUNCTION finance.block_delete_truncate();;

CREATE TRIGGER trg_budget_block_truncate
                BEFORE TRUNCATE ON finance.budget
                FOR EACH STATEMENT
                EXECUTE FUNCTION finance.block_delete_truncate();;

CREATE TRIGGER trg_budget_block_update
            BEFORE UPDATE ON finance.budget
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_update();;

REVOKE UPDATE ON TABLE finance.budget FROM pf_user;;

UPDATE finance.alembic_version SET version_num='dd612a52d902' WHERE finance.alembic_version.version_num = 'ec143976910c';

COMMIT;

