"""recherche sans accents

Crée la configuration plein texte `french_unaccent` (la configuration `french`
précédée du dictionnaire `unaccent` pour les mots non ASCII) et recalcule les
colonnes `recherche` de `page` et `breve` avec elle : « conge » trouve alors
« congé ». La casse était déjà ignorée par `to_tsvector`.

L'extension unaccent est « trusted » depuis PostgreSQL 13 : le propriétaire de
la base peut la créer sans être superutilisateur.

Revision ID: f1c7a2e9d4b3
Revises: d3a9f61c2b07
Create Date: 2026-10-16 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'f1c7a2e9d4b3'
down_revision: Union[str, None] = 'd3a9f61c2b07'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _recalcule(config):
    """
    Remplace les colonnes générées `recherche` (une expression de colonne
    générée ne se modifie qu'à partir de PostgreSQL 17 : on la recrée).
    """
    for table in ("page", "breve"):
        op.drop_index(f"ix_{table}_recherche", table_name=table, postgresql_using="gin")
        op.drop_column(table, "recherche")
        op.add_column(table, sa.Column(
            "recherche",
            postgresql.TSVECTOR(),
            sa.Computed(
                f"setweight(to_tsvector('{config}', coalesce(titre, '')), 'A') || "
                f"setweight(to_tsvector('{config}', coalesce(contenu, '')), 'B')",
                persisted=True),
            nullable=True))
        op.create_index(
            f"ix_{table}_recherche", table, ["recherche"], unique=False,
            postgresql_using="gin")


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")
    op.execute("CREATE TEXT SEARCH CONFIGURATION french_unaccent (COPY = french)")
    op.execute(
        "ALTER TEXT SEARCH CONFIGURATION french_unaccent "
        "ALTER MAPPING FOR hword, hword_part, word WITH unaccent, french_stem")
    _recalcule("french_unaccent")


def downgrade() -> None:
    _recalcule("french")
    op.execute("DROP TEXT SEARCH CONFIGURATION french_unaccent")
    # l'extension unaccent est laissée en place
