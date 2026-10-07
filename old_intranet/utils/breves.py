import os
import os.path
import json

from collections import deque

import config
import utils


def find_breve_json(repo, filename, idb):
    try:
        with open(os.path.join(config.BREVES_DIR, repo, filename), 'r') as fp:
            data = json.load(fp)
            try:
                item = list(filter(lambda x: x['hash'] == idb, data))[0]
            except IndexError:
                return None, None
            return data.index(item), item
    except FileNotFoundError:
        return None, None


def load_breves_json(repo, filename, container=None):
    if container is None:
        container = deque()
    filep = os.path.join(config.BREVES_DIR, repo, filename)
    try:
        with open(filep, 'r') as fp:
            container.extend(json.load(fp))
    except FileNotFoundError:
        pass
    return container


def save_breves_json(repo, filename, container):
    dirp = os.path.join(config.BREVES_DIR, repo)
    if not os.path.exists(dirp):
        os.makedirs(dirp)
    filep = os.path.join(config.BREVES_DIR, repo, filename)
    with open(filep, 'w') as fp:
        json.dump(list(container), fp)


def record_breve_json(repo, filename, item, container=None):
    if container is None:
        container = deque()
    try:
        container = load_breves_json(repo, filename, container)
        idx, old_item = find_breve_json(repo, filename, item['hash'])
    except FileNotFoundError:
        idx = None
    if idx is not None:
        del container[idx]
    container.appendleft(item)
    save_breves_json(repo, filename, container)
    return container


def remove_breve_json(repo, _breve):
    idx, breve = find_breve_json(repo, 'parsed.json', _breve)
    idx2, breve2 = find_breve_json(repo, 'breves.json', _breve)

    container2 = load_breves_json(repo, 'breves.json')
    container2.remove(breve2)
    save_breves_json(repo, 'breves.json', container2)
    if idx is not None:
        container1 = load_breves_json(repo, 'parsed.json')
        container1.remove(breve)
        try:
            breve_replace = container2[9]
            breve_replace['content'] = utils.render_page(
                    breve_replace['content'])
            container1.append(breve_replace)
        except IndexError:
            pass
        save_breves_json(repo, 'parsed.json', container1)
