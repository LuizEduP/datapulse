"""baseline inicial da estrutura

Revision ID: 0001
Revises:
Create Date: 2026-09-24

A primeira migração é vazia de propósito: ela valida que o Alembic
está configurado e cria a tabela `alembic_version`. As próximas
migrações (ex.: tabela de usuários na Spec 0004) partem daqui.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
