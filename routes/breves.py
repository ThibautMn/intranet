import datetime
import os
import os.path
import json

from collections import deque

from flask import (
        Blueprint,
        render_template,
        redirect,
        request,
        g)

import config
import utils
from utils.breves import (
        find_breve_json,
        record_breve_json,
        remove_breve_json,
        load_breves_json
        )


views = Blueprint('breves', __name__)


@views.route('/<repo>', methods=['GET'])
def index_breves(repo):
    data = load_breves_json(repo, 'parsed.json')
    return render_template('breves.htm', data=data, repo=repo)


@views.route('/delete/<repo>/<idb>', methods=['GET'])
def delete_breve(repo, idb):
    remove_breve_json(repo, idb)
    return redirect(request.referrer)


@views.route('/histo/<repo>')
def breves_histo(repo):
    try:
        with open(os.path.join(config.BREVES_DIR, 'breves.json'), 'r') as fp:
            breves = json.load(fp)
            out = []
            for breve in breves:
                breve['content'] = utils.render_page(breve['content'])
                out.append(breve)
            return render_template('breves.htm', data=out)

    except FileNotFoundError:
        return redirect(request.referrer)


@views.route('/edit/<repo>', methods=['GET'])
@views.route('/edit/<repo>/<idb>', methods=['GET'])
def get_breve_form(repo, idb=None):
    if idb is None:
        return render_template('breve_form.htm', breve={}, repo=repo)
    else:
        _, item = find_breve_json(repo, 'breves.json', idb)
        return render_template('breve_form.htm', breve=item, repo=repo)


@views.route('/edit/<repo>', methods=['POST'])
@views.route('/edit/<repo>/<idb>', methods=['POST'])
def add_breve(repo, idb=None):
    parsed = deque([], maxlen=10)

    title = request.form['titre_breve'].strip()
    text = request.form['contenu_breve'].strip()

    if not request.form['hash']:
        _hash = str(hash(title + text))
    else:
        _hash = request.form['hash']

    data = {
        'hash': _hash,
        'title': title,
        'content': text,
        'author': g.user.name,
        'date': datetime.datetime.now().strftime('%d/%m/%Y')
        }

    record_breve_json(repo, 'breves.json', data)

    data['content'] = utils.render_page(data['content'])

    parsed = record_breve_json(repo, 'parsed.json', data, parsed)

    return redirect(request.form['referrer'])
