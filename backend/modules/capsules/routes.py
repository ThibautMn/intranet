"""
routes capsules

Chaque utilisateur connecté voit une capsule par jour au-dessus des brèves :
- les capsules d'un niveau défilent dans l'ordre de `position` ; la capsule
  montrée reste la même jusqu'à minuit, et l'on ne passe à la suivante qu'à la
  visite suivante (un jour sans visite ne fait pas sauter de capsule) ;
- l'utilisateur parcourt d'abord les capsules « nouvel_arrivant », puis les
  capsules « agent », chacune le nombre de fois fixé par config.CAPSULES_CYCLES
  (-1 : sans fin ; 0 : niveau désactivé, l'utilisateur passe au suivant) ;
- une capsule réservée à des groupes n'est vue que de leurs membres.
"""

import datetime
from zoneinfo import ZoneInfo

from flask import Blueprint, g, request
from sqlalchemy.dialects.postgresql import insert

import config
from server import db
from core.auth.utils import check_auth
from core.contenu import render
from core.utils import register_module
from .models import NIVEAUX, Capsule, CapsuleSuivi
from .schemas import CapsuleSchema

routes = Blueprint("capsules", __name__)

register_module("/capsules", routes)

# le changement de capsule se fait à minuit, heure française
FUSEAU = ZoneInfo("Europe/Paris")


def _aujourdhui():
    return datetime.datetime.now(FUSEAU).date()


def _dump(capsule):
    data = CapsuleSchema().dump(capsule)
    data["html"] = render(capsule.contenu)
    return data


def _groupes(user):
    return {groupe.lower() for groupe in user.groups}


def _capsules(niveau, groupes):
    """
    Capsules du niveau visibles par un membre de `groupes`, dans l'ordre d'affichage
    """
    capsules = db.session.scalars(
        db.select(Capsule)
        .where(Capsule.niveau == niveau, Capsule.active.is_(True))
        .order_by(Capsule.position, Capsule.id)).all()
    return [capsule for capsule in capsules if capsule.visible_par(groupes)]


def _suivante(suivi, groupes):
    """
    Fait avancer `suivi` jusqu'à la capsule qui suit la dernière vue (en
    changeant de cycle, puis de niveau, au besoin) et la renvoie ; None s'il
    n'y en a plus à montrer.
    """
    while True:
        nb_cycles = config.CAPSULES_CYCLES[suivi.niveau]
        termine = nb_cycles != -1 and suivi.cycle > nb_cycles
        capsules = [] if termine else _capsules(suivi.niveau, groupes)
        if capsules:
            if suivi.capsule_id is None:
                return capsules[0]
            rang = (suivi.position, suivi.capsule_id)
            capsule = next((c for c in capsules if (c.position, c.id) > rang), None)
            if capsule is not None:
                return capsule
            # fin du cycle : on recommence au début du niveau
            suivi.cycle += 1
            suivi.capsule_id = suivi.position = None
            continue
        # niveau terminé, désactivé ou sans capsule pour cet utilisateur. Le
        # dernier niveau ne se quitte pas : s'il est rouvert (nombre de cycles
        # augmenté, nouvelle capsule), l'utilisateur y reprend.
        if suivi.niveau == NIVEAUX[-1]:
            return None
        suivi.niveau = NIVEAUX[NIVEAUX.index(suivi.niveau) + 1]
        suivi.cycle = 1
        suivi.capsule_id = suivi.position = None


