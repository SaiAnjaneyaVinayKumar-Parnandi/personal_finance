"""budget block update delete truncate

Revision ID: dd612a52d902
Revises: ec143976910c
Create Date: 2026-12-21 08:29:53.634394

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "dd612a52d902"
down_revision: Union[str, Sequence[str], None] = "ec143976910c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("""CREATE OR REPLACE FUNCTION finance.block_update()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION 'PFMS: % is not allowed on %.%; rows are never changed',
            TG_OP, TG_TABLE_SCHEMA, TG_TABLE_NAME
            USING ERRCODE = 'insufficient_privilege';
        END;
        $$;
        """)

    op.execute("""CREATE TRIGGER trg_budget_block_delete
                BEFORE DELETE ON finance.budget
                FOR EACH STATEMENT
                EXECUTE FUNCTION finance.block_delete_truncate();
            """)

    op.execute("""CREATE TRIGGER trg_budget_block_truncate
                BEFORE TRUNCATE ON finance.budget
                FOR EACH STATEMENT
                EXECUTE FUNCTION finance.block_delete_truncate();
            """)

    op.execute("""CREATE TRIGGER trg_budget_block_update
            BEFORE UPDATE ON finance.budget
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_update();
        """)

    op.execute("REVOKE UPDATE ON TABLE finance.budget FROM pf_user;")


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP TRIGGER IF EXISTS trg_budget_block_truncate ON finance.budget;")

    op.execute("DROP TRIGGER IF EXISTS trg_budget_block_update on finance.budget")

    op.execute("DROP TRIGGER IF EXISTS trg_budget_block_delete on finance.budget")

    op.execute("DROP FUNCTION IF EXISTS finance.block_update();")

    op.execute("GRANT UPDATE ON TABLE finance.budget TO pf_user;")
