"""
routes menu
"""

from flask import Blueprint, abort, g, request

from server import db
from core.auth.utils import check_auth
from core.utils import maintenant, register_module
from .models import Menu, MenuPersonnel

routes = Blueprint("menu", __name__)

register_module("/menu", routes)

PROFONDEUR_MAX = 6
# nombre maximal de raccourcis personnels
MAX_LIENS_PERSONNELS = 50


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
    menu = _get_menu_personnel(g.user.login)
    return menu.contenu if menu else []


@routes.route("/personnel", methods=["PUT"])
@check_auth()
def save_menu_personnel():
    """
    Enregistre les raccourcis personnels de l'utilisateur connecté.

    Données attendues : la liste des liens {type: "link", label, target,
    open_ext, icone?, description?, notice?}, MAX_LIENS_PERSONNELS au plus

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
    open_ext, icone?, description?, notice?} ou {type: "group", label, columns: [[éléments]]}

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
