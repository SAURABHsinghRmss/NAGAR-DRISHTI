"""Add persistent incident workflow status.

Revision ID: 9f2c1a4d7b30
Revises: 7eb115524e5e
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "9f2c1a4d7b30"
down_revision: Union[str, Sequence[str], None] = "7eb115524e5e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "incidents",
        sa.Column("status", sa.String(), nullable=False, server_default="OPEN"),
    )
    op.create_index("ix_incidents_status", "incidents", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_incidents_status", table_name="incidents")
    op.drop_column("incidents", "status")
