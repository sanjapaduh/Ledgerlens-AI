"""enable pgvector1

Revision ID: c417040f102c
Revises: a3f7d66eaabc
Create Date: 2026-11-24 14:49:48.637266

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c417040f102c'
down_revision: Union[str, Sequence[str], None] = 'a3f7d66eaabc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS vector")