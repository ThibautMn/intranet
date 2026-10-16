"""limite des revisions de page

Supprime les révisions au-delà des MAX_REVISIONS plus récentes de chaque page.

Revision ID: d3a9f61c2b07
Revises: c8b5e3d3b6db
Create Date: 2026-10-16 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd3a9f61c2b07'
down_revision: Union[str, None] = 'c8b5e3d3b6db'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# valeur de modules.pages.models.MAX_REVISIONS au moment de la migration
MAX_REVISIONS = 5


def upgrade() -> None:
    op.execute(sa.text(
        """
        DELETE FROM page_revision
        WHERE id IN (
            SELECT id FROM (
                SELECT id, row_number() OVER (
                    PARTITION BY page_id ORDER BY date DESC, id DESC) AS rang
                FROM page_revision
            ) r
            WHERE rang > :max
        )
        """).bindparams(max=MAX_REVISIONS))


def downgrade() -> None:
    # les révisions supprimées ne peuvent pas être restaurées
    pass
