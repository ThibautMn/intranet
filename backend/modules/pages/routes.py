"""
routes pages
"""

from flask import Blueprint, request

from server import db
from core.markdown import render
from core.utils import register_module
from .models import Page
from .schemas import PageResumeSchema, PageSchema

routes = Blueprint("pages", __name__)

register_module("/pages", routes)


@routes.route("/", methods=["GET"])
def get_pages():
    """
    Liste des pages, sans leur contenu, par ordre alphabétique de titre.

    Paramètres GET :
        signalees (int) : si présent, ne retourne que les N dernières pages
                          dont la modification a été signalée, la plus récente
                          en premier (liste des dernières mises à jour)
    """
    query = db.select(Page)
    signalees = request.args.get("signalees", type=int)
    if signalees:
        query = (
            query.where(Page.date_signalement.isnot(None))
            .order_by(Page.date_signalement.desc())
            .limit(min(signalees, 50)))
    else:
        query = query.order_by(Page.titre)
    return PageResumeSchema(many=True).dump(db.session.scalars(query).all())


@routes.route("/<slug>", methods=["GET"])
def get_page(slug):
    """
    Une page, avec son contenu Markdown et son rendu HTML (`html`).

    Retour : 404 {"err": "not found"} si la page n'existe pas
    """
    page = db.session.scalar(db.select(Page).where(Page.slug == slug))
    if page is None:
        return {"err": "not found"}, 404
    data = PageSchema().dump(page)
    data["html"] = render(page.contenu)
    return data
