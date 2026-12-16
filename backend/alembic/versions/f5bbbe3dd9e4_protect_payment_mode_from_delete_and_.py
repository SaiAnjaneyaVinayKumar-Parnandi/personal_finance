"""protect payment_mode from delete and truncate

Revision ID: f5bbbe3dd9e4
Revises: 643020e18946
Create Date: 2026-12-16 08:09:43.419672

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f5bbbe3dd9e4"
down_revision: Union[str, Sequence[str], None] = "643020e18946"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("""
                CREATE TRIGGER trg_payment_mode_block_delete
                BEFORE DELETE ON finance.payment_mode
                FOR EACH STATEMENT
                EXECUTE FUNCTION finance.block_delete_truncate();
                """)

    op.execute("""
            CREATE TRIGGER trg_payment_mode_block_truncate
            BEFORE TRUNCATE ON finance.payment_mode
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();""")


def downgrade() -> None:
    """Downgrade schema."""

    op.execute(
        "DROP TRIGGER IF EXISTS trg_payment_mode_block_truncate ON finance.payment_mode;"
    )

    op.execute(
        "DROP TRIGGER IF EXISTS trg_payment_mode_block_delete ON finance.payment_mode;"
    )
