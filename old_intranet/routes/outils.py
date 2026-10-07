import json

from flask import (
        Blueprint,
        render_template)

import config
import utils

from utils.pages import get_last_updates


views = Blueprint('outils', __name__)


@views.route('/')
def outils_index():
    return 'index outils'


@views.route('/agendas')
def agenda_index():
    update_logs = get_last_updates()
    cnx = utils.auth.ldap_connect(config.LDAP_USER, config.LDAP_PASS)
    cnx.search(config.LDAP_BASE_PATH, '(sn=*)', attributes=['cn', 'mail'])
    ldap_users = [
            {'name': str(item.cn), 'email': str(item.mail)} 
            for item in cnx.entries if item.mail]
    return render_template(
            'app_agenda.htm',
            update_logs=update_logs,
            ldap_users=json.dumps(ldap_users))


