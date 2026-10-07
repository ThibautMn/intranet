"""
Rendu du Markdown en HTML
"""

import re

import markdown

# tables et blocs de code délimités en plus du Markdown de base ; `toc` donne
# un identifiant à chaque titre, ce qui permet les liens vers une section
EXTENSIONS = ["tables", "fenced_code", "toc"]


def render(md_content):
    """
    Convertit une source Markdown en HTML. Les liens externes s'ouvrent dans
    un nouvel onglet.
    """
    out = markdown.markdown(md_content or "", extensions=EXTENSIONS)
    return re.sub(
        r'<a href="(https?://)', r'<a target="_blank" rel="noopener" href="\1', out)

def titre_depuis_markdown(contenu):
    """
    Premier titre du Markdown (# Titre, ou Titre souligné de === / ---), sans
    mise en forme. None si la page n'a pas de titre.
    """
    lignes = contenu.split("\n")
    titre = None
    for num, ligne in enumerate(lignes[:15]):
        atx = re.match(r"^#{1,6}\s*(.*?)\s*#*\s*$", ligne)
        if atx and atx.group(1):
            titre = atx.group(1)
            break
        if (ligne.strip() and num + 1 < len(lignes)
                and re.match(r"^(=+|-+)\s*$", lignes[num + 1])):
            titre = ligne
            break
    if titre is None:
        return None
    titre = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", titre)
    titre = re.sub(r"[*_`]", "", titre).replace("\xa0", " ")
    return re.sub(r"\s+", " ", titre).strip()[:255] or None
