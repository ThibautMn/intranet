import datetime
import os
import os.path

from flask import (
        Blueprint,
        render_template,
        current_app,
        redirect,
        url_for,
        request)
from itsdangerous import TimedSerializer

import config
import utils

from utils.breves import load_breves_json
from utils.pages import get_last_updates

views = Blueprint('main', __name__)


@views.route('/')
def index():
    data = load_breves_json('index', 'parsed.json')
    update_logs = get_last_updates()
    return render_template(
            'breves.htm',
            data=data,
            update_logs=update_logs,
            repo='index')


@views.route('/login', methods=['GET', 'POST'])
def login_view():
    if request.method == 'GET':
        err = request.args.get('err', False)
        if request.referrer:
            redir_page = request.referrer
        else:
            redir_page = url_for('main.index')
        return render_template('login.htm', err=err, redirect_to=redir_page)

    login = request.form['login'].strip()
    passwd = request.form['passwd'].strip()
    redir_page = request.form['redirect_to'].strip()

    try:
        user = utils.auth.check_ldap_auth(login, passwd)

        serializer = TimedSerializer(config.SECRET_KEY)
        cookie_data = serializer.dumps(user.as_dict())
        cookie_exp = datetime.datetime.now() + datetime.timedelta(days=1)

        resp = current_app.make_response(redirect(redir_page))
        resp.set_cookie('user', cookie_data, expires=cookie_exp)

        return resp
    except utils.auth.InvalidAuthError as err:
        return redirect(url_for('main.login_view', err=True))


@views.route('/logout')
def logout_view():
    resp = current_app.make_response(redirect(url_for('main.index')))
    resp.set_cookie('user', '')
    return resp


@views.route('/<pagename>', methods=['GET'])
def page(pagename):
    update_logs = get_last_updates()
    try:
        try:
            _path = os.path.join(config.PAGE_DIR, pagename, 'current.htm')
            with open(_path, 'r') as _pg:
                page = _pg.read()
        except FileNotFoundError:
            _path = os.path.join(config.PAGE_DIR, pagename, 'current.md')
            with open(_path, 'r') as _pg:
                page = utils.render_page(_pg.read())
        return render_template(
                'page.htm',
                contenu=page,
                update_logs=update_logs,
                pagename=pagename)
    except FileNotFoundError:
        return render_template('404.htm', pagename=pagename)
