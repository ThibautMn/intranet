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
