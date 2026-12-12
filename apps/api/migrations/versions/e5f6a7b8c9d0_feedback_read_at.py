"""feedback.read_at: góp ý đã được admin đọc

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
"""

import sqlalchemy as sa
from alembic import op

revision = "e5f6a7b8c9d0"
down_revision = "d4e5f6a7b8c9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("feedback", sa.Column("read_at", sa.DateTime(timezone=True), nullable=True))
    # Góp ý đã được xử lý từ trước coi như đã đọc
    op.execute("UPDATE feedback SET read_at = updated_at WHERE status <> 'new'")


def downgrade() -> None:
    op.drop_column("feedback", "read_at")
