"""add commitments table (one-time dated commitments)

Revision ID: a2d5f8c3b917
Revises: f3b8d2a6c514
Create Date: 2026-12-17

"""
from typing import Sequence, Tuple, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = 'a2d5f8c3b917'
down_revision: Union[str, Tuple[str, ...]] = ('f3b8d2a6c514', 'a7d4e2c9f1b3')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'commitments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.String(36).with_variant(postgresql.UUID(as_uuid=False), 'postgresql'),
                  nullable=False, index=True),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('amount', sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column('due_date', sa.Date(), nullable=False),
        sa.Column('account_id', sa.Integer(), nullable=True),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=12), nullable=False, server_default='pending'),
        sa.Column('matched_transaction_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
    )

    # Deny-by-default (rule from c4e8a1f7d2b6): RLS on, zero policies. Postgres-only.
    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE public.commitments ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_table('commitments')
