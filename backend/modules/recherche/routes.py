"""
routes recherche plein texte
"""

import re
from html import escape

from flask import Blueprint, request

from server import db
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


def _recherche(modele, requete, *colonnes):
    rang = db.func.ts_rank(modele.recherche, requete)
    extrait = db.func.ts_headline("french", modele.contenu, requete, OPTIONS_EXTRAIT)
    return db.session.execute(
        db.select(*colonnes, extrait.label("extrait"))
        .where(modele.recherche.op("@@")(requete))
        .order_by(rang.desc())
        .limit(LIMITE)).all()


# syntaxe Markdown et HTML retirée des extraits, qui sont tirés de la source
RE_SYNTAXE = re.compile(
    r"\]\([^)]*\)"           # cible d'un lien : ](adresse)
    r"|\(?[^\s()\[\]]*static/upload/\S*"  # adresse de fichier coupée par l'extrait
    r"|<[^>]*>"               # balise HTML
    r"|&nbsp;"
    r"|[\[\]`]|!\["
    r"|\*{2,}|_{2,}|={3,}|-{3,}"
    r"|(?:^|(?<=\s))#{1,6}(?=\s)")


def _extrait(texte):
    """
    Extrait sûr à insérer dans une page : la syntaxe Markdown est retirée, le
    texte est échappé, seuls les mots trouvés sont balisés.
    """
    texte = re.sub(r"\s+", " ", RE_SYNTAXE.sub(" ", texte)).strip()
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
    requete = db.func.websearch_to_tsquery("french", texte)
    pages = _recherche(Page, requete, Page.slug, Page.titre)
    breves = _recherche(
        Breve, requete, Breve.id, Breve.depot, Breve.titre, Breve.date_publication)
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
