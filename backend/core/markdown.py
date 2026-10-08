"""
Conversion du Markdown en HTML : ne sert plus qu'à reprendre le contenu de
l'ancienne application, le contenu étant désormais rédigé et enregistré en HTML
"""

import markdown

# tables et blocs de code délimités en plus du Markdown de base
EXTENSIONS = ["tables", "fenced_code"]


def markdown_vers_html(md_content):
    return markdown.markdown(md_content or "", extensions=EXTENSIONS).strip() + "\n"
