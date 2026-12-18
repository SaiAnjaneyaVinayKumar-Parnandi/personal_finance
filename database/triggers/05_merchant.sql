BEGIN;

-- Running upgrade a6b2be1b4aae -> 5ceccb4d2fa2

CREATE TRIGGER trg_merchant_block_delete
                BEFORE DELETE ON finance.merchant
                FOR EACH STATEMENT
                EXECUTE FUNCTION finance.block_delete_truncate();;

CREATE TRIGGER trg_merchant_block_truncate
                BEFORE TRUNCATE ON finance.merchant
                FOR EACH STATEMENT
                EXECUTE FUNCTION finance.block_delete_truncate();;

UPDATE finance.alembic_version SET version_num='5ceccb4d2fa2' WHERE finance.alembic_version.version_num = 'a6b2be1b4aae';

COMMIT;

