"""contenu des pages et des brèves en HTML

Le contenu était rédigé en Markdown et converti à l'affichage ; il est
désormais rédigé avec un éditeur visuel et enregistré en HTML. Cette migration
convertit le contenu déjà en base (pages, anciennes versions, brèves). Le
schéma ne change pas : l'analyseur plein texte de PostgreSQL ignore les
balises, les colonnes `recherche` restent donc valables.

Revision ID: b7c1d94e52a0
Revises: e42e62ab6efb
Create Date: 2026-10-07 18:05:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'b7c1d94e52a0'
down_revision: Union[str, None] = 'e42e62ab6efb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLES = ("page", "page_revision", "breve")


def upgrade() -> None:
    conn = op.get_bind()
    for table in TABLES:
        lignes = conn.execute(sa.text("SELECT id, contenu FROM %s" % table)).all()
        if not lignes:
            continue
        # importé seulement s'il y a du contenu à convertir : une base neuve
        # n'a pas besoin de la bibliothèque Markdown. Un contenu déjà en HTML
        # traverse la conversion sans changement.
        import markdown
        for ident, contenu in lignes:
            html = markdown.markdown(
                contenu or "", extensions=["tables", "fenced_code"]).strip() + "\n"
            if html != contenu:
                conn.execute(
                    sa.text("UPDATE %s SET contenu = :contenu WHERE id = :id" % table),
                    {"contenu": html, "id": ident})


def downgrade() -> None:
    # sans retour : le Markdown d'origine n'est pas conservé (il reste dans les
    # fichiers de l'ancienne application, repris par import_ancien_contenu.py)
    pass
