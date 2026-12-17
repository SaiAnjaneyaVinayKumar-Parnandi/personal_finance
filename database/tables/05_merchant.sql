BEGIN;

-- Running upgrade f5bbbe3dd9e4 -> a6b2be1b4aae

CREATE TABLE finance.merchant (
    merchant_id BIGINT GENERATED ALWAYS AS IDENTITY, 
    merchant_name VARCHAR(50) NOT NULL, 
    location VARCHAR(80), 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    CONSTRAINT pk_merchant PRIMARY KEY (merchant_id), 
    CONSTRAINT uq_merchant_merchant_name UNIQUE NULLS NOT DISTINCT (merchant_name, location)
);

UPDATE finance.alembic_version SET version_num='a6b2be1b4aae' WHERE finance.alembic_version.version_num = 'f5bbbe3dd9e4';

COMMIT;

