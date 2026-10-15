"""
mapping menu
"""

from sqlalchemy.dialects.postgresql import JSONB

from server import db


class Menu(db.Model):
    """
    Menu de navigation, enregistré d'un bloc tel que l'éditeur le produit.

    `contenu` est une liste d'éléments {type: "link", label, target, open_ext,
    icone?, description?, notice?}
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
