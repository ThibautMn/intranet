"""page modifiee par d'autres

Ajoute page.modifiee_par_autres, initialisée d'après ce que la base connaît :
auteur de la version courante, des révisions conservées ou des fichiers
différent de l'auteur de la création (un auteur inconnu compte comme un autre).

Revision ID: a5d8e2f3c1b9
Revises: f1c7a2e9d4b3
Create Date: 2026-10-16 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a5d8e2f3c1b9'
down_revision: Union[str, None] = 'f1c7a2e9d4b3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('page', sa.Column('modifiee_par_autres', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.execute(sa.text(
        """
        UPDATE page p SET modifiee_par_autres = true
        WHERE p.auteur_modification IS DISTINCT FROM p.auteur_creation
           OR EXISTS (
                SELECT 1 FROM page_revision r
                WHERE r.page_id = p.id
                  AND r.auteur IS DISTINCT FROM p.auteur_creation)
           OR EXISTS (
                SELECT 1 FROM page_fichier f
                WHERE f.page_id = p.id
                  AND f.auteur IS DISTINCT FROM p.auteur_creation)
        """))


def downgrade() -> None:
    op.drop_column('page', 'modifiee_par_autres')
