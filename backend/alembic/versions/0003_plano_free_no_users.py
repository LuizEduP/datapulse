"""plano free no users

Revision ID: 0003
Revises: 0002
Create Date: 2026-09-25

Adiciona a coluna `plan` na tabela `users` para a Spec 0005 (cadastro).
Todo usuário novo começa no plano Free.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("plan", sa.String(length=20), nullable=False, server_default="free"),
    )


def downgrade() -> None:
    op.drop_column("users", "plan")
