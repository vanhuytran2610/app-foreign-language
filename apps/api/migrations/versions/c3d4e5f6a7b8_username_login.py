"""đăng nhập bằng username thay cho email

Revision ID: c3d4e5f6a7b8
Revises: b7c1d2e3f4a5
"""

import sqlalchemy as sa
from alembic import op

revision = "c3d4e5f6a7b8"
down_revision = "b7c1d2e3f4a5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("username", sa.String(30), nullable=True))
    # Tài khoản cũ: username = phần trước @ của email (chỉ giữ ký tự hợp lệ), trùng thì thêm _<id>
    op.execute(r"""
        UPDATE users SET username = left(
            coalesce(nullif(trim(both '._' from regexp_replace(lower(split_part(email, '@', 1)), '[^a-z0-9_.]', '', 'g')), ''), 'user'),
            20)
    """)
    op.execute("""
        UPDATE users u SET username = left(u.username, 20) || '_' || u.id
        FROM (SELECT id, row_number() OVER (PARTITION BY username ORDER BY id) AS rn FROM users) d
        WHERE u.id = d.id AND (d.rn > 1 OR length(u.username) < 3)
    """)
    op.alter_column("users", "username", nullable=False)
    op.create_unique_constraint("uq_users_username", "users", ["username"])
    op.alter_column("users", "email", nullable=True)


def downgrade() -> None:
    op.execute("UPDATE users SET email = username || '@example.invalid' WHERE email IS NULL")
    op.alter_column("users", "email", nullable=False)
    op.drop_constraint("uq_users_username", "users", type_="unique")
    op.drop_column("users", "username")
