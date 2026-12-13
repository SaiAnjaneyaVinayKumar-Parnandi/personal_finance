BEGIN;

-- Running upgrade b03eb8e4d16f -> 331decd10a96

CREATE TABLE finance.sub_category (
    sub_category_id BIGINT GENERATED ALWAYS AS IDENTITY, 
    sub_category_name VARCHAR(50) NOT NULL, 
    category_id BIGINT NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    CONSTRAINT pk_sub_category PRIMARY KEY (sub_category_id), 
    CONSTRAINT fk_sub_category_category_id_category FOREIGN KEY(category_id) REFERENCES finance.category (category_id) ON DELETE RESTRICT, 
    CONSTRAINT uq_sub_category_category_id UNIQUE (category_id, sub_category_name)
);

UPDATE finance.alembic_version SET version_num='331decd10a96' WHERE finance.alembic_version.version_num = 'b03eb8e4d16f';

COMMIT;

