
"""convert document columns to enums

Revision ID: 542752acfd66
Revises: cf1a57ec1210
Create Date: 2026-10-16 10:14:11.541840
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "542752acfd66"
down_revision: Union[str, Sequence[str], None] = "cf1a57ec1210"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Define PostgreSQL enum types
    document_source_type = sa.Enum(
        "file",
        "url",
        "text",
        name="document_source_type",
    )

    document_status = sa.Enum(
        "active",
        "archived",
        name="document_status",
    )

    # Create enum types before altering columns
    document_source_type.create(op.get_bind(), checkfirst=True)
    document_status.create(op.get_bind(), checkfirst=True)

    # Drop existing VARCHAR defaults before type conversion
    op.alter_column(
        "documents",
        "source_type",
        existing_type=sa.String(length=20),
        server_default=None,
        existing_nullable=False,
    )

    op.alter_column(
        "documents",
        "status",
        existing_type=sa.String(length=20),
        server_default=None,
        existing_nullable=False,
    )

    # Convert source_type from VARCHAR to PostgreSQL enum
    op.alter_column(
        "documents",
        "source_type",
        existing_type=sa.String(length=20),
        type_=document_source_type,
        postgresql_using="source_type::text::document_source_type",
        existing_nullable=False,
    )

    # Convert status from VARCHAR to PostgreSQL enum
    op.alter_column(
        "documents",
        "status",
        existing_type=sa.String(length=20),
        type_=document_status,
        postgresql_using="status::text::document_status",
        existing_nullable=False,
    )

    # Restore defaults using PostgreSQL enum types
    op.alter_column(
        "documents",
        "source_type",
        server_default=sa.text("'file'::document_source_type"),
        existing_nullable=False,
    )

    op.alter_column(
        "documents",
        "status",
        server_default=sa.text("'active'::document_status"),
        existing_nullable=False,
    )


def downgrade() -> None:
    # Remove enum defaults before converting columns back to VARCHAR
    op.alter_column(
        "documents",
        "source_type",
        server_default=None,
        existing_nullable=False,
    )

    op.alter_column(
        "documents",
        "status",
        server_default=None,
        existing_nullable=False,
    )

    # Convert source_type back to VARCHAR
    op.alter_column(
        "documents",
        "source_type",
        existing_type=sa.Enum(
            "file",
            "url",
            "text",
            name="document_source_type",
        ),
        type_=sa.String(length=20),
        postgresql_using="source_type::text",
        existing_nullable=False,
    )

    # Convert status back to VARCHAR
    op.alter_column(
        "documents",
        "status",
        existing_type=sa.Enum(
            "active",
            "archived",
            name="document_status",
        ),
        type_=sa.String(length=20),
        postgresql_using="status::text",
        existing_nullable=False,
    )

    # Restore original VARCHAR defaults
    op.alter_column(
        "documents",
        "source_type",
        server_default=sa.text("'file'::character varying"),
        existing_nullable=False,
    )

    op.alter_column(
        "documents",
        "status",
        server_default=sa.text("'active'::character varying"),
        existing_nullable=False,
    )

    # Drop enum types after converting columns back
    sa.Enum(name="document_status").drop(
        op.get_bind(),
        checkfirst=True,
    )

    sa.Enum(name="document_source_type").drop(
        op.get_bind(),
        checkfirst=True,
    )
