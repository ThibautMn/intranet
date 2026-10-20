"""
mapping brèves
"""

from server import db
from core.recherche import Recherchable


class Breve(Recherchable, db.Model):
    """
    Brève (actualité courte), publiée dans un dépôt.
    """
    __tablename__ = "breve"
    id = db.Column(db.Integer, primary_key=True)
    # fil dans lequel la brève est publiée : "index" (accueil) ou un service
    depot = db.Column(db.Unicode(50), nullable=False, index=True)
    titre = db.Column(db.Unicode(255), nullable=False)
    # HTML produit par l'éditeur visuel
    contenu = db.Column(db.UnicodeText, nullable=False, server_default="")
    auteur = db.Column(db.Unicode(150))
    date_publication = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=db.func.now(),
        index=True)
    # une brève archivée n'est plus affichée nulle part, mais reste en base
    archivee = db.Column(
        db.Boolean, nullable=False, default=False, server_default=db.false())
