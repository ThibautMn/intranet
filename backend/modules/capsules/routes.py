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
- une capsule ajoutée est montrée à tout le monde le lendemain de sa création
  (puis la séquence reprend là où elle en était) ;
- une capsule réservée à des groupes n'est vue que de leurs membres.
"""

from flask import Blueprint, abort, g

from server import db
from core.bdd import ligne_verrouillee
from core.auth.ldap import groupes_proposes
from core.auth.utils import check_auth
from core.saisie import SaisieInvalide, contenu_saisi, corps_json, est_entier, groupes_saisis
from core.utils import FUSEAU, aujourdhui, register_module
from .models import NIVEAUX, Capsule, CapsuleNiveau, CapsuleSuivi
from .schemas import CapsuleSchema

routes = Blueprint("capsules", __name__)

register_module("/capsules", routes)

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


def _nouvelle(suivi, groupes, jour):
    """
    Plus ancienne capsule visible créée depuis la dernière attribution de
    l'utilisateur, avant aujourd'hui : une capsule ajoutée apparaît pour tout
    le monde le lendemain, où que chacun en soit dans la séquence.
    """
    if suivi.vu_le is None:
        return None  # nouvel utilisateur : il commence par le début de la séquence
    capsules = db.session.scalars(
        db.select(Capsule)
        .where(Capsule.date_creation > suivi.vu_le, Capsule.active.is_(True))
        .order_by(Capsule.date_creation, Capsule.id)).all()
    return next((c for c in capsules
                 if c.date_creation.astimezone(FUSEAU).date() < jour
                 and c.visible_par(groupes)), None)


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

    Retour : {"capsule": capsule ou null, "niveau": str, "cycle": int} (niveau et
    passage en cours de l'utilisateur)
    """
    groupes = _groupes(g.user)
    # verrou : deux onglets ouverts en même temps ne font pas avancer deux fois
    suivi = ligne_verrouillee(CapsuleSuivi, {"login": g.user.login}, niveau=NIVEAUX[0], cycle=1)
    jour = aujourdhui()

    capsule = None
    if suivi.date_vue == jour and (suivi.nouvelle_id or suivi.capsule_id) is not None:
        if suivi.nouvelle_id is not None:
            capsule = db.session.get(Capsule, suivi.nouvelle_id)
            if capsule is not None and not capsule.visible_par(groupes):
                capsule = None
        else:
            capsule = db.session.get(Capsule, suivi.capsule_id)
            if capsule is not None and not (
                    capsule.niveau == suivi.niveau and capsule.visible_par(groupes)):
                capsule = None
    if capsule is None:
        capsule = _nouvelle(suivi, groupes, jour)
        if capsule is not None:
            suivi.nouvelle_id = capsule.id
        else:
            suivi.nouvelle_id = None
            capsule = _suivante(suivi, groupes, CapsuleNiveau.cycles())
            if capsule is not None:
                suivi.capsule_id, suivi.position = capsule.id, capsule.position
        if capsule is not None:
            suivi.date_vue = jour
            suivi.vu_le = db.func.now()
    db.session.commit()
    return {
        "capsule": CapsuleSchema().dump(capsule) if capsule is not None else None,
        "niveau": suivi.niveau,
        "cycle": suivi.cycle,
    }


@routes.route("/visibles", methods=["GET"])
@check_auth()
def get_capsules_visibles():
    """
    Toutes les capsules que l'utilisateur peut voir, dans l'ordre des niveaux
    puis des positions, pour feuilleter avec les flèches de l'encart. Lecture
    seule : n'avance pas la séquence de l'utilisateur.

    Retour : {"capsules": list, "cycles": {niveau: nombre de passages}}
    """
    groupes = _groupes(g.user)
    capsules = [c for niveau in NIVEAUX for c in _capsules(niveau, groupes)]
    return {"capsules": CapsuleSchema(many=True).dump(capsules), "cycles": CapsuleNiveau.cycles()}


@routes.route("/<int:id_capsule>/vue", methods=["POST"])
@check_auth()
def marque_vue(id_capsule):
    """
    Note qu'en feuilletant, l'utilisateur est arrivé à cette capsule, au
    passage `cycle` de son niveau : son suivi avance jusqu'à elle si elle est
    plus loin que sa position, sinon il ne bouge pas (on garde toujours la
    position la plus élevée). Pour atteindre le niveau suivant, il faut donc
    avoir feuilleté tous les passages du niveau précédent.

    Données attendues : {"cycle": int >= 1}
    Retour : {"avance": bool} ; 404 si la capsule n'existe pas ou n'est pas visible
    """
    capsule = db.get_or_404(Capsule, id_capsule, description="not found")
    if not capsule.visible_par(_groupes(g.user)):
        abort(404, "not found")
    cycle = corps_json().get("cycle")
    maximum = CapsuleNiveau.cycles()[capsule.niveau]
    if not est_entier(cycle) or cycle < 1 or (maximum != -1 and cycle > max(maximum, 1)):
        raise SaisieInvalide()
    suivi = ligne_verrouillee(CapsuleSuivi, {"login": g.user.login}, niveau=NIVEAUX[0], cycle=1)
    # rang d'une capsule dans le parcours : (niveau, cycle, position, id)
    actuel = (NIVEAUX.index(suivi.niveau), suivi.cycle,
              suivi.position if suivi.capsule_id is not None else float("-inf"),
              suivi.capsule_id or 0)
    niveau = NIVEAUX.index(capsule.niveau)
    avance = (niveau, cycle, capsule.position, capsule.id) > actuel
    if avance:
        suivi.niveau, suivi.cycle = capsule.niveau, cycle
        suivi.capsule_id, suivi.position = capsule.id, capsule.position
    db.session.commit()
    return {"avance": avance}


