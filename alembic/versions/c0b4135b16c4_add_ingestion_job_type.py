"""add ingestion job type

Revision ID: c0b4135b16c4
Revises: a4d2c6f91b73
Create Date: 2026-10-07 11:14:56.377016

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c0b4135b16c4"
down_revision: Union[str, Sequence[str], None] = "a4d2c6f91b73"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "ingestion_jobs",
        sa.Column(
            "job_type",
            sa.String(length=32),
            server_default="ingest",
            nullable=False,
        ),
    )

    op.create_index(
        op.f("ix_ingestion_jobs_job_type"),
        "ingestion_jobs",
        ["job_type"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_ingestion_jobs_job_type"),
        table_name="ingestion_jobs",
    )

    op.drop_column(
        "ingestion_jobs",
        "job_type",
    )