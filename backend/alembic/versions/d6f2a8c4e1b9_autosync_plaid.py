"""Auto-sync Plaid: plaid_items (per-user Item, encrypted token, cursor, status),
plaid_sync_runs (batch log, unique per user + local day + tanda) and, on
recurring_subscriptions, last_charge_date + alive_check_at («¿sigue viva?»).

Misión 2026-12-17-autosync-plaid. Like every public table, the two new ones get RLS on with
zero policies (the backend connects as postgres; the frontend never reads them directly).

Revision ID: d6f2a8c4e1b9
Revises: a7d4e2c9f1b3
Create Date: 2026-12-17

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = 'd6f2a8c4e1b9'
down_revision: Union[str, None] = 'a2d5f8c3b917'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

UUID = sa.String(36).with_variant(postgresql.UUID(as_uuid=False), "postgresql")


def upgrade() -> None:
    op.create_table(
        'plaid_items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', UUID, nullable=False),
        sa.Column('item_id', sa.String(length=128), nullable=False),
        sa.Column('access_token_enc', sa.Text(), nullable=False),
        sa.Column('institution_name', sa.String(length=80), nullable=True),
        sa.Column('cursor', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=16), nullable=False, server_default='active'),
        sa.Column('last_error', sa.String(length=64), nullable=True),
        sa.Column('accounts_snapshot', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('last_synced_at', sa.DateTime(), nullable=True),
    )
    op.create_index('ix_plaid_items_user_id', 'plaid_items', ['user_id'])
    op.create_index('ix_plaid_items_item_id', 'plaid_items', ['item_id'], unique=True)

    op.create_table(
        'plaid_sync_runs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', UUID, nullable=False),
        sa.Column('local_date', sa.Date(), nullable=False),
        sa.Column('tanda', sa.String(length=8), nullable=False),
        sa.Column('status', sa.String(length=12), nullable=False, server_default='running'),
        sa.Column('started_at', sa.DateTime(), nullable=False),
        sa.Column('finished_at', sa.DateTime(), nullable=True),
        sa.Column('counts', sa.JSON(), nullable=False),
        sa.Column('errors', sa.JSON(), nullable=False),
        sa.UniqueConstraint('user_id', 'local_date', 'tanda', name='uq_plaid_sync_runs_batch'),
    )
    op.create_index('ix_plaid_sync_runs_user_id', 'plaid_sync_runs', ['user_id'])

    with op.batch_alter_table('recurring_subscriptions') as batch:
        batch.add_column(sa.Column('last_charge_date', sa.String(length=10), nullable=True))
        batch.add_column(sa.Column('alive_check_at', sa.String(length=10), nullable=True))

    if op.get_bind().dialect.name == "postgresql":
        op.execute('ALTER TABLE public.plaid_items ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE public.plaid_sync_runs ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    with op.batch_alter_table('recurring_subscriptions') as batch:
        batch.drop_column('alive_check_at')
        batch.drop_column('last_charge_date')
    op.drop_table('plaid_sync_runs')
    op.drop_table('plaid_items')
