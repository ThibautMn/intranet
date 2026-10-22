"""
routes bannières

Le bandeau en tête du site change d'image chaque jour, tirée au hasard parmi
les bannières actives : elles sont mélangées à chaque cycle (autant de jours
que de bannières), si bien que chacune passe une fois par cycle. Le tirage ne
dépend que de la date et de la liste : tout le monde voit la même image dans
la journée. Sans bannière active, le front garde son image par défaut.
"""

import datetime
import os
import random
from zoneinfo import ZoneInfo

from flask import Blueprint, abort, g, request

from server import db
from core.auth.utils import check_auth
from core.utils import dossier_upload, enregistre_image, register_module
from .models import Banniere
from .schemas import BanniereSchema

routes = Blueprint("bannieres", __name__)

register_module("/bannieres", routes)

# le changement d'image se fait à minuit, heure française
FUSEAU = ZoneInfo("Europe/Paris")
# dossier des images, dans <UPLOAD_DIR> (nom réservé aux pages, voir SLUGS_RESERVES)
DOSSIER = "bannieres"


def _entier(valeur):
    """un int JSON (bool est une sous-classe d'int en Python)"""
    return isinstance(valeur, int) and not isinstance(valeur, bool)


def _du_jour():
    """
    Bannière active à montrer aujourd'hui, ou None s'il n'y en a pas
    """
    actives = db.session.scalars(
        db.select(Banniere).where(Banniere.active.is_(True)).order_by(Banniere.id)).all()
    if not actives:
        return None
    jour = datetime.datetime.now(FUSEAU).date().toordinal()
    cycle, rang = divmod(jour, len(actives))
    random.Random(cycle).shuffle(actives)
    return actives[rang]


@routes.route("/du-jour", methods=["GET"])
@check_auth()
def get_banniere_du_jour():
    """
    Bannière du jour.

    Retour : {"banniere": bannière ou null}
    """
    banniere = _du_jour()
    return {"banniere": BanniereSchema().dump(banniere) if banniere is not None else None}


@routes.route("", methods=["GET"])
@check_auth()
def get_bannieres():
    """
    Toutes les bannières, actives ou non, de la plus ancienne à la plus récente.

    Retour : {"bannieres": list, "du_jour": id de la bannière du jour ou null}
    """
    bannieres = db.session.scalars(
        db.select(Banniere).order_by(Banniere.position, Banniere.id)).all()
    du_jour = _du_jour()
    return {
        "bannieres": BanniereSchema(many=True).dump(bannieres),
        "du_jour": du_jour.id if du_jour is not None else None,
    }


@routes.route("", methods=["POST"])
@check_auth()
def add_banniere():
    """
    Ajoute une bannière, à partir d'une
    image téléversée (champ de formulaire `fichier`).

    Retour : 201 la bannière ; 400 {"err": "invalid file"} si ce n'est pas une image
    """
    image = enregistre_image(request.files.get("fichier"), DOSSIER)
    if image is None:
        abort(400, "invalid file")
    derniere = db.session.scalar(db.select(db.func.max(Banniere.position))) or 0
    banniere = Banniere(fichier=image["nom"], position=derniere + 1, auteur=g.user.name)
    db.session.add(banniere)
    db.session.commit()
    return BanniereSchema().dump(banniere), 201


@routes.route("/<int:id_banniere>", methods=["PUT"])
@check_auth()
def update_banniere(id_banniere):
    """
    Active ou désactive une bannière, ou change son cadrage.

    Données attendues : {"active": bool?, "cadrage": int (0 à 100)?}
    Retour : la bannière ; 400 {"err": "invalid data"}
    """
    banniere = db.get_or_404(Banniere, id_banniere, description="not found")
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "invalid data")
    active = data.get("active", banniere.active)
    cadrage = data.get("cadrage", banniere.cadrage)
    if not isinstance(active, bool) or not _entier(cadrage) or not 0 <= cadrage <= 100:
        abort(400, "invalid data")
    banniere.active, banniere.cadrage = active, cadrage
    db.session.commit()
    return BanniereSchema().dump(banniere)


@routes.route("/<int:id_banniere>", methods=["DELETE"])
@check_auth()
def delete_banniere(id_banniere):
    """
    Supprime une bannière et son image.
    """
    banniere = db.get_or_404(Banniere, id_banniere, description="not found")
    chemin = dossier_upload(DOSSIER, banniere.fichier)
    db.session.delete(banniere)
    db.session.commit()
    if os.path.isfile(chemin):
        os.remove(chemin)
    return {"id": id_banniere}
