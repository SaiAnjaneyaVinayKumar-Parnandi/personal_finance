BEGIN;

-- Running upgrade f876fde54cfb -> 643020e18946

CREATE TABLE finance.payment_mode (
    payment_mode_id BIGINT GENERATED ALWAYS AS IDENTITY, 
    payment_mode_name finance.payment_mode_name_enum NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    CONSTRAINT pk_payment_mode PRIMARY KEY (payment_mode_id), 
    CONSTRAINT uq_payment_mode_payment_mode_name UNIQUE (payment_mode_name)
);

UPDATE finance.alembic_version SET version_num='643020e18946' WHERE finance.alembic_version.version_num = 'f876fde54cfb';

COMMIT;

