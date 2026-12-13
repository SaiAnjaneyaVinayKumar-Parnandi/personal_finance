BEGIN;

-- Running upgrade c6ad8148ec9d -> b03eb8e4d16f

CREATE TRIGGER trg_category_block_delete
            BEFORE DELETE ON finance.category
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();;

CREATE TRIGGER trg_category_block_truncate
            BEFORE TRUNCATE ON finance.category
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();;

UPDATE finance.alembic_version SET version_num='b03eb8e4d16f' WHERE finance.alembic_version.version_num = 'c6ad8148ec9d';

COMMIT;

