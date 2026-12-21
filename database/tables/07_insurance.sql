BEGIN;

-- Running upgrade dd612a52d902 -> d84fc9a12604

CREATE TYPE finance.insurance_type_enum AS ENUM ('Life', 'Term', 'Home', 'Vehicle', 'Health', 'Other');

CREATE TYPE finance.premium_frequency_enum AS ENUM ('Monthly', 'Quarterly', 'Half-Yearly', 'Yearly', 'One-Time');

CREATE TABLE finance.insurance (
    insurance_id BIGINT GENERATED ALWAYS AS IDENTITY, 
    insurance_name VARCHAR(100) NOT NULL, 
    insurance_type finance.insurance_type_enum NOT NULL, 
    policy_number VARCHAR(30) NOT NULL, 
    premium_amount NUMERIC(12, 2) NOT NULL, 
    premium_frequency finance.premium_frequency_enum NOT NULL, 
    start_date DATE NOT NULL, 
    premium_end_date DATE, 
    maturity_date DATE, 
    grace_period_days INTEGER, 
    last_payment_date DATE NOT NULL, 
    next_due_date DATE, 
    is_auto_debit BOOLEAN DEFAULT false NOT NULL, 
    remarks VARCHAR(200), 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    CONSTRAINT pk_insurance PRIMARY KEY (insurance_id), 
    CONSTRAINT ck_insurance_grace_0_to_90 CHECK (grace_period_days is null or (grace_period_days >=0 and grace_period_days <=90)), 
    CONSTRAINT ck_insurance_payment_after_start CHECK (last_payment_date >= start_date), 
    CONSTRAINT ck_insurance_maturity_not_before_end CHECK (maturity_date is null or premium_end_date is null or maturity_date >= premium_end_date), 
    CONSTRAINT ck_insurance_due_blank_needs_end CHECK (next_due_date is not null or premium_end_date is not null), 
    CONSTRAINT ck_insurance_due_after_payment CHECK (next_due_date is null or (next_due_date > last_payment_date)), 
    CONSTRAINT ck_insurance_amount_gt_0 CHECK (premium_amount > 0), 
    CONSTRAINT ck_insurance_end_not_before_due CHECK (premium_end_date is null or (next_due_date is null or premium_end_date >= next_due_date)), 
    CONSTRAINT uq_insurance_policy_number UNIQUE (policy_number)
);

UPDATE finance.alembic_version SET version_num='d84fc9a12604' WHERE finance.alembic_version.version_num = 'dd612a52d902';

COMMIT;

