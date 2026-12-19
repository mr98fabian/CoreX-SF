"""Notice families: user_settings.notify_plan / notify_progreso and push_log/email_log.family

Misión 2026-12-19-notif-familias (N3). The 1-a-day cap becomes one per family (plan = corte +
mision, progreso = celebracion + dia_paga). Both switches start ON, so existing users keep every
notice they get today. Existing log rows are backfilled from their kind so today's caps keep
counting right after the deploy. No new tables (RLS unchanged).

Revision ID: b3e7a9d2c5f1
Revises: d6f2a8c4e1b9
Create Date: 2026-12-19

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = 'b3e7a9d2c5f1'
down_revision: Union[str, None] = 'd6f2a8c4e1b9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

BACKFILL = "UPDATE {table} SET family = CASE WHEN kind IN ('corte', 'mision') THEN 'plan' ELSE 'progreso' END"


def upgrade() -> None:
    with op.batch_alter_table('user_settings') as batch:
        batch.add_column(sa.Column('notify_plan', sa.Boolean(), nullable=False, server_default=sa.true()))
        batch.add_column(sa.Column('notify_progreso', sa.Boolean(), nullable=False, server_default=sa.true()))
    for table in ('push_log', 'email_log'):
        with op.batch_alter_table(table) as batch:
            batch.add_column(sa.Column('family', sa.String(length=16), nullable=True))
        op.execute(BACKFILL.format(table=table))


def downgrade() -> None:
    for table in ('email_log', 'push_log'):
        with op.batch_alter_table(table) as batch:
            batch.drop_column('family')
    with op.batch_alter_table('user_settings') as batch:
        batch.drop_column('notify_progreso')
        batch.drop_column('notify_plan')
