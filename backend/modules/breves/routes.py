"""
routes brèves
"""

from flask import Blueprint, abort, g, request

from server import db
from core.auth.utils import check_auth
from core.contenu import normalise
from core.utils import enregistre_image, register_module
from .models import Breve
from .schemas import BreveSchema

routes = Blueprint("breves", __name__)

register_module("/breves", routes)


def _get_breve_or_404(id_breve, archivee=False):
    """
    Brève ; 404 si elle n'existe pas ou est archivée (sauf avec `archivee`)
    """
    breve = db.session.get(Breve, id_breve)
    if breve is None or (breve.archivee and not archivee):
        abort(404, "not found")
    return breve


def _saisie():
    """
    (titre, contenu) saisis, ou None s'ils sont invalides ; le titre est
    facultatif (chaîne vide)
    """
    data = request.get_json(silent=True) or {}
    titre, contenu = data.get("titre"), data.get("contenu")
    if not isinstance(titre, str) or not isinstance(contenu, str):
        return None
    titre = titre.strip()
    if len(titre) > 255:
        return None
    return titre, normalise(contenu)


@routes.route("/mes-breves", methods=["GET"])
@check_auth()
def get_mes_breves():
    """
    Brèves publiées par l'utilisateur connecté (reconnu par son login), ou
    toutes les brèves pour un administrateur, archivées comprises, de la plus
    récente à la plus ancienne, sans leur contenu.

    Retour : list de {"id", "titre", "auteur", "date_publication", "archivee"}
    """
    requete = db.select(Breve).order_by(Breve.date_publication.desc(), Breve.id.desc())
    if not g.user.is_admin:
        requete = requete.where(Breve.login == g.user.login)
    breves = db.session.scalars(requete).all()
    return BreveSchema(
        many=True,
        only=("id", "titre", "auteur", "date_publication", "archivee")).dump(breves)


@routes.route("", methods=["GET"])
@check_auth()
def get_breves():
    """
    Brèves non archivées, de la plus récente à la plus ancienne, avec leur version
    à afficher (`html`).

    Paramètres GET :
        limite (int) : nombre de brèves retournées (10 par défaut, 50 au plus)
        debut (int)  : nombre de brèves à sauter (pagination)

    Retour : {"total": int, "breves": list}
    """
    limite = min(max(request.args.get("limite", 10, type=int), 1), 50)
    debut = max(request.args.get("debut", 0, type=int), 0)
    filtre = Breve.archivee.is_(False)
    total = db.session.scalar(
        db.select(db.func.count()).select_from(Breve).where(filtre))
    breves = db.session.scalars(
        db.select(Breve)
        .where(filtre)
        .order_by(Breve.date_publication.desc(), Breve.id.desc())
        .limit(limite)
        .offset(debut)).all()
    return {"total": total, "breves": BreveSchema(many=True).dump(breves)}


@routes.route("/<int:id_breve>", methods=["GET"])
@check_auth()
def get_breve(id_breve):
    breve = _get_breve_or_404(id_breve)
    return BreveSchema().dump(breve)


@routes.route("", methods=["POST"])
@check_auth()
def add_breve():
    """
    Publie une brève.

    Données attendues : {"titre": str (vide si pas de titre), "contenu": str (HTML)}
    Retour : 201 la brève ; 400 {"err": "invalid data"}
    """
    saisie = _saisie()
    if saisie is None:
        abort(400, "invalid data")
    breve = Breve(
        titre=saisie[0], contenu=saisie[1], auteur=g.user.name, login=g.user.login)
    db.session.add(breve)
    db.session.commit()
    return BreveSchema().dump(breve), 201


@routes.route("/<int:id_breve>", methods=["PUT"])
@check_auth()
def update_breve(id_breve):
    """
    Modifie le titre et le contenu d'une brève ; son auteur est conservé, sa
    date de publication passe à maintenant : la brève remonte en tête de liste.
    Réservé à son auteur et aux administrateurs (403 sinon).
    """
    breve = _get_breve_or_404(id_breve)
    if not breve.modifiable_par(g.user):
        abort(403, "forbidden")
    saisie = _saisie()
    if saisie is None:
        abort(400, "invalid data")
    breve.titre, breve.contenu = saisie
    breve.date_publication = db.func.now()
    db.session.commit()
    return BreveSchema().dump(breve)


@routes.route("/images", methods=["POST"])
@check_auth()
def add_image():
    """
    Téléverse une image à insérer dans une brève (champ de formulaire
    `fichier`). Elle est rangée dans `<UPLOAD_DIR>/breves/` (« breves » est
    un nom réservé : aucune page n'a ce dossier), sous un nom préfixé
    pour ne jamais remplacer l'image d'une autre brève. Les images ne sont pas
    suivies en base : elles restent si la brève est modifiée ou supprimée.

    Retour :
        200 {"nom": str, "url": str}
        400 {"err": "invalid file"} si ce n'est pas une image ou si le nom est inutilisable
    """
    image = enregistre_image(request.files.get("fichier"), "breves")
    if image is None:
        abort(400, "invalid file")
    return image


@routes.route("/<int:id_breve>/archive", methods=["POST"])
@check_auth()
def archive_breve(id_breve):
    """
    Archive une brève : elle n'est plus affichée nulle part (listes, lecture,
    recherche) mais reste en base. Réservé à son auteur et aux administrateurs
    (403 sinon).
    """
    breve = _get_breve_or_404(id_breve)
    if not breve.modifiable_par(g.user):
        abort(403, "forbidden")
    breve.archivee = True
    db.session.commit()
    return {"id": id_breve}


@routes.route("/<int:id_breve>/archive", methods=["DELETE"])
@check_auth()
def desarchive_breve(id_breve):
    """
    Désarchive une brève, qui est de nouveau affichée (son auteur ou un
    administrateur ; 403 sinon).
    """
    breve = _get_breve_or_404(id_breve, archivee=True)
    if not breve.modifiable_par(g.user):
        abort(403, "forbidden")
    breve.archivee = False
    db.session.commit()
    return {"id": id_breve}


@routes.route("/<int:id_breve>", methods=["DELETE"])
@check_auth(groups=[])
def delete_breve(id_breve):
    """
    Supprime une brève (administrateurs).
    """
    breve = _get_breve_or_404(id_breve)
    db.session.delete(breve)
    db.session.commit()
    return {"id": id_breve}
