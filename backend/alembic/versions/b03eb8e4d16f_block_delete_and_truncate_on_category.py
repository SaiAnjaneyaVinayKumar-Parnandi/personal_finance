"""block delete and truncate on category

Revision ID: b03eb8e4d16f
Revises: c6ad8148ec9d
Create Date: 2026-12-13 20:06:39.534216

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b03eb8e4d16f"
down_revision: Union[str, Sequence[str], None] = "c6ad8148ec9d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("""CREATE TRIGGER trg_category_block_delete
            BEFORE DELETE ON finance.category
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();
            """)

    op.execute("""CREATE TRIGGER trg_category_block_truncate
            BEFORE TRUNCATE ON finance.category
            FOR EACH STATEMENT
            EXECUTE FUNCTION finance.block_delete_truncate();""")


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        "DROP TRIGGER IF EXISTS trg_category_block_truncate ON finance.category;"
    )

    op.execute("DROP TRIGGER IF EXISTS trg_category_block_delete ON finance.category;")
