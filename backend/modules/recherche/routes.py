"""
routes recherche plein texte
"""

from html import escape

from flask import Blueprint, request

from server import db
from core.auth.utils import check_auth
from core.contenu import texte
from core.recherche import requete_recherche
from core.utils import register_module
from modules.breves.models import Breve
from modules.pages.models import Page

routes = Blueprint("recherche", __name__)

register_module("/recherche", routes)

LIMITE = 30
# marqueurs autour des mots trouvés, remplacés par <mark> après échappement
DEBUT, FIN = "\x02", "\x03"
OPTIONS_EXTRAIT = (
    "StartSel=%s, StopSel=%s, MaxWords=40, MinWords=15, MaxFragments=2, "
    'FragmentDelimiter=" … "' % (DEBUT, FIN))


def _recherche(modele, requete, config, *colonnes, filtre=db.true()):
    rang = db.func.ts_rank(modele.recherche, requete)
    extrait = db.func.ts_headline(config, modele.contenu, requete, OPTIONS_EXTRAIT)
    return db.session.execute(
        db.select(*colonnes, extrait.label("extrait"))
        .where(modele.recherche.op("@@")(requete), filtre)
        .order_by(rang.desc())
        .limit(LIMITE)).all()


def _extrait(html):
    """
    Extrait sûr à insérer dans une page : il est tiré du contenu HTML, dont
    les balises sont retirées ; le texte est échappé et seuls les mots trouvés
    sont balisés.
    """
    return escape(texte(html, " ")).replace(DEBUT, "<mark>").replace(FIN, "</mark>")


@routes.route("/", methods=["GET"])
@check_auth()
def recherche():
    """
    Recherche plein texte dans les pages et les brèves.

    Paramètres GET :
        q (str) : mots ou débuts de mots cherchés ; "expression exacte", -exclu
            et OR sont compris

    Retour : {"pages": list, "breves": list}, par pertinence décroissante,
    chaque résultat portant un `extrait` HTML où les mots trouvés sont en <mark>
    """
    texte = request.args.get("q", "").strip()[:200]
    if not texte:
        return {"pages": [], "breves": []}
    requete, config = requete_recherche(texte)
    pages = _recherche(Page, requete, config, Page.slug, Page.titre)
    breves = _recherche(
        Breve, requete, config, Breve.id, Breve.titre, Breve.date_publication,
        filtre=Breve.archivee.is_(False))
    return {
        "pages": [
            {"slug": p.slug, "titre": p.titre, "extrait": _extrait(p.extrait)}
            for p in pages],
        "breves": [
            {
                "id": b.id,
                "titre": b.titre,
                "date_publication": b.date_publication.isoformat(),
                "extrait": _extrait(b.extrait),
            }
            for b in breves],
    }
