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

# Les mots de passe, clés et paramètres LDAP sont lus dans env.yaml (non versionné)
_ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'env.yaml')

with open(_ENV_FILE, 'r') as _fp:
    _env = yaml.safe_load(_fp)

# Clé de signature du cookie de session « user »
SECRET_KEY = _env['SECRET_KEY']
# Nom d'hôte du serveur LDAP (Active Directory)
LDAP_SERVER = _env['LDAP_SERVER']
# Format de l'identifiant envoyé au LDAP : domaine NTLM suivi du login
LDAP_PREFIX = _env['LDAP_PREFIX']
# Branche de l'annuaire dans laquelle les agents sont recherchés
LDAP_BASE_PATH = _env['LDAP_BASE_PATH']
# Compte de service LDAP utilisé pour lister les agents (outil agendas)
LDAP_USER = _env['LDAP_USER']
LDAP_PASS = _env['LDAP_PASS']


# Mention ajoutée à la fin de current.md à chaque enregistrement (date, auteur).
# Le formulaire d'édition la retire en supprimant la dernière ligne du fichier.
COMPL_TPL = """

`dernière modification le %s par %s`
"""
