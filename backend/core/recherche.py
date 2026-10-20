"""
Index plein texte commun aux modèles cherchables (pages, brèves)
"""

from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import declared_attr

from server import db

# configuration plein texte (français sans accents, créée par la migration
# f1c7a2e9d4b3) : colonnes, requêtes et extraits doivent utiliser la même
CONFIG = "french_unaccent"


class Recherchable:
    """
    Mixin des modèles ayant des colonnes `titre` et `contenu` : ajoute la
    colonne `recherche` et son index GIN `ix_<table>_recherche`.

    La colonne est calculée par PostgreSQL (le titre pèse plus que le contenu ;
    l'analyseur de texte ignore les balises HTML) : ne jamais y écrire, et
    l'exclure des schémas.
    """

    @declared_attr
    def recherche(cls):
        return db.Column(
            TSVECTOR,
            db.Computed(
                f"setweight(to_tsvector('{CONFIG}', coalesce(titre, '')), 'A') || "
                f"setweight(to_tsvector('{CONFIG}', coalesce(contenu, '')), 'B')",
                persisted=True))

    @declared_attr.directive
    def __table_args__(cls):
        return (
            db.Index(f"ix_{cls.__tablename__}_recherche", "recherche",
                     postgresql_using="gin"),
        )
