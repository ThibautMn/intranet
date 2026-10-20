"""
Contenu des pages et des brèves, enregistré en HTML
"""

import re
from html import unescape
from urllib.parse import unquote, urlsplit

# mêmes identifiants de titre que ceux que produisait le rendu Markdown, pour
# que les liens existants vers une section restent valables
from markdown.extensions.toc import slugify, unique

RE_TITRE = re.compile(r"<h([1-6])\b([^>]*)>(.*?)</h\1\s*>", re.I | re.S)
RE_BALISE = re.compile(r"<[^>]*>")
RE_HREF = re.compile(r"""\bhref\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)

# adresses sous lesquelles l'intranet est publié : un lien absolu vers elles
# mène à l'intranet lui-même
DOMAINES_INTRANET = {"intranet.pnc.int", "intra.cevennes-parcnational.net"}


def normalise(contenu):
    """
    Contenu saisi tel qu'il est enregistré : fins de ligne Unix, une seule
    fin de ligne finale.
    """
    return contenu.replace("\r\n", "\n").rstrip() + "\n"


def texte(html, balises=""):
    """
    Texte d'un fragment HTML, sans balises, espaces réduits. Les balises sont
    remplacées par `balises` : rien par défaut, ce qui convient à un fragment
    de ligne (intérieur d'un titre) ; une espace pour un contenu fait de blocs,
    dont les mots ne doivent pas se coller.
    """
    brut = re.sub(r"<br\s*/?>", " ", html or "", flags=re.I)
    brut = unescape(RE_BALISE.sub(balises, brut)).replace("\xa0", " ")
    return re.sub(r"\s+", " ", brut).strip()


def render(contenu):
    """
    HTML à afficher pour un contenu enregistré : chaque titre reçoit un
    identifiant (liens vers une section) et les liens externes s'ouvrent dans
    un nouvel onglet. Ces ajouts ne sont pas enregistrés, l'éditeur ne les
    conservant pas.
    """
    contenu = contenu or ""
    pris = set(re.findall(r'\bid="([^"]*)"', contenu))

    def identifie(titre):
        niveau, attributs, interieur = titre.groups()
        if re.search(r"\bid\s*=", attributs):
            return titre.group(0)
        ident = unique(slugify(texte(interieur), "-"), pris)
        return '<h%s id="%s"%s>%s</h%s>' % (niveau, ident, attributs, interieur, niveau)

    out = RE_TITRE.sub(identifie, contenu)
    return re.sub(
        r'<a href="(https?://)', r'<a target="_blank" rel="noopener" href="\1', out)


def titre_depuis_html(contenu):
    """
    Texte du premier titre du contenu, None s'il n'en a pas.
    """
    for titre in RE_TITRE.finditer(contenu or ""):
        libelle = texte(titre.group(3))
        if libelle:
            return libelle[:255]
    return None


def slug_cible(adresse):
    """
    Slug de la page de l'intranet visée par une adresse de lien ("/slug",
    "slug", "slug#section", adresse complète de l'intranet…), None si
    l'adresse mène ailleurs (site externe, fichier téléversé, autre route,
    ancre de la page courante).
    """
    try:
        url = urlsplit((adresse or "").strip())
    except ValueError:
        return None
    if url.scheme or url.netloc:
        if url.scheme not in ("http", "https", "") \
                or (url.hostname or "").lower() not in DOMAINES_INTRANET:
            return None
    # les pages étant à un seul niveau ("/slug"), un lien relatif "slug"
    # mène aussi à "/slug"
    chemin = unquote(url.path).strip("/")
    if not chemin or "/" in chemin:
        return None
    return chemin


def slugs_lies(html):
    """
    Slugs des pages vers lesquelles pointent les liens d'un contenu HTML.
    """
    slugs = set()
    for lien in RE_HREF.finditer(html or ""):
        slug = slug_cible(unescape(lien.group(1) or lien.group(2)))
        if slug:
            slugs.add(slug)
    return slugs
