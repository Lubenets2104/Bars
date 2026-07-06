"""add sources column to chat_messages

Revision ID: 01915ffbc7fd
Revises: 7df2a17c1e30
Create Date: 2026-07-02 18:17:06.571708

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '01915ffbc7fd'
down_revision: Union[str, Sequence[str], None] = '7df2a17c1e30'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('chat_messages', sa.Column('sources', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('chat_messages', 'sources')
