"""
routes brèves
"""

import os
import re
import uuid

from flask import Blueprint, current_app, g, request
from werkzeug.utils import secure_filename

import config
from server import db
from core.auth.utils import check_auth
from core.contenu import render
from core.utils import register_module
from .models import Breve
from .schemas import BreveSchema

routes = Blueprint("breves", __name__)

register_module("/breves", routes)

RE_IMAGE = re.compile(r"\.(png|jpe?g|gif|webp|svg)$", re.IGNORECASE)


def _dump(breve):
    data = BreveSchema().dump(breve)
    data["html"] = render(breve.contenu)
    return data


def _get_breve(depot, id_breve):
    """
    Brève du dépôt, ou None si elle n'existe pas ou est archivée
    """
    breve = db.session.get(Breve, id_breve)
    if breve is None or breve.depot != depot or breve.archivee:
        return None
    return breve


def _saisie():
    """
    (titre, contenu) saisis, ou None s'ils sont invalides
    """
    data = request.get_json(silent=True) or {}
    titre, contenu = data.get("titre"), data.get("contenu")
    if not isinstance(titre, str) or not isinstance(contenu, str):
        return None
    titre = titre.strip()
    if not titre or len(titre) > 255:
        return None
    return titre, contenu.replace("\r\n", "\n").rstrip() + "\n"


@routes.route("/<depot>", methods=["GET"])
def get_breves(depot):
    """
    Brèves non archivées d'un dépôt, de la plus récente à la plus ancienne, avec leur version
    à afficher (`html`).

    Paramètres GET :
        limite (int) : nombre de brèves retournées (10 par défaut, 50 au plus)
        debut (int)  : nombre de brèves à sauter (pagination)

    Retour : {"total": int, "breves": list}
    """
    limite = min(max(request.args.get("limite", 10, type=int), 1), 50)
    debut = max(request.args.get("debut", 0, type=int), 0)
    filtre = db.and_(Breve.depot == depot, Breve.archivee.is_(False))
    total = db.session.scalar(
        db.select(db.func.count()).select_from(Breve).where(filtre))
    breves = db.session.scalars(
        db.select(Breve)
        .where(filtre)
        .order_by(Breve.date_publication.desc(), Breve.id.desc())
        .limit(limite)
        .offset(debut)).all()
    return {"total": total, "breves": [_dump(breve) for breve in breves]}


@routes.route("/<depot>/<int:id_breve>", methods=["GET"])
def get_breve(depot, id_breve):
    breve = _get_breve(depot, id_breve)
    if breve is None:
        return {"err": "not found"}, 404
    return _dump(breve)


@routes.route("/<depot>", methods=["POST"])
@check_auth()
def add_breve(depot):
    """
    Publie une brève dans le dépôt.

    Données attendues : {"titre": str, "contenu": str (HTML)}
    Retour : 201 la brève ; 400 {"err": "invalid data"}
    """
    saisie = _saisie()
    depot = depot.strip()
    if saisie is None or not depot or len(depot) > 50:
        return {"err": "invalid data"}, 400
    breve = Breve(depot=depot, titre=saisie[0], contenu=saisie[1], auteur=g.user.name)
    db.session.add(breve)
    db.session.commit()
    return _dump(breve), 201


@routes.route("/<depot>/<int:id_breve>", methods=["PUT"])
@check_auth()
def update_breve(depot, id_breve):
    """
    Modifie le titre et le contenu d'une brève ; son auteur et sa date de
    publication sont conservés.
    """
    breve = _get_breve(depot, id_breve)
    if breve is None:
        return {"err": "not found"}, 404
    saisie = _saisie()
    if saisie is None:
        return {"err": "invalid data"}, 400
    breve.titre, breve.contenu = saisie
    db.session.commit()
    return _dump(breve)


@routes.route("/<depot>/images", methods=["POST"])
@check_auth()
def add_image(depot):
    """
    Téléverse une image à insérer dans une brève (champ de formulaire
    `fichier`). Elle est rangée dans `<UPLOAD_DIR>/breves/<depot>/` (« breves »
    est un nom réservé : aucune page n'a ce dossier), sous un nom préfixé
    pour ne jamais remplacer l'image d'une autre brève. Les images ne sont pas
    suivies en base : elles restent si la brève est modifiée ou supprimée.

    Retour :
        200 {"nom": str, "url": str}
        400 {"err": "invalid file"} si ce n'est pas une image ou si le nom est inutilisable
    """
    envoi = request.files.get("fichier")
    nom = secure_filename(envoi.filename) if envoi and envoi.filename else ""
    if not RE_IMAGE.search(nom) or secure_filename(depot) != depot:
        return {"err": "invalid file"}, 400
    nom = "%s_%s" % (uuid.uuid4().hex[:8], nom)
    dossier = os.path.join(current_app.root_path, config.UPLOAD_DIR, "breves", depot)
    os.makedirs(dossier, exist_ok=True)
    envoi.save(os.path.join(dossier, nom))
    return {"nom": nom, "url": "/static/upload/breves/%s/%s" % (depot, nom)}


@routes.route("/<depot>/<int:id_breve>/archive", methods=["POST"])
@check_auth()
def archive_breve(depot, id_breve):
    """
    Archive une brève : elle n'est plus affichée nulle part (listes, lecture,
    recherche) mais reste en base.
    """
    breve = _get_breve(depot, id_breve)
    if breve is None:
        return {"err": "not found"}, 404
    breve.archivee = True
    db.session.commit()
    return {"id": id_breve}


@routes.route("/<depot>/<int:id_breve>", methods=["DELETE"])
@check_auth(groups=[])
def delete_breve(depot, id_breve):
    """
    Supprime une brève (administrateurs).
    """
    breve = _get_breve(depot, id_breve)
    if breve is None:
        return {"err": "not found"}, 404
    db.session.delete(breve)
    db.session.commit()
    return {"id": id_breve}
