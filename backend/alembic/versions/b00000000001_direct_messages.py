"""create direct_messages table

Revision ID: b00000000001_direct_messages
Revises: a00000000001_seed_users
Create Date: 2026-07-02 19:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'b00000000001_direct_messages'
down_revision: Union[str, Sequence[str], None] = 'a00000000001_seed_users'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'direct_messages',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('from_user_id', sa.String(64),
                  sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('to_user_id', sa.String(64),
                  sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('is_read', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_direct_messages_from_user', 'direct_messages', ['from_user_id'])
    op.create_index('ix_direct_messages_to_user', 'direct_messages', ['to_user_id'])
    op.create_index('ix_direct_messages_created_at', 'direct_messages', ['created_at'])


def downgrade() -> None:
    op.drop_table('direct_messages')
