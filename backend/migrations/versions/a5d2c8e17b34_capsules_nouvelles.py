"""capsules nouvelles montrées à tous le lendemain

Revision ID: a5d2c8e17b34
Revises: 9c4e7b2a1f05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'a5d2c8e17b34'
down_revision: Union[str, None] = '9c4e7b2a1f05'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('capsule', sa.Column('date_creation', sa.DateTime(timezone=True), nullable=True))
    op.execute("UPDATE capsule SET date_creation = date_modification")
    op.alter_column('capsule', 'date_creation', nullable=False, server_default=sa.func.now())
    op.add_column('capsule_suivi', sa.Column('nouvelle_id', sa.Integer(), nullable=True))
    op.add_column('capsule_suivi', sa.Column('vu_le', sa.DateTime(timezone=True), nullable=True))
    op.execute("UPDATE capsule_suivi SET vu_le = now()")


def downgrade() -> None:
    op.drop_column('capsule_suivi', 'vu_le')
    op.drop_column('capsule_suivi', 'nouvelle_id')
    op.drop_column('capsule', 'date_creation')
