"""
routes brèves
"""

from flask import Blueprint, request

from server import db
from core.markdown import render
from core.utils import register_module
from .models import Breve
from .schemas import BreveSchema

routes = Blueprint("breves", __name__)

register_module("/breves", routes)


@routes.route("/<depot>", methods=["GET"])
def get_breves(depot):
    """
    Brèves d'un dépôt, de la plus récente à la plus ancienne, avec leur rendu
    HTML (`html`).

    Paramètres GET :
        limite (int) : nombre de brèves retournées (10 par défaut, 50 au plus)
        debut (int)  : nombre de brèves à sauter (pagination)

    Retour : {"total": int, "breves": list}
    """
    limite = min(max(request.args.get("limite", 10, type=int), 1), 50)
    debut = max(request.args.get("debut", 0, type=int), 0)
    filtre = Breve.depot == depot
    total = db.session.scalar(
        db.select(db.func.count()).select_from(Breve).where(filtre))
    breves = db.session.scalars(
        db.select(Breve)
        .where(filtre)
        .order_by(Breve.date_publication.desc(), Breve.id.desc())
        .limit(limite)
        .offset(debut)).all()
    data = BreveSchema(many=True).dump(breves)
    for item, breve in zip(data, breves):
        item["html"] = render(breve.contenu)
    return {"total": total, "breves": data}
