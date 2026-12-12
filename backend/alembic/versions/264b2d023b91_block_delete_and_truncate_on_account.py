"""block delete and truncate on account

Revision ID: 264b2d023b91
Revises: 53422a095225
Create Date: 2026-12-12 21:06:33.623190

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "264b2d023b91"
down_revision: Union[str, Sequence[str], None] = "53422a095225"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("""
        CREATE OR REPLACE FUNCTION finance.block_delete_truncate()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN  
            RAISE EXCEPTION 'PFMS: % is not allowed on %.%; rows are never removed (deactivate instead)',
            TG_OP, TG_TABLE_SCHEMA, TG_TABLE_NAME
            USING ERRCODE = 'insufficient_privilege';
        END; 
        $$;
        """)

    op.execute("""
        CREATE TRIGGER trg_account_block_delete
            BEFORE DELETE ON finance.account
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();
        """)

    op.execute("""
        CREATE TRIGGER trg_account_block_truncate
            BEFORE TRUNCATE ON finance.account
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();
        """)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP TRIGGER IF EXISTS trg_account_block_truncate ON finance.account;")

    op.execute("DROP TRIGGER IF EXISTS trg_account_block_delete ON finance.account;")

    op.execute("DROP FUNCTION IF EXISTS finance.block_delete_truncate();")
