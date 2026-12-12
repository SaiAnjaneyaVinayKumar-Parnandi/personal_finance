BEGIN;

-- Running upgrade 264b2d023b91 -> c6ad8148ec9d

CREATE TABLE finance.category (
    category_id BIGINT GENERATED ALWAYS AS IDENTITY, 
    category_name VARCHAR(50) NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    CONSTRAINT pk_category PRIMARY KEY (category_id), 
    CONSTRAINT uq_category_category_name UNIQUE (category_name)
);

UPDATE finance.alembic_version SET version_num='c6ad8148ec9d' WHERE finance.alembic_version.version_num = '264b2d023b91';

COMMIT;

