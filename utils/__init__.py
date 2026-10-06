import re

import markdown


def render_page(md_content):
    out = markdown.markdown(md_content)
    out = re.sub('a href="http', 'a target="_blank" href="http', out)
    return out
