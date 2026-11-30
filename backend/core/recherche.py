"""
Index plein texte commun aux modèles cherchables (pages, brèves)
"""

from sqlalchemy.dialects.postgresql import TSQUERY, TSVECTOR
from sqlalchemy.orm import declared_attr

from server import db

# configurations plein texte, sans accents toutes les deux :
# - CONFIG : mots réduits à leur racine française (créée par la migration
#   f1c7a2e9d4b3), pour trouver pluriels, conjugaisons…
# - CONFIG_MOTS : mots entiers (migration b4e19d7c60a2), pour trouver un mot
#   à partir de son début
CONFIG = "french_unaccent"
CONFIG_MOTS = "simple_unaccent"

# un mot dans la forme texte d'une requête (les apostrophes y sont doublées)
MOT = "'(?:[^']|'')+'"


def _en_prefixes(requete):
    """La même requête, chacun de ses mots valant aussi comme début de mot."""
    forme = db.func.regexp_replace(
        db.cast(requete, db.Text), f"({MOT})", r"\1:*", "g")
    # conversion directe : les mots, déjà normalisés, ne le sont pas à nouveau
    return db.cast(forme, TSQUERY)


def _terme(saisi):
    """
    Requête d'un mot saisi : début de sa racine ou début d'un mot entier. Un
    mot vide (« de », « le »…) est ignoré ; un mot exclu (-mot) l'est en mot
    entier seulement.
    """
    racine = db.func.websearch_to_tsquery(CONFIG, saisi)
    if saisi.startswith("-"):
        return racine
    mots = db.func.websearch_to_tsquery(CONFIG_MOTS, saisi)
    return db.case(
        (db.func.numnode(racine) == 0, racine),
        else_=_en_prefixes(racine).op("||")(_en_prefixes(mots)))


def requete_recherche(saisie):
    """
    Requête plein texte d'une saisie, où chaque mot vaut aussi comme début de
    mot (« vss » trouve « vsst »). La syntaxe de `websearch_to_tsquery` est
    conservée ; une saisie avec guillemets (expression exacte) est cherchée en
    mots entiers.

    Retour : (requête, configuration à employer pour les extraits)
    """
    if '"' in saisie:
        return db.func.websearch_to_tsquery(CONFIG, saisie), CONFIG
    # alternatives séparées par OR, chacune réunissant les mots à trouver tous
    alternatives = [[]]
    for saisi in saisie.split():
        if saisi.lower() == "or":
            alternatives.append([])
        else:
            alternatives[-1].append(_terme(saisi))
    requete = None
    for termes in filter(None, alternatives):
        tous = termes[0]
        for terme in termes[1:]:
            tous = tous.op("&&")(terme)
        requete = tous if requete is None else requete.op("||")(tous)
    if requete is None:
        requete = db.func.websearch_to_tsquery(CONFIG, "")
    # les extraits sont découpés en mots entiers, pour surligner les mots
    # trouvés par leur début
    return requete, CONFIG_MOTS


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
                " || ".join(
                    f"setweight(to_tsvector('{config}', coalesce({colonne}, '')), '{poids}')"
                    for config in (CONFIG, CONFIG_MOTS)
                    for colonne, poids in (("titre", "A"), ("contenu", "B"))),
                persisted=True))

    @declared_attr.directive
    def __table_args__(cls):
        return (
            db.Index(f"ix_{cls.__tablename__}_recherche", "recherche",
                     postgresql_using="gin"),
        )
