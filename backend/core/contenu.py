"""
Contenu des pages et des brèves, enregistré en HTML
"""

import re
from html import unescape

# mêmes identifiants de titre que ceux que produisait le rendu Markdown, pour
# que les liens existants vers une section restent valables
from markdown.extensions.toc import slugify, unique

RE_TITRE = re.compile(r"<h([1-6])\b([^>]*)>(.*?)</h\1\s*>", re.I | re.S)
RE_BALISE = re.compile(r"<[^>]*>")


def texte(html):
    """
    Texte d'un fragment HTML de ligne (intérieur d'un titre), sans balises,
    espaces réduits.
    """
    brut = re.sub(r"<br\s*/?>", " ", html or "", flags=re.I)
    brut = unescape(RE_BALISE.sub("", brut)).replace("\xa0", " ")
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
