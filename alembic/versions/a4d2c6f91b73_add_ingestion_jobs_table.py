"""add ingestion jobs table

Revision ID: a4d2c6f91b73
Revises: 8691004da9d8
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "a4d2c6f91b73"
down_revision: Union[str, Sequence[str], None] = "8691004da9d8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ingestion_jobs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("document_id", sa.UUID(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="queued",
            nullable=False,
        ),
        sa.Column(
            "stage",
            sa.String(length=32),
            server_default="queued",
            nullable=False,
        ),
        sa.Column(
            "processed_units",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column("total_units", sa.Integer(), nullable=True),
        sa.Column(
            "processed_chunks",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "indexed_chunks",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "retry_count",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("document_version", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_ingestion_jobs_document_id",
        "ingestion_jobs",
        ["document_id"],
    )
    op.create_index(
        "ix_ingestion_jobs_status",
        "ingestion_jobs",
        ["status"],
    )
    op.create_index(
        "ix_ingestion_jobs_document_status",
        "ingestion_jobs",
        ["document_id", "status"],
    )
    op.create_index(
        "ix_ingestion_jobs_status_created_at",
        "ingestion_jobs",
        ["status", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_ingestion_jobs_status_created_at",
        table_name="ingestion_jobs",
    )
    op.drop_index(
        "ix_ingestion_jobs_document_status",
        table_name="ingestion_jobs",
    )
    op.drop_index(
        "ix_ingestion_jobs_status",
        table_name="ingestion_jobs",
    )
    op.drop_index(
        "ix_ingestion_jobs_document_id",
        table_name="ingestion_jobs",
    )
    op.drop_table("ingestion_jobs")
