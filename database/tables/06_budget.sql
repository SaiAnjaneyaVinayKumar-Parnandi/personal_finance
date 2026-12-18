BEGIN;

-- Running upgrade 5ceccb4d2fa2 -> ec143976910c

CREATE TABLE finance.budget (
    budget_id BIGINT GENERATED ALWAYS AS IDENTITY, 
    budget_month INTEGER NOT NULL, 
    budget_year INTEGER NOT NULL, 
    category_id BIGINT NOT NULL, 
    sub_category_id BIGINT, 
    planned_amount NUMERIC(12, 2) NOT NULL, 
    remarks VARCHAR(200), 
    CONSTRAINT pk_budget PRIMARY KEY (budget_id), 
    CONSTRAINT ck_budget_month_1_to_12 CHECK (budget_month >=1 and budget_month <= 12), 
    CONSTRAINT ck_budget_amount_gt_0 CHECK (planned_amount > 0), 
    CONSTRAINT fk_budget_category_id_category FOREIGN KEY(category_id) REFERENCES finance.category (category_id) ON DELETE RESTRICT, 
    CONSTRAINT fk_budget_sub_category_id_sub_category FOREIGN KEY(sub_category_id) REFERENCES finance.sub_category (sub_category_id) ON DELETE RESTRICT, 
    CONSTRAINT uq_budget_budget_month UNIQUE NULLS NOT DISTINCT (budget_month, budget_year, category_id, sub_category_id)
);

UPDATE finance.alembic_version SET version_num='ec143976910c' WHERE finance.alembic_version.version_num = '5ceccb4d2fa2';

COMMIT;

