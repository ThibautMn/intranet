"""
routes menu
"""

from flask import Blueprint, abort, g, request
from sqlalchemy.dialects.postgresql import insert

from server import db
from core.auth.ldap import groupes_proposes
from core.auth.utils import check_auth
from core.utils import maintenant, register_module
from .models import Menu, MenuDefaut, MenuPersonnel

routes = Blueprint("menu", __name__)

register_module("/menu", routes)

PROFONDEUR_MAX = 6
# nombre maximal de raccourcis personnels
MAX_LIENS_PERSONNELS = 50
# nombre maximal d'applications par défaut
MAX_DEFAUTS = 50


def _get_menu(code):
    return db.session.scalar(db.select(Menu).where(Menu.code == code))


def _nettoie(elements, profondeur=0):
    """
    Copie validée d'une liste d'éléments de menu (liens et groupes), réduite
    aux champs connus. ValueError si la structure est incorrecte.
    """
    if not isinstance(elements, list) or profondeur > PROFONDEUR_MAX:
        raise ValueError
    propre = []
    for element in elements:
        if not isinstance(element, dict) or not isinstance(element.get("label"), str):
            raise ValueError
        label = element["label"].strip()[:200]
        if element.get("type") == "link":
            if not isinstance(element.get("target"), str):
                raise ValueError
            lien = {
                "type": "link",
                "label": label,
                "target": element["target"].strip()[:500],
                "open_ext": bool(element.get("open_ext")),
            }
            # facultatifs, pour la bande des applications de l'accueil
            for champ, longueur in (("icone", 100), ("description", 300), ("notice", 500)):
                valeur = element.get(champ)
                if isinstance(valeur, str) and valeur.strip():
                    lien[champ] = valeur.strip()[:longueur]
            # lien gardé mais masqué des bandes de l'accueil (absent : actif)
            if element.get("desactive") is True:
                lien["desactive"] = True
            propre.append(lien)
        elif element.get("type") == "group":
            colonnes = element.get("columns")
            if not isinstance(colonnes, list):
                raise ValueError
            propre.append({
                "type": "group",
                "label": label,
                "columns": [_nettoie(colonne, profondeur + 1) for colonne in colonnes],
            })
        else:
            raise ValueError
    return propre


def _get_menu_personnel(login):
    return db.session.get(MenuPersonnel, login)


@routes.route("/personnel", methods=["GET"])
@check_auth()
def get_menu_personnel():
    """
    Raccourcis personnels de l'utilisateur connecté (liste vide s'il n'en a pas)
    """
    menu = _distribue_defauts(g.user.login, {groupe.lower() for groupe in g.user.groups})
    return menu.contenu if menu else []


def _distribue_defauts(login, groupes):
    """
    Ajoute à la fin des raccourcis de `login` (membre de `groupes`, en
    minuscules) les applications par défaut qui le concernent et qu'il n'a pas
    encore reçues, dans la limite de MAX_LIENS_PERSONNELS (les autres
    attendent qu'il y ait de la place). Une application dont l'adresse est
    déjà dans ses raccourcis est comptée comme reçue sans être ajoutée.
    Renvoie son MenuPersonnel (None s'il n'en a pas et n'a rien reçu).
    """
    menu = _get_menu_personnel(login)
    recus = set(menu.defauts_recus) if menu else set()
    defauts = [
        defaut for defaut in db.session.scalars(
            db.select(MenuDefaut).order_by(MenuDefaut.position, MenuDefaut.id))
        if defaut.id not in recus and defaut.visible_par(groupes)]
    if not defauts:
        return menu
    if menu is None:
        db.session.execute(
            insert(MenuPersonnel).values(login=login, contenu=[]).on_conflict_do_nothing())
    # verrou : deux visites simultanées ne distribuent pas deux fois
    menu = db.session.scalar(
        db.select(MenuPersonnel).where(MenuPersonnel.login == login)
        .with_for_update().execution_options(populate_existing=True))
    recus = set(menu.defauts_recus)
    contenu = list(menu.contenu)
    adresses = {lien.get("target") for lien in contenu}
    for defaut in defauts:
        if defaut.id in recus:
            continue
        if defaut.lien["target"] not in adresses:
            if len(contenu) >= MAX_LIENS_PERSONNELS:
                break
            contenu.append(dict(defaut.lien))
            adresses.add(defaut.lien["target"])
        recus.add(defaut.id)
    menu.contenu = contenu
    menu.defauts_recus = sorted(recus)
    db.session.commit()
    return menu


def _defauts():
    return [
        {**defaut.lien, "id": defaut.id, "groupes": defaut.groupes}
        for defaut in db.session.scalars(db.select(MenuDefaut).order_by(MenuDefaut.position, MenuDefaut.id))]


@routes.route("/defauts", methods=["GET"])
@check_auth(groups=[])
def get_defauts():
    """
    Applications par défaut (administrateurs), dans l'ordre :
    [{id, groupes, type: "link", label, target, open_ext, icone?, description?, notice?}]
    """
    return _defauts()


