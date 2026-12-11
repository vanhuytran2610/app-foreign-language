"""chỉ còn 2 vai trò: user | admin

Revision ID: b7c1d2e3f4a5
Revises: 00f6969e1f03
"""

from alembic import op

revision = "b7c1d2e3f4a5"
down_revision = "00f6969e1f03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE users SET role = 'user' WHERE role = 'learner'")
    op.execute("UPDATE users SET role = 'admin' WHERE role = 'editor'")  # giữ quyền cho biên tập viên cũ
    op.execute("UPDATE users SET role = 'user' WHERE role NOT IN ('user', 'admin')")
    op.alter_column("users", "role", server_default="user")
    op.create_check_constraint("ck_users_role", "users", "role IN ('user', 'admin')")


def downgrade() -> None:
    op.drop_constraint("ck_users_role", "users", type_="check")
    op.alter_column("users", "role", server_default=None)
    op.execute("UPDATE users SET role = 'learner' WHERE role = 'user'")
