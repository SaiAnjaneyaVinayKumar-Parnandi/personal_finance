BEGIN;

-- Running upgrade 643020e18946 -> f5bbbe3dd9e4

CREATE TRIGGER trg_payment_mode_block_delete
                BEFORE DELETE ON finance.payment_mode
                FOR EACH STATEMENT
                EXECUTE FUNCTION finance.block_delete_truncate();;

CREATE TRIGGER trg_payment_mode_block_truncate
            BEFORE TRUNCATE ON finance.payment_mode
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();;

UPDATE finance.alembic_version SET version_num='f5bbbe3dd9e4' WHERE finance.alembic_version.version_num = '643020e18946';

COMMIT;

