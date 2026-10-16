"""
routes recherche plein texte
"""

import re
from html import escape, unescape

from flask import Blueprint, request

from server import db
from core.utils import register_module
from modules.breves.models import Breve
from modules.pages.models import Page

routes = Blueprint("recherche", __name__)

register_module("/recherche", routes)

LIMITE = 30
# configuration plein texte des colonnes `recherche` (français sans accents,
# créée par la migration f1c7a2e9d4b3) : la requête et les extraits doivent
# utiliser la même
CONFIG = "french_unaccent"
# marqueurs autour des mots trouvés, remplacés par <mark> après échappement
DEBUT, FIN = "\x02", "\x03"
OPTIONS_EXTRAIT = (
    "StartSel=%s, StopSel=%s, MaxWords=40, MinWords=15, MaxFragments=2, "
    'FragmentDelimiter=" … "' % (DEBUT, FIN))


def _recherche(modele, requete, *colonnes, filtre=db.true()):
    rang = db.func.ts_rank(modele.recherche, requete)
    extrait = db.func.ts_headline(CONFIG, modele.contenu, requete, OPTIONS_EXTRAIT)
    return db.session.execute(
        db.select(*colonnes, extrait.label("extrait"))
        .where(modele.recherche.op("@@")(requete), filtre)
        .order_by(rang.desc())
        .limit(LIMITE)).all()


def _extrait(texte):
    """
    Extrait sûr à insérer dans une page : il est tiré du contenu HTML, dont
    les balises sont retirées ; le texte est échappé et seuls les mots trouvés
    sont balisés.
    """
    texte = unescape(re.sub(r"<[^>]*>", " ", texte)).replace("\xa0", " ")
    texte = re.sub(r"\s+", " ", texte).strip()
    return escape(texte).replace(DEBUT, "<mark>").replace(FIN, "</mark>")


@routes.route("/", methods=["GET"])
def recherche():
    """
    Recherche plein texte dans les pages et les brèves.

    Paramètres GET :
        q (str) : mots cherchés ; "expression exacte", -exclu et OR sont compris

    Retour : {"pages": list, "breves": list}, par pertinence décroissante,
    chaque résultat portant un `extrait` HTML où les mots trouvés sont en <mark>
    """
    texte = request.args.get("q", "").strip()[:200]
    if not texte:
        return {"pages": [], "breves": []}
    requete = db.func.websearch_to_tsquery(CONFIG, texte)
    pages = _recherche(Page, requete, Page.slug, Page.titre)
    breves = _recherche(
        Breve, requete, Breve.id, Breve.depot, Breve.titre, Breve.date_publication,
        filtre=Breve.archivee.is_(False))
    return {
        "pages": [
            {"slug": p.slug, "titre": p.titre, "extrait": _extrait(p.extrait)}
            for p in pages],
        "breves": [
            {
                "id": b.id,
                "depot": b.depot,
                "titre": b.titre,
                "date_publication": b.date_publication.isoformat(),
                "extrait": _extrait(b.extrait),
            }
            for b in breves],
    }
