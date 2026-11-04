"""
mapping bannières
"""

from server import db

# dossier des images, dans <UPLOAD_DIR> (nom réservé aux pages, voir SLUGS_RESERVES)
DOSSIER = "bannieres"


class Banniere(db.Model):
    """
    Image du bandeau en tête du site. Les bannières actives se relaient, une
    par jour, tirée au hasard (voir routes.py). Le fichier est
    rangé dans `<UPLOAD_DIR>/bannieres/`.
    """
    __tablename__ = "banniere"
    id = db.Column(db.Integer, primary_key=True)
    # nom du fichier dans <UPLOAD_DIR>/bannieres/
    fichier = db.Column(db.Unicode(255), nullable=False)
    # ordre d'affichage dans la liste de gestion (ordre d'ajout)
    position = db.Column(db.Integer, nullable=False, server_default="0")
    # une bannière inactive n'est plus affichée
    active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())
    # partie de l'image gardée par le bandeau, très étiré : 0 le haut, 100 le bas
    cadrage = db.Column(db.Integer, nullable=False, default=50, server_default="50")
    auteur = db.Column(db.Unicode(150))
    date_creation = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
