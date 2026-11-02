'''
Fichier de configuration générale de l'application

Aucune valeur n'est à renseigner ici : tout est lu dans
installation/config_installation.yaml (non versionné, modèle dans
config_installation.yaml.sample), seule source de configuration du back
comme du front.
'''

import os
from urllib.parse import quote

import yaml

_CONFIG_YAML = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "installation", "config_installation.yaml",
)
with open(_CONFIG_YAML, encoding="utf-8") as _fp:
    _conf = yaml.safe_load(_fp)


def _liste(valeur):
    '''
    Valeurs séparées par des virgules dans le yaml
    '''
    return [v.strip() for v in str(valeur or "").split(",") if v.strip()]


# Chaîne de connexion à la base de données PostgreSQL
SQLALCHEMY_DATABASE_URI = "postgresql://%s:%s@%s:%s/%s" % (
    quote(str(_conf["db_user"]), safe=""),
    quote(str(_conf["db_password"]), safe=""),
    _conf.get("db_host") or "localhost",
    _conf.get("db_port") or 5432,
    _conf["db_name"],
)
SQLALCHEMY_TRACK_MODIFICATIONS = False

# Base de tizoutis, dont l'intranet consulte l'annuaire (tables ann_*). Connexion
# en lecture seule : les fiches se modifient dans tizoutis. Annuaire désactivé si
# annuaire_db_name est vide.
ANNUAIRE_ACTIF = bool(_conf.get("annuaire_db_name"))
if ANNUAIRE_ACTIF:
    SQLALCHEMY_BINDS = {
        "annuaire": "postgresql://%s:%s@%s:%s/%s?options=%s" % (
            quote(str(_conf["annuaire_db_user"]), safe=""),
            quote(str(_conf.get("annuaire_db_password") or ""), safe=""),
            _conf.get("annuaire_db_host") or "localhost",
            _conf.get("annuaire_db_port") or 5432,
            _conf["annuaire_db_name"],
            quote("-c default_transaction_read_only=on", safe=""),
        ),
    }

# Clé secrète servant à signer les jetons de session
SECRET_KEY = str(_conf["secret_key"])

# Origines autorisées à appeler l'API depuis un navigateur (serveur de dev Vite).
# Liste vide en production, où le front et l'API sont servis sous le même domaine.
CORS_ORIGINS = _liste(_conf.get("cors_origins"))

# Dossier des fichiers téléversés, relatif au dossier backend/
UPLOAD_DIR = 'static/upload'

LDAP_SERVER = _conf.get("ldap_server") or ""
LDAP_PREFIX = _conf.get("ldap_prefix") or ""
LDAP_USER = _conf.get("ldap_user") or ""
LDAP_PASS = str(_conf.get("ldap_pass") or "")
LDAP_BASE_PATH = _conf.get("ldap_base_path") or ""

# Groupes LDAP dont les membres sont administrateurs de l'intranet (suppression
# de pages et de brèves)
ADMIN_GROUPS = _liste(_conf.get("admin_groups") or "admin-intranet")

# Taille maximale d'un fichier téléversé, en octets
MAX_CONTENT_LENGTH = 50 * 1024 * 1024

# Durée de validité d'une session, en jours ; repoussée à chaque utilisation
SESSION_DAYS = int(_conf.get("session_days") or 7)
# Durée maximale d'une session depuis la connexion, en jours, même utilisée
# chaque jour : il faut alors se reconnecter (groupes LDAP relus)
SESSION_MAX_DAYS = int(_conf.get("session_max_days") or 30)

# Connexion OpenID Connect via le Nextcloud « Échange ». Désactivée si
# OIDC_DISCOVERY_URL ou OIDC_CLIENT_ID est vide.
OIDC_PROVIDER_NAME = _conf.get("oidc_provider_name") or "Échange"
OIDC_DISCOVERY_URL = _conf.get("oidc_discovery_url") or ""
OIDC_CLIENT_ID = str(_conf.get("oidc_client_id") or "")
OIDC_CLIENT_SECRET = str(_conf.get("oidc_client_secret") or "")
# Doit correspondre exactement à l'URL de redirection déclarée dans Nextcloud
OIDC_REDIRECT_URI = _conf.get("oidc_redirect_uri") or _conf["public_url"] + "/auth"
# retour après la déconnexion d'Échange, à déclarer dans le client Nextcloud
# (« Logout redirect URIs »)
OIDC_POST_LOGOUT_REDIRECT_URI = (
    _conf.get("oidc_post_logout_redirect_uri") or _conf["public_url"] + "/login")
# Connexion par Échange uniquement : le formulaire identifiant / mot de passe
# est masqué et POST /auth/login refusé. Sans effet si OpenID est désactivé
# (sinon plus personne ne pourrait se connecter).
ONLY_OIDC_CONNEXION = _conf.get("only_oidc_connexion") is True
OIDC_SCOPE = _conf.get("oidc_scope") or "openid profile email"
