"""merchant block delete truncate

Revision ID: 5ceccb4d2fa2
Revises: a6b2be1b4aae
Create Date: 2026-12-18 18:06:36.263798

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5ceccb4d2fa2"
down_revision: Union[str, Sequence[str], None] = "a6b2be1b4aae"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("""
                CREATE TRIGGER trg_merchant_block_delete
                BEFORE DELETE ON finance.merchant
                FOR EACH STATEMENT
                EXECUTE FUNCTION finance.block_delete_truncate();
    """)

    op.execute("""
                CREATE TRIGGER trg_merchant_block_truncate
                BEFORE TRUNCATE ON finance.merchant
                FOR EACH STATEMENT
                EXECUTE FUNCTION finance.block_delete_truncate();
    """)


def downgrade() -> None:
    """Downgrade schema."""

    op.execute("DROP TRIGGER IF EXISTS trg_merchant_block_delete ON finance.merchant;")

    op.execute(
        "DROP TRIGGER IF EXISTS trg_merchant_block_truncate ON finance.merchant;"
    )