@routes.route("/defauts", methods=["PUT"])
@check_auth(groups=[])
def save_defauts():
    """
    Enregistre la liste complète des applications par défaut (administrateurs),
    dans l'ordre : une application avec `id` est modifiée, une sans `id` est
    créée, celles qui manquent sont supprimées. Seule une application créée est
    distribuée (une fois) aux raccourcis personnels des utilisateurs concernés,
    à leur visite suivante ; modifier ou supprimer une application ne change
    pas les raccourcis qui l'ont déjà reçue.

    Données attendues : [{id?: int, groupes?: [str], type: "link", label,
    target, open_ext, icone?, description?, notice?}], MAX_DEFAUTS au plus

    Retour : 200 la liste enregistrée (comme GET) ; 400 {"err": "invalid data"}
    """
    data = request.get_json(silent=True)
    try:
        if not isinstance(data, list) or len(data) > MAX_DEFAUTS:
            raise ValueError
        liens = _nettoie(data)
        if any(lien["type"] != "link" for lien in liens):
            raise ValueError
        # une application par défaut est toujours distribuée active
        for lien in liens:
            lien.pop("desactive", None)
        saisies = []
        for element, lien in zip(data, liens):
            id_defaut = element.get("id")
            groupes = element.get("groupes") or []
            if (id_defaut is not None and (not isinstance(id_defaut, int) or isinstance(id_defaut, bool))
                    or not isinstance(groupes, list)
                    or not all(isinstance(groupe, str) and len(groupe.strip()) <= 100 for groupe in groupes)):
                raise ValueError
            saisies.append((id_defaut, lien, sorted({groupe.strip().lower() for groupe in groupes if groupe.strip()})))
    except ValueError:
        abort(400, "invalid data")
    existants = {defaut.id: defaut for defaut in db.session.scalars(db.select(MenuDefaut))}
    gardes = set()
    for position, (id_defaut, lien, groupes) in enumerate(saisies, start=1):
        if id_defaut is None:
            defaut = MenuDefaut()
            db.session.add(defaut)
        elif id_defaut in existants and id_defaut not in gardes:
            defaut = existants[id_defaut]
            gardes.add(id_defaut)
        else:
            abort(400, "invalid data")
        defaut.position = position
        defaut.lien = lien
        defaut.groupes = groupes
    for id_defaut, defaut in existants.items():
        if id_defaut not in gardes:
            db.session.delete(defaut)
    db.session.commit()
    return _defauts()


@routes.route("/groupes", methods=["GET"])
@check_auth(groups=[])
def get_groupes():
    """
    Groupes proposés pour réserver une application par défaut (administrateurs),
    voir core.auth.ldap.groupes_proposes
    """
    return groupes_proposes(db.session.scalars(db.select(db.func.unnest(MenuDefaut.groupes)).distinct()))


@routes.route("/personnel", methods=["PUT"])
@check_auth()
def save_menu_personnel():
    """
    Enregistre les raccourcis personnels de l'utilisateur connecté.

    Données attendues : la liste des liens {type: "link", label, target,
    open_ext, icone?, description?, notice?, desactive?}, MAX_LIENS_PERSONNELS au plus

    Retour : 200 le contenu enregistré ; 400 {"err": "invalid data"}
    """
    try:
        contenu = _nettoie(request.get_json(silent=True))
    except ValueError:
        abort(400, "invalid data")
    if len(contenu) > MAX_LIENS_PERSONNELS or any(e["type"] != "link" for e in contenu):
        abort(400, "invalid data")
    menu = _get_menu_personnel(g.user.login)
    if menu is None:
        menu = MenuPersonnel(login=g.user.login)
        db.session.add(menu)
    menu.contenu = contenu
    menu.date_modification = maintenant()
    db.session.commit()
    return menu.contenu


@routes.route("/<code>", methods=["GET"])
@check_auth()
def get_menu(code):
    """
    Contenu d'un menu (liste vide s'il n'existe pas encore).
    """
    menu = _get_menu(code)
    return menu.contenu if menu else []


@routes.route("/<code>", methods=["PUT"])
@check_auth(groups=[])
def save_menu(code):
    """
    Enregistre le contenu complet d'un menu (administrateurs).

    Données attendues : la liste des éléments, {type: "link", label, target,
    open_ext, icone?, description?, notice?, desactive?} ou {type: "group", label, columns: [[éléments]]}

    Retour : 200 le contenu enregistré ; 400 {"err": "invalid data"}
    """
    try:
        contenu = _nettoie(request.get_json(silent=True))
    except ValueError:
        abort(400, "invalid data")
    menu = _get_menu(code)
    if menu is None:
        if len(code) > 50:
            abort(400, "invalid data")
        menu = Menu(code=code)
        db.session.add(menu)
    menu.contenu = contenu
    menu.date_modification = maintenant()
    menu.auteur_modification = g.user.name
    db.session.commit()
    return menu.contenu
