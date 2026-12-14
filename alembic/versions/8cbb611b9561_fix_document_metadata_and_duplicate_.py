"""fix document metadata and duplicate constraint

Revision ID: 8cbb611b9561
Revises: 8c41771ba029
Create Date: 2026-10-01 09:48:32.332301
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8cbb611b9561"
down_revision: Union[str, Sequence[str], None] = "8c41771ba029"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "documents",
        "document_data",
        existing_type=sa.Text(),
        type_=sa.JSON(),
        existing_nullable=True,
        postgresql_using="document_data::json",
    )

    op.drop_constraint(
        "uq_documents_user_content_hash",
        "documents",
        type_="unique",
    )

def downgrade() -> None:
    pass