def _saisie():
    """
    Champs d'une capsule saisis (dict) ; SaisieInvalide s'ils sont invalides.
    Le titre est facultatif : vide ou absent, il vaut None.
    """
    data = corps_json()
    titre = data.get("titre") or None
    position = data.get("position", 0)
    active = data.get("active", True)
    if (data.get("niveau") not in NIVEAUX
            or (titre is not None and (not isinstance(titre, str) or len(titre.strip()) > 255))
            or not est_entier(position)
            or not isinstance(active, bool)):
        raise SaisieInvalide()
    return {
        "niveau": data["niveau"],
        "position": position,
        "titre": (titre.strip() or None) if titre else None,
        "contenu": contenu_saisi(data.get("contenu")),
        "groupes": groupes_saisis(data.get("groupes")),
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
        "capsules": CapsuleSchema(many=True).dump(capsules),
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
    data = corps_json()
    if (not data
            or not all(niveau in NIVEAUX for niveau in data)
            or not all(est_entier(nb) and -1 <= nb <= 1000 for nb in data.values())):
        raise SaisieInvalide()
    for niveau, nb_cycles in data.items():
        db.session.merge(CapsuleNiveau(niveau=niveau, nb_cycles=nb_cycles))
    db.session.commit()
    return {"cycles": CapsuleNiveau.cycles()}


@routes.route("/groupes", methods=["GET"])
@check_auth(groups=[])
def get_groupes():
    """
    Groupes proposés pour réserver une capsule (administrateurs), voir
    core.auth.ldap.groupes_proposes
    """
    return groupes_proposes(db.session.scalars(db.select(db.func.unnest(Capsule.groupes)).distinct()))


@routes.route("", methods=["POST"])
@check_auth(groups=[])
def add_capsule():
    """
    Crée une capsule (administrateurs).

    Données attendues : {"niveau": "nouvel_arrivant" | "agent", "contenu": str (HTML),
    "titre": str?, "position": int?, "groupes": [str]?, "active": bool?}
    Retour : 201 la capsule ; 400 {"err": "invalid data"}
    """
    capsule = Capsule(auteur=g.user.name, **_saisie())
    db.session.add(capsule)
    db.session.commit()
    return CapsuleSchema().dump(capsule), 201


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
    data = corps_json()
    niveau, ids = data.get("niveau"), data.get("ids")
    if (niveau not in NIVEAUX or not isinstance(ids, list)
            or not all(est_entier(i) for i in ids) or len(set(ids)) != len(ids)):
        raise SaisieInvalide()
    capsules = {
        capsule.id: capsule
        for capsule in db.session.scalars(db.select(Capsule).where(Capsule.niveau == niveau))}
    if not set(ids) <= set(capsules):
        raise SaisieInvalide()
    for position, id_capsule in enumerate(ids, 1):
        capsules[id_capsule].position = position
    db.session.commit()
    return {"capsules": CapsuleSchema(many=True).dump(
        sorted(capsules.values(), key=lambda c: (c.position, c.id)))}


@routes.route("/<int:id_capsule>", methods=["PUT"])
@check_auth(groups=[])
def update_capsule(id_capsule):
    """
    Modifie une capsule (administrateurs) ; mêmes données que la création.
    """
    capsule = db.get_or_404(Capsule, id_capsule, description="not found")
    for champ, valeur in _saisie().items():
        setattr(capsule, champ, valeur)
    capsule.auteur = g.user.name
    db.session.commit()
    return CapsuleSchema().dump(capsule)


@routes.route("/<int:id_capsule>", methods=["DELETE"])
@check_auth(groups=[])
def delete_capsule(id_capsule):
    """
    Supprime une capsule (administrateurs). Les utilisateurs qui l'avaient
    vue en dernier passent à la suivante.
    """
    capsule = db.get_or_404(Capsule, id_capsule, description="not found")
    db.session.delete(capsule)
    db.session.commit()
    return {"id": id_capsule}
