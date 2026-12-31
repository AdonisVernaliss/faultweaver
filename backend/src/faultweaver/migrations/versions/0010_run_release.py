"""Attach optional release labels to saved test runs."""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("test_suite_runs", sa.Column("release_label", sa.String(80), nullable=True))


def downgrade() -> None:
    op.drop_column("test_suite_runs", "release_label")
