'''
Fichier de configuration générale de l'application
'''
import os.path

import yaml

# Dossier des pages : un sous-dossier par page (current.md, current.htm, rev_*.md)
PAGE_DIR = 'pages'
# Dossier des brèves : un sous-dossier par dépôt (breves.json, parsed.json)
BREVES_DIR = 'breves'
# Dossier des fichiers téléversés, rangés par nom de page
UPLOAD_DIR = os.path.join('static', 'upload')

# Les mots de passe, clés et paramètres LDAP sont lus dans le fichier de
# configuration de la nouvelle application (non versionné), comme le nouveau back
_CONFIG_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'installation', 'config_installation.yaml',
)

with open(_CONFIG_FILE, 'r') as _fp:
    _conf = yaml.safe_load(_fp)

# Clé de signature du cookie de session « user »
SECRET_KEY = _conf['secret_key']
# Nom d'hôte du serveur LDAP (Active Directory)
LDAP_SERVER = _conf['ldap_server']
# Format de l'identifiant envoyé au LDAP : domaine NTLM suivi du login
LDAP_PREFIX = _conf['ldap_prefix']
# Branche de l'annuaire dans laquelle les agents sont recherchés
LDAP_BASE_PATH = _conf['ldap_base_path']
# Compte de service LDAP utilisé pour lister les agents (outil agendas)
LDAP_USER = _conf['ldap_user']
LDAP_PASS = _conf['ldap_pass']


# Mention ajoutée à la fin de current.md à chaque enregistrement (date, auteur).
# Le formulaire d'édition la retire en supprimant la dernière ligne du fichier.
COMPL_TPL = """

`dernière modification le %s par %s`
"""
