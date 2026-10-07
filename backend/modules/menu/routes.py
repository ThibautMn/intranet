"""
routes menu
"""

from flask import Blueprint

from server import db
from core.utils import register_module
from .models import Menu

routes = Blueprint("menu", __name__)

register_module("/menu", routes)


@routes.route("/<code>", methods=["GET"])
def get_menu(code):
    """
    Contenu d'un menu (liste vide s'il n'existe pas encore).
    """
    menu = db.session.scalar(db.select(Menu).where(Menu.code == code))
    return menu.contenu if menu else []
