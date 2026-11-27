"""login Google, dono dos datasets e comentários

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-26

Spec 0059. A senha deixa de existir (`hashed_password` é removida). O modo
batch do Alembic é necessário porque o SQLite não altera constraints direto.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("google_sub", sa.String(length=255), nullable=True))
        batch.add_column(
            sa.Column("name", sa.String(length=255), nullable=False, server_default="")
        )
        batch.add_column(sa.Column("picture", sa.String(length=1024), nullable=True))
        batch.drop_column("hashed_password")
        batch.create_index("ix_users_google_sub", ["google_sub"], unique=True)

    with op.batch_alter_table("datasets") as batch:
        batch.add_column(sa.Column("owner_id", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("description", sa.Text(), nullable=False, server_default=""))
        batch.create_foreign_key("fk_datasets_owner_id_users", "users", ["owner_id"], ["id"])
        batch.create_index("ix_datasets_owner_id", ["owner_id"])

    with op.batch_alter_table("export_presets") as batch:
        batch.add_column(sa.Column("user_id", sa.Integer(), nullable=True))
        batch.create_foreign_key("fk_export_presets_user_id_users", "users", ["user_id"], ["id"])
        batch.create_index("ix_export_presets_user_id", ["user_id"])

    op.create_table(
        "dataset_comments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dataset_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_dataset_comments_dataset_id", "dataset_comments", ["dataset_id"])


def downgrade() -> None:
    op.drop_index("ix_dataset_comments_dataset_id", table_name="dataset_comments")
    op.drop_table("dataset_comments")

    with op.batch_alter_table("export_presets") as batch:
        batch.drop_index("ix_export_presets_user_id")
        batch.drop_constraint("fk_export_presets_user_id_users", type_="foreignkey")
        batch.drop_column("user_id")

    with op.batch_alter_table("datasets") as batch:
        batch.drop_index("ix_datasets_owner_id")
        batch.drop_constraint("fk_datasets_owner_id_users", type_="foreignkey")
        batch.drop_column("description")
        batch.drop_column("owner_id")

    with op.batch_alter_table("users") as batch:
        batch.drop_index("ix_users_google_sub")
        batch.add_column(
            sa.Column("hashed_password", sa.String(length=255), nullable=False, server_default="")
        )
        batch.drop_column("picture")
        batch.drop_column("name")
        batch.drop_column("google_sub")
