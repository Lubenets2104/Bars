"""create onboardai mvp tables

Revision ID: 2b7c9d1a44f0
Revises: 1428aa3bbca6
Create Date: 2026-06-28 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '2b7c9d1a44f0'
down_revision: Union[str, Sequence[str], None] = '1428aa3bbca6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'departments',
        sa.Column('id', sa.String(length=64), primary_key=True),
        sa.Column('name', sa.String(length=128), nullable=False),
        sa.Column('code', sa.String(length=32), nullable=False, unique=True),
    )
    op.create_table(
        'roles',
        sa.Column('id', sa.String(length=64), primary_key=True),
        sa.Column('code', sa.String(length=64), nullable=False, unique=True),
        sa.Column('name', sa.String(length=128), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
    )
    op.create_table(
        'users',
        sa.Column('id', sa.String(length=64), primary_key=True),
        sa.Column('name', sa.String(length=160), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False, unique=True),
        sa.Column('role_code', sa.String(length=64), nullable=False),
        sa.Column('role_label', sa.String(length=128), nullable=False),
        sa.Column('department_id', sa.String(length=64), sa.ForeignKey('departments.id'), nullable=False),
        sa.Column('position', sa.String(length=160), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
    )
    op.create_table(
        'folders',
        sa.Column('id', sa.String(length=64), primary_key=True),
        sa.Column('name', sa.String(length=160), nullable=False),
        sa.Column('parent_id', sa.String(length=64), sa.ForeignKey('folders.id'), nullable=True),
        sa.Column('scope', sa.String(length=32), nullable=False),
        sa.Column('owner_id', sa.String(length=64), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('is_seed', sa.Boolean(), nullable=False, server_default=sa.text('false')),
    )
    op.create_table(
        'documents',
        sa.Column('id', sa.String(length=64), primary_key=True),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('kind', sa.String(length=32), nullable=False),
        sa.Column('extension', sa.String(length=32), nullable=False),
        sa.Column('mime_type', sa.String(length=128), nullable=False),
        sa.Column('size', sa.Integer(), nullable=False),
        sa.Column('folder_id', sa.String(length=64), sa.ForeignKey('folders.id'), nullable=False),
        sa.Column('scope', sa.String(length=32), nullable=False),
        sa.Column('owner_id', sa.String(length=64), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('access', sa.String(length=32), nullable=False),
        sa.Column('stored_name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        'document_access',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('document_id', sa.String(length=64), sa.ForeignKey('documents.id'), nullable=False),
        sa.Column('user_id', sa.String(length=64), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('access_level', sa.String(length=32), nullable=False, server_default='read'),
    )
    op.create_table(
        'notifications',
        sa.Column('id', sa.String(length=64), primary_key=True),
        sa.Column('user_id', sa.String(length=64), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('type', sa.String(length=64), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('file_id', sa.String(length=64), nullable=True),
        sa.Column('is_read', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        'chat_messages',
        sa.Column('id', sa.String(length=64), primary_key=True),
        sa.Column('user_id', sa.String(length=64), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('role', sa.String(length=32), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table('chat_messages')
    op.drop_table('notifications')
    op.drop_table('document_access')
    op.drop_table('documents')
    op.drop_table('folders')
    op.drop_table('users')
    op.drop_table('roles')
    op.drop_table('departments')
