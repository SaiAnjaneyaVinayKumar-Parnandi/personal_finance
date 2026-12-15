"""protect sub_category from delete and truncate

Revision ID: f876fde54cfb
Revises: 331decd10a96
Create Date: 2026-12-15 07:45:18.649144

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f876fde54cfb"
down_revision: Union[str, Sequence[str], None] = "331decd10a96"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("""CREATE TRIGGER trg_sub_category_block_delete
            BEFORE DELETE ON finance.sub_category
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();
            """)

    op.execute("""CREATE TRIGGER trg_sub_category_block_truncate
            BEFORE TRUNCATE ON finance.sub_category
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();""")


def downgrade() -> None:
    """Downgrade schema."""

    op.execute(
        "DROP TRIGGER IF EXISTS trg_sub_category_block_truncate ON finance.sub_category;"
    )

    op.execute(
        "DROP TRIGGER IF EXISTS trg_sub_category_block_delete ON finance.sub_category;"
    )
