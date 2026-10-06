import os.path
import json

import config


_UPDATES_FILE = os.path.join(config.PAGE_DIR, 'last_updates.json')

def record_last_update(pagename, date_, create=False):
    """
    Enregistre la liste des dernières pages modifiées
    """
    _last_updates = get_last_updates()
    _pages = list(map(lambda x: x['name'], _last_updates))
    try:
        page_info = _last_updates.pop(_pages.index(pagename))
        page_info['date'] = date_
        page_info['create'] = create
    except ValueError:
        page_info = {
                'name': pagename,
                'date': date_,
                'create': create
                }
    _last_updates.insert(0, page_info)
    with open(_UPDATES_FILE, 'w') as fp:
        json.dump(_last_updates[:5], fp)


def get_last_updates():
    """
    Retourne la liste des dernières pages modifiées
    """
    try:
        with open(_UPDATES_FILE, 'r') as fp:
            return json.load(fp)
    except FileNotFoundError:
        return []