@routes.route("/du-jour", methods=["GET"])
@check_auth()
def get_capsule_du_jour():
    """
    Capsule à montrer aujourd'hui à l'utilisateur connecté. L'appel vaut
    lecture : il fait avancer l'utilisateur dans les capsules.

    Retour : {"capsule": capsule ou null}
    """
    groupes = _groupes(g.user)
    db.session.execute(
        insert(CapsuleSuivi)
        .values(login=g.user.login, niveau=NIVEAUX[0], cycle=1)
        .on_conflict_do_nothing())
    # verrou : deux onglets ouverts en même temps ne font pas avancer deux fois
    suivi = db.session.scalars(
        db.select(CapsuleSuivi)
        .where(CapsuleSuivi.login == g.user.login)
        .with_for_update()).one()
    aujourdhui = _aujourdhui()

    capsule = None
    if suivi.date_vue == aujourdhui and suivi.capsule_id is not None:
        capsule = db.session.get(Capsule, suivi.capsule_id)
        if capsule is not None and not (
                capsule.niveau == suivi.niveau and capsule.visible_par(groupes)):
            capsule = None
    if capsule is None:
        capsule = _suivante(suivi, groupes)
        if capsule is not None:
            suivi.capsule_id, suivi.position = capsule.id, capsule.position
            suivi.date_vue = aujourdhui
    db.session.commit()
    return {"capsule": _dump(capsule) if capsule is not None else None}


def _saisie():
    """
    Champs d'une capsule saisis (dict), ou None s'ils sont invalides
    """
    data = request.get_json(silent=True) or {}
    titre = data.get("titre") or None
    contenu = data.get("contenu")
    groupes = data.get("groupes") or []
    position = data.get("position", 0)
    active = data.get("active", True)
    if (data.get("niveau") not in NIVEAUX
            or not isinstance(contenu, str)
            or (titre is not None and (not isinstance(titre, str) or len(titre.strip()) > 255))
            or not isinstance(groupes, list)
            or not all(isinstance(groupe, str) and len(groupe.strip()) <= 100 for groupe in groupes)
            or not isinstance(position, int) or isinstance(position, bool)
            or not isinstance(active, bool)):
        return None
    return {
        "niveau": data["niveau"],
        "position": position,
        "titre": (titre.strip() or None) if titre else None,
        "contenu": contenu.replace("\r\n", "\n").rstrip() + "\n",
        "groupes": sorted({groupe.strip().lower() for groupe in groupes if groupe.strip()}),
        "active": active,
    }


@routes.route("", methods=["GET"])
@check_auth(groups=[])
def get_capsules():
    """
    Toutes les capsules, actives ou non, par niveau puis position (administrateurs).

    Retour : {"capsules": list, "cycles": {niveau: nombre de cycles}}
    """
    capsules = db.session.scalars(
        db.select(Capsule).order_by(Capsule.niveau.desc(), Capsule.position, Capsule.id)).all()
    return {
        "capsules": [_dump(capsule) for capsule in capsules],
        "cycles": config.CAPSULES_CYCLES,
    }


@routes.route("", methods=["POST"])
@check_auth(groups=[])
def add_capsule():
    """
    Crée une capsule (administrateurs).

    Données attendues : {"niveau": "nouvel_arrivant" | "agent", "contenu": str (HTML),
    "titre": str?, "position": int?, "groupes": [str]?, "active": bool?}
    Retour : 201 la capsule ; 400 {"err": "invalid data"}
    """
    saisie = _saisie()
    if saisie is None:
        return {"err": "invalid data"}, 400
    capsule = Capsule(auteur=g.user.name, **saisie)
    db.session.add(capsule)
    db.session.commit()
    return _dump(capsule), 201


@routes.route("/<int:id_capsule>", methods=["PUT"])
@check_auth(groups=[])
def update_capsule(id_capsule):
    """
    Modifie une capsule (administrateurs) ; mêmes données que la création.
    """
    capsule = db.session.get(Capsule, id_capsule)
    if capsule is None:
        return {"err": "not found"}, 404
    saisie = _saisie()
    if saisie is None:
        return {"err": "invalid data"}, 400
    for champ, valeur in saisie.items():
        setattr(capsule, champ, valeur)
    capsule.auteur = g.user.name
    db.session.commit()
    return _dump(capsule)


@routes.route("/<int:id_capsule>", methods=["DELETE"])
@check_auth(groups=[])
def delete_capsule(id_capsule):
    """
    Supprime une capsule (administrateurs). Les utilisateurs qui l'avaient
    vue en dernier passent à la suivante.
    """
    capsule = db.session.get(Capsule, id_capsule)
    if capsule is None:
        return {"err": "not found"}, 404
    db.session.delete(capsule)
    db.session.commit()
    return {"id": id_capsule}
