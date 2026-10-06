import datetime
import shutil
import os
import os.path
import json

from flask import (
        Blueprint,
        render_template,
        redirect,
        url_for,
        request,
        g)
from werkzeug.utils import secure_filename

import config
import utils

from utils.auth import require_valid_user
from utils.pages import record_last_update


views = Blueprint('admin', __name__)


@views.route('/save_menu', methods=['POST'])
@require_valid_user
def save_menu():
    data = request.get_json()
    with open('static/menu.json', 'w') as fp:
        json.dump(data, fp, indent=1)
    with open('templates/menu.htm', 'w') as fp:
        fp.write(render_template('menu_gen_tpl.htm', menu=data))
    return 'save'


@views.route('/previsualize', methods=['POST'])
@require_valid_user
def previsualize():
    return utils.render_page(request.json['content'])


# TODO remove / update view
@views.route('/upload', methods=['GET', 'POST'])
@require_valid_user
def upload():
    fname = ''
    filepath = ''
    up_subdir = config.UPLOAD_DIR
    _dir_content = os.listdir(up_subdir)
    dirs = filter(
            lambda x: os.path.isdir(os.path.join(up_subdir, x)),
            _dir_content)
    if request.method == 'POST':
        if 'fichier' not in request.files:
            return render_template(
                    'upload.htm',
                    err=True,
                    filepath=filepath,
                    filename=fname,
                    dirs=dirs)
        fichier = request.files['fichier']

        if 'dir' in request.form:
            _up_subdir = os.path.join(
                    config.UPLOAD_DIR,
                    secure_filename(request.form['dir']))
            if not os.path.exists(_up_subdir):
                os.mkdir(_up_subdir)

        if not fichier:
            return render_template(
                    'upload.htm',
                    err=True,
                    filepath=filepath,
                    filename=fname,
                    dirs=dirs)
        fname = secure_filename(fichier.filename)
        filepath = os.path.join(_up_subdir, fname)
        fichier.save(filepath)
        if 'returntype' in request.form:
            if request.form['returntype'] == 'txt':
                return '[%s](%s)' % (fname, filepath)
    return render_template(
            'upload.htm',
            err=False,
            filepath=filepath,
            filename=fname,
            dirs=dirs)


@views.route('/upload', methods=['DELETE'])
@require_valid_user
def remove_file():
    pagename = request.args['pagename']
    filename = request.args['fichier']
    fullpath = os.path.join(config.UPLOAD_DIR, pagename, filename)
    if os.path.exists(fullpath):
        os.remove(fullpath)
        return ''
    return '', 404


# TODO remove view
@views.route('/fichiers', methods=['GET'])
@require_valid_user
def fichiers():
    basepath = config.UPLOAD_DIR
    is_subdir = False
    parent_dir = None
    if 'dir' in request.args and len(request.args['dir']):
        basepath = '/'.join((config.UPLOAD_DIR, request.args['dir']))
        is_subdir = True
        parent_dir = '/'.join(request.args['dir'].split('/')[0: -1])
    filelist = os.listdir(basepath)
    dirs = []
    files = []
    for item in filelist:
        if os.path.isdir(os.path.join(basepath, item)):
            dirs.append(item)
        else:
            files.append(item)
    files = sorted(files)
    return render_template(
            'fichiers.htm',
            basepath=basepath,
            files=files,
            dirs=dirs,
            is_subdir=is_subdir,
            parent_dir=parent_dir)


@views.route('/edit/<pagename>', methods=['GET', 'POST'])
@require_valid_user
def edit_page(pagename):
    _filedir = '%s/%s' % (config.PAGE_DIR, pagename)
    _filename = '%s/%s/current.md' % (config.PAGE_DIR, pagename)
    _date_edit = (datetime
                    .datetime
                    .now()
                    .strftime('%d/%m/%Y à %H:%M:%S'))

    files = []

    up_subdir = os.path.join(config.UPLOAD_DIR, pagename)

    if os.path.exists(up_subdir):
        _dir_content = os.listdir(up_subdir)
        files = filter(
                lambda x: os.path.isfile(os.path.join(up_subdir, x)),
                _dir_content)
        files = list(
                map(
                    lambda x: '[%s](%s)' % (x, os.path.join(up_subdir, x)),
                    files))

    if request.method == 'GET':
        try:
            with open(_filename, 'r') as pg:
                contenu = "".join(pg.readlines()[:-1])
        except FileNotFoundError:
            contenu = ''

        return render_template(
                'page_form.htm',
                nom_page=pagename,
                contenu=contenu,
                files=json.dumps(files))
    else:
        if not os.path.exists(_filedir):
            os.mkdir(_filedir)
            _log_create = True
        else:
            _log_create = False
            fdatetoday = '%s/rev_%s.md' % (
                    _filedir,
                    datetime.datetime.now().strftime('%Y_%m_%d'))
            delta = datetime.timedelta(days=1)
            fdateprev = '%s/rev_%s.md' % (
                    _filedir,
                    (datetime.datetime.now() - delta).strftime('%Y_%m_%d'))
            if not os.path.exists(fdateprev):
                _filedest = fdateprev
            else:
                _filedest = fdatetoday
            shutil.copyfile(_filename, _filedest)
        with open(_filename, 'w') as fp:
            fp.write(request.form['contenu'])

            fp.write(config.COMPL_TPL % (
                datetime.datetime.now().strftime('%d/%m/%Y à %H:%M:%S'),
                g.user))
        with open(os.path.join(_filedir, 'current.htm'), 'w') as fp:
            _parsed_content = utils.render_page(request.form['contenu'])
            _html_content = render_template(
                    'page_model.htm',
                    contenu=_parsed_content,
                    date_modif=_date_edit,
                    user=g.user)
            fp.write(_html_content)
        if request.form.get('log_modif', False):
            record_last_update(pagename, _date_edit, create=_log_create)
        return redirect(url_for('main.page', pagename=pagename))
