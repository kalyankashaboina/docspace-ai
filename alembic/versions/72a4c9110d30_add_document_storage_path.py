"""add document storage path

Revision ID: 72a4c9110d30
Revises: 6c077e53747a
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "72a4c9110d30"
down_revision: Union[str, Sequence[str], None] = "6c077e53747a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "documents",
        sa.Column("storage_path", sa.String(length=1024), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("documents", "storage_path")
