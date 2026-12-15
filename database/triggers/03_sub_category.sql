BEGIN;

-- Running upgrade 331decd10a96 -> f876fde54cfb

CREATE TRIGGER trg_sub_category_block_delete
            BEFORE DELETE ON finance.sub_category
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();;

CREATE TRIGGER trg_sub_category_block_truncate
            BEFORE TRUNCATE ON finance.sub_category
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();;

UPDATE finance.alembic_version SET version_num='f876fde54cfb' WHERE finance.alembic_version.version_num = '331decd10a96';

COMMIT;

