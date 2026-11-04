"""
mapping menu
"""

from sqlalchemy.dialects.postgresql import ARRAY, JSONB

from server import db
from core.groupes import ReserveAuxGroupes
from core.utils import sans_accents


class Menu(db.Model):
    """
    Menu de navigation, enregistré d'un bloc tel que l'éditeur le produit.

    `contenu` est une liste d'éléments {type: "link", label, target, open_ext,
    icone?, description?, notice?, desactive?}
    ou {type: "group", label, columns: [[éléments]]}.
    """
    __tablename__ = "menu"
    id = db.Column(db.Integer, primary_key=True)
    # nom du menu (ex. "principal")
    code = db.Column(db.Unicode(50), nullable=False, unique=True)
    contenu = db.Column(JSONB, nullable=False)
    date_modification = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    auteur_modification = db.Column(db.Unicode(150))


class MenuPersonnel(db.Model):
    """
    Raccourcis personnels d'un utilisateur (bande « Applications personnelles »
    de l'accueil), visibles de lui seul.

    `contenu` est une liste de liens {type: "link", label, target, open_ext,
    icone?, description?, notice?, desactive?}.
    """
    __tablename__ = "menu_personnel"
    # identifiant LDAP de l'utilisateur
    login = db.Column(db.Unicode(150), primary_key=True)
    contenu = db.Column(JSONB, nullable=False)
    date_modification = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    # identifiants des applications par défaut (MenuDefaut) déjà ajoutées à
    # `contenu` : chacune ne l'est qu'une fois, l'utilisateur peut la retirer
    defauts_recus = db.Column(ARRAY(db.Integer), nullable=False, server_default="{}")


class MenuDefaut(ReserveAuxGroupes, db.Model):
    """
    Application par défaut, ajoutée une fois aux raccourcis personnels
    (MenuPersonnel) de chaque utilisateur concerné, à sa visite suivante.

    `lien` est un lien {type: "link", label, target, open_ext, icone?,
    description?, notice?}.
    """
    __tablename__ = "menu_defaut"
    id = db.Column(db.Integer, primary_key=True)
    position = db.Column(db.Integer, nullable=False, server_default="0")
    lien = db.Column(JSONB, nullable=False)


def _normalise(texte):
    return sans_accents(texte).strip().lower()


def liens_du_groupe(elements, label):
    """
    Liens du premier groupe de menu portant ce libellé (sans tenir compte de
    la casse ni des accents), cherché à n'importe quelle profondeur ; liste
    vide s'il n'y en a pas
    """
    for element in elements:
        if element.get("type") != "group":
            continue
        if _normalise(element.get("label", "")) == _normalise(label):
            return [lien for colonne in element["columns"] for lien in colonne if lien.get("type") == "link"]
        for colonne in element.get("columns", []):
            liens = liens_du_groupe(colonne, label)
            if liens:
                return liens
    return []


def parcourt_liens(elements):
    """
    Produit les liens (dicts de type "link") d'une liste d'éléments de menu, ou
    d'un lien seul, à toute profondeur (groupes, colonnes)
    """
    if isinstance(elements, list):
        for element in elements:
            yield from parcourt_liens(element)
    elif isinstance(elements, dict):
        if elements.get("type") == "link":
            yield elements
        yield from parcourt_liens(elements.get("columns"))
