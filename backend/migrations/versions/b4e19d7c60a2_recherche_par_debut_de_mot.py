"""recherche par début de mot

Crée la configuration plein texte `simple_unaccent` (mots entiers, sans accents)
et ajoute ses mots aux colonnes `recherche` de `page` et `breve`, à la suite des
racines `french_unaccent` : « formatio » trouve alors « formation », dont seule
la racine « format » était indexée.

Revision ID: b4e19d7c60a2
Revises: a5d2c8e17b34
Create Date: 2026-11-30 12:29:21.362196

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'b4e19d7c60a2'
down_revision: Union[str, None] = 'a5d2c8e17b34'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _recalcule(configs):
    """
    Remplace les colonnes générées `recherche` (une expression de colonne
    générée ne se modifie qu'à partir de PostgreSQL 17 : on la recrée).
    """
    expression = " || ".join(
        f"setweight(to_tsvector('{config}', coalesce({colonne}, '')), '{poids}')"
        for config in configs
        for colonne, poids in (("titre", "A"), ("contenu", "B")))
    for table in ("page", "breve"):
        op.drop_index(f"ix_{table}_recherche", table_name=table, postgresql_using="gin")
        op.drop_column(table, "recherche")
        op.add_column(table, sa.Column(
            "recherche", postgresql.TSVECTOR(),
            sa.Computed(expression, persisted=True), nullable=True))
        op.create_index(
            f"ix_{table}_recherche", table, ["recherche"], unique=False,
            postgresql_using="gin")


def upgrade() -> None:
    op.execute("CREATE TEXT SEARCH CONFIGURATION simple_unaccent (COPY = simple)")
    op.execute(
        "ALTER TEXT SEARCH CONFIGURATION simple_unaccent "
        "ALTER MAPPING FOR hword, hword_part, word WITH unaccent, simple")
    _recalcule(("french_unaccent", "simple_unaccent"))


def downgrade() -> None:
    _recalcule(("french_unaccent",))
    op.execute("DROP TEXT SEARCH CONFIGURATION simple_unaccent")
