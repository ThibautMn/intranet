"""
routes capsules

Chaque utilisateur connecté voit une capsule par jour au-dessus des brèves :
- les capsules d'un niveau défilent dans l'ordre de `position` ; la capsule
  montrée reste la même jusqu'à minuit, et l'on ne passe à la suivante qu'à la
  visite suivante (un jour sans visite ne fait pas sauter de capsule) ;
- l'utilisateur parcourt d'abord les capsules « nouvel_arrivant », puis les
  capsules « agent », chacune le nombre de fois réglé sur la page de gestion
  (table capsule_niveau ; -1 : sans fin ; 0 : niveau désactivé, l'utilisateur
  passe au suivant) ;
- une capsule réservée à des groupes n'est vue que de leurs membres.
"""

import datetime
from zoneinfo import ZoneInfo

from flask import Blueprint, current_app, g, request
from ldap3.core.exceptions import LDAPException
from sqlalchemy.dialects.postgresql import insert

from server import db
from core.auth.ldap import list_groups
from core.auth.utils import check_auth
from core.contenu import render
from core.utils import register_module
from .models import NIVEAUX, Capsule, CapsuleNiveau, CapsuleSuivi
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


def _suivante(suivi, groupes, cycles):
    """
    Fait avancer `suivi` jusqu'à la capsule qui suit la dernière vue (en
    changeant de cycle, puis de niveau, au besoin) et la renvoie ; None s'il
    n'y en a plus à montrer. `cycles` : {niveau: nombre de passages}.
    """
    while True:
        nb_cycles = cycles[suivi.niveau]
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
        capsule = _suivante(suivi, groupes, CapsuleNiveau.cycles())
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
        "cycles": CapsuleNiveau.cycles(),
    }


@routes.route("/cycles", methods=["PUT"])
@check_auth(groups=[])
def update_cycles():
    """
    Règle le nombre de passages dans les capsules d'un ou plusieurs niveaux
    (administrateurs) : -1 sans fin, 0 niveau désactivé.

    Données attendues : {niveau: int} (ex. {"agent": -1})
    Retour : {"cycles": {niveau: int}} ; 400 {"err": "invalid data"}
    """
    data = request.get_json(silent=True)
    if (not isinstance(data, dict) or not data
            or not all(niveau in NIVEAUX for niveau in data)
            or not all(isinstance(nb, int) and not isinstance(nb, bool) and -1 <= nb <= 1000
                       for nb in data.values())):
        return {"err": "invalid data"}, 400
    for niveau, nb_cycles in data.items():
        db.session.merge(CapsuleNiveau(niveau=niveau, nb_cycles=nb_cycles))
    db.session.commit()
    return {"cycles": CapsuleNiveau.cycles()}


@routes.route("/groupes", methods=["GET"])
@check_auth(groups=[])
def get_groupes():
    """
    Groupes proposés pour réserver une capsule (administrateurs) : ceux de
    l'annuaire LDAP, plus ceux déjà portés par une capsule s'ils n'y sont
    plus. Les noms sont en minuscules, comme dans `capsule.groupes`.

    Retour : {"groupes": [{"nom": str, "libelle": str, "membres": int | null}],
              "ldap": bool (faux si l'annuaire n'a pas pu être lu)}
    """
    groupes = {}
    ldap_ok = True
    try:
        for groupe in list_groups():
            groupes[groupe["nom"].lower()] = {
                "nom": groupe["nom"].lower(), "libelle": groupe["nom"], "membres": groupe["membres"]}
    except LDAPException as err:
        current_app.logger.warning("groupes LDAP illisibles : %s", err)
        ldap_ok = False
    for nom in db.session.scalars(db.select(db.func.unnest(Capsule.groupes)).distinct()):
        groupes.setdefault(nom, {"nom": nom, "libelle": nom, "membres": None})
    return {
        "groupes": sorted(groupes.values(), key=lambda groupe: groupe["nom"]),
        "ldap": ldap_ok,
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


@routes.route("/ordre", methods=["POST"])
@check_auth(groups=[])
def ordonne_capsules():
    """
    Renumérote les capsules d'un niveau (administrateurs) : la capsule
    `ids[0]` prend la position 1, la suivante 2, etc. Les capsules du niveau
    absentes de `ids` gardent leur position.

    Données attendues : {"niveau": str, "ids": [int]}
    Retour : {"capsules": les capsules du niveau} ; 400 {"err": "invalid data"}
    """
    data = request.get_json(silent=True) or {}
    niveau, ids = data.get("niveau"), data.get("ids")
    if (niveau not in NIVEAUX or not isinstance(ids, list) or len(set(ids)) != len(ids)
            or not all(isinstance(i, int) and not isinstance(i, bool) for i in ids)):
        return {"err": "invalid data"}, 400
    capsules = {
        capsule.id: capsule
        for capsule in db.session.scalars(db.select(Capsule).where(Capsule.niveau == niveau))}
    if not set(ids) <= set(capsules):
        return {"err": "invalid data"}, 400
    for position, id_capsule in enumerate(ids, 1):
        capsules[id_capsule].position = position
    db.session.commit()
    return {"capsules": [
        _dump(capsule)
        for capsule in sorted(capsules.values(), key=lambda c: (c.position, c.id))]}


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
