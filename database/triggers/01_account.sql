BEGIN;

-- Running upgrade 53422a095225 -> 264b2d023b91

CREATE OR REPLACE FUNCTION finance.block_delete_truncate()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN  
            RAISE EXCEPTION 'PFMS: % is not allowed on %.%; rows are never removed (deactivate instead)',
            TG_OP, TG_TABLE_SCHEMA, TG_TABLE_NAME
            USING ERRCODE = 'insufficient_privilege';
        END; 
        $$;;

CREATE TRIGGER trg_account_block_delete
            BEFORE DELETE ON finance.account
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();;

CREATE TRIGGER trg_account_block_truncate
            BEFORE TRUNCATE ON finance.account
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();;

UPDATE finance.alembic_version SET version_num='264b2d023b91' WHERE finance.alembic_version.version_num = '53422a095225';

COMMIT;

