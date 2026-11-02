"""
mapping brèves
"""

from server import db
from core.recherche import Recherchable


class Breve(Recherchable, db.Model):
    """
    Brève (actualité courte), publiée sur l'accueil.
    """
    __tablename__ = "breve"
    id = db.Column(db.Integer, primary_key=True)
    # facultatif : chaîne vide pour une brève sans titre
    titre = db.Column(db.Unicode(255), nullable=False)
    # HTML produit par l'éditeur visuel
    contenu = db.Column(db.UnicodeText, nullable=False, server_default="")
    # auteur : nom affiché, et login LDAP qui seul fait foi (« Mes brèves »,
    # désarchivage)
    auteur = db.Column(db.Unicode(150))
    login = db.Column(db.Unicode(100), index=True)
    date_publication = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=db.func.now(),
        index=True)
    # une brève archivée n'est plus affichée nulle part, mais reste en base
    archivee = db.Column(
        db.Boolean, nullable=False, default=False, server_default=db.false())

    def modifiable_par(self, user):
        """
        Vrai si `user` (AuthUser) peut modifier ou désarchiver la brève : son
        auteur (reconnu par le login, jamais par le nom) ou un administrateur.
        """
        return user.is_admin or (self.login is not None and self.login == user.login)
