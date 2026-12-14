"""add ingestion batch checkpoint

Revision ID: e4b7c9a13d20
Revises: 542752acfd66
Create Date: 2026-10-29 14:40:00
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "e4b7c9a13d20"
down_revision: Union[str, Sequence[str], None] = "542752acfd66"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "ingestion_jobs",
        sa.Column(
            "last_completed_batch",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("ingestion_jobs", "last_completed_batch")
