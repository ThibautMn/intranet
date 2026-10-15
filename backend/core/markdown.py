"""
Conversion du Markdown en HTML : ne sert plus qu'à reprendre le contenu de
l'ancienne application, le contenu étant désormais rédigé et enregistré en HTML
"""

import re

import markdown

# tables et blocs de code délimités en plus du Markdown de base
EXTENSIONS = ["tables", "fenced_code"]

# adresses sous lesquelles l'intranet a été publié : les liens qui les
# contiennent mènent à l'intranet lui-même
RE_LIEN_INTERNE = re.compile(
    r'\b(href|src)="https?://(?:intranet\.pnc\.int|intra\.cevennes-parcnational\.net)'
    r'(?::\d+)?(/[^"]*)?"', re.I)


def liens_relatifs(html):
    """
    Retire le nom de domaine des liens vers l'intranet lui-même, pour qu'ils
    ne dépendent plus de l'adresse à laquelle il est publié.
    """
    return RE_LIEN_INTERNE.sub(lambda m: '%s="%s"' % (m.group(1), m.group(2) or "/"), html)


def markdown_vers_html(md_content):
    html = markdown.markdown(md_content or "", extensions=EXTENSIONS)
    return liens_relatifs(html).strip() + "\n"
