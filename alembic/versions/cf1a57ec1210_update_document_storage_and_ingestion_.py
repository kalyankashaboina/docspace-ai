
"""update document storage and ingestion progress

Revision ID: cf1a57ec1210
Revises: 72a4c9110d30
Create Date: 2026-10-16 06:46:20.833521
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "cf1a57ec1210"
down_revision: Union[str, Sequence[str], None] = "72a4c9110d30"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Remove legacy file storage from the documents table.
    op.drop_column("documents", "file_data")

    # Track the total number of pages in a document.
    op.add_column(
        "ingestion_jobs",
        sa.Column("total_pages", sa.Integer(), nullable=True),
    )

    # Track how many pages have been processed.
    op.add_column(
        "ingestion_jobs",
        sa.Column(
            "processed_pages",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )


def downgrade() -> None:
    # Remove page progress fields.
    op.drop_column("ingestion_jobs", "processed_pages")
    op.drop_column("ingestion_jobs", "total_pages")

    # Restore the legacy column structure.
    # Previously stored file bytes cannot be recovered by this migration.
    op.add_column(
        "documents",
        sa.Column("file_data", sa.LargeBinary(), nullable=True),
    )
