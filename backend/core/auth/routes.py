"""
routes relatives à l'authentification
"""

from flask import Blueprint, g, request
from ldap3.core.exceptions import LDAPException

from core.utils import register_module
from . import ldap, oidc, utils
from .exc import InvalidAuthError

routes = Blueprint("auth", __name__)

register_module("/auth", routes)


@routes.route("/login", methods=["POST"])
def login_view():
    """
    Authentifie un utilisateur par identifiant et mot de passe LDAP.

    Données POST attendues : {"login": str, "passwd": str}

    Retour :
        200 {"token": str, "userdata": dict}
        403 {"err": "invalid auth"}          identifiants refusés ou incomplets
        502 {"err": "provider unreachable"}  annuaire LDAP injoignable
    """
    if oidc.only_oidc():
        return {"err": "invalid auth"}, 403
    data = request.get_json(silent=True) or {}
    login = str(data.get("login") or "").strip()
    passwd = str(data.get("passwd") or "")
    try:
        user = ldap.check_user_login(login, passwd)
    except InvalidAuthError:
        return {"err": "invalid auth"}, 403
    except LDAPException:
        return {"err": "provider unreachable"}, 502
    return utils.open_session(user).as_dict()


@routes.route("/oidc/config", methods=["GET"])
def oidc_config_view():
    """
    Indique au front si la connexion OpenID (« Échange ») est activée.

    Retour : 200 {"enabled": bool, "provider": str, "only": bool}
    """
    return {"enabled": oidc.is_enabled(), "provider": oidc.provider_name(),
            "only": oidc.only_oidc()}


@routes.route("/oidc/authorize", methods=["GET"])
def oidc_authorize_view():
    """
    Retourne l'URL du fournisseur OpenID vers laquelle rediriger le navigateur.

    Le paramètre `state` est généré et conservé par le front (sessionStorage),
    qui vérifie au retour que le fournisseur renvoie bien le même. De même
    pour le `code_verifier` PKCE, dont le front n'envoie ici que l'empreinte
    (`code_challenge`, SHA-256 en base64url). `silencieux=1` demande une
    connexion sans interaction (`prompt=none`), tentée par le front quand un
    visiteur non connecté arrive sur le site.

    Retour :
        200 {"url": str}
        400 {"err": "oidc unavailable"}      OpenID désactivé, state ou code_challenge manquant ou invalide
        502 {"err": "provider unreachable"}  fournisseur injoignable
    """
    state = request.args.get("state", "")
    code_challenge = request.args.get("code_challenge", "")
    if not oidc.is_enabled() or not state or not oidc.RE_CHALLENGE.match(code_challenge):
        return {"err": "oidc unavailable"}, 400
    try:
        return {"url": oidc.authorize_url(
            state, code_challenge, silencieux=request.args.get("silencieux") == "1")}
    except (OSError, ValueError, KeyError):
        return {"err": "provider unreachable"}, 502


@routes.route("/oidc/callback", methods=["POST"])
def oidc_callback_view():
    """
    Échange le code renvoyé par le fournisseur OpenID contre une session.

    Données POST attendues : {"code": str, "code_verifier": str}

    Retour :
        200 {"token": str, "userdata": dict}
        400 {"err": "oidc unavailable"}      OpenID désactivé, code ou code_verifier manquant ou invalide
        403 {"err": "invalid auth"}          code refusé ou compte LDAP introuvable
        502 {"err": "provider unreachable"}  fournisseur ou annuaire injoignable
    """
    data = request.get_json(silent=True) or {}
    code = str(data.get("code") or "")
    code_verifier = str(data.get("code_verifier") or "")
    if not oidc.is_enabled() or not code or not oidc.RE_VERIFIER.match(code_verifier):
        return {"err": "oidc unavailable"}, 400
    try:
        claims, id_token = oidc.exchange_code(code, code_verifier)
        user = oidc.find_user(claims)
    except InvalidAuthError:
        return {"err": "invalid auth"}, 403
    except (OSError, ValueError, LDAPException):
        return {"err": "provider unreachable"}, 502
    return utils.open_session(user, oidc_id_token=id_token).as_dict()


@routes.route("/reconnect", methods=["POST"])
def reconnect_view():
    """
    Restaure la session au rechargement de la page à partir du jeton conservé
    par le front, et repousse son expiration.

    Données POST attendues : {"token": str}

    Retour :
        200 {"token": str, "userdata": dict}
        403 {"err": "invalid auth"}  jeton inconnu ou expiré
    """
    token = str((request.get_json(silent=True) or {}).get("token") or "")
    session = utils.get_session(token)
    if session is None:
        return {"err": "invalid auth"}, 403
    return session.as_dict()


@routes.route("/logout", methods=["POST"])
def logout_view():
    """
    Ferme la session du jeton présenté (en-tête `token`). Sans effet s'il est
    absent ou inconnu.

    Tant qu'on est connecté à Échange, le front reconnecte automatiquement :
    se déconnecter de l'intranet, c'est donc aussi se déconnecter d'Échange.
    Le front envoie le navigateur sur `url`, la déconnexion d'Échange.

    Retour : 200 {"url": str} ou {} (OpenID désactivé, fournisseur injoignable)
    """
    session = utils.close_session(request.headers.get("token"))
    try:
        url = oidc.logout_url(session.oidc_id_token if session else None)
    except (OSError, ValueError, KeyError):
        url = None
    return {"url": url} if url else {}


@routes.route("/me", methods=["GET"])
@utils.check_auth()
def me_view():
    """
    Informations de l'utilisateur connecté.
    """
    return g.user.as_dict()
