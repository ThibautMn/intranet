"""
Authentification OpenID Connect (flux « authorization code ») auprès du
Nextcloud « Échange ».

Le navigateur est redirigé vers le fournisseur, qui renvoie un `code` sur
`OIDC_REDIRECT_URI` (servie par le front). Le front transmet ce code au back,
qui l'échange contre un jeton d'accès (avec le secret client, qui ne quitte
jamais le serveur) puis lit les informations de l'utilisateur sur le
endpoint userinfo. L'utilisateur est ensuite cherché dans l'annuaire LDAP
(groupes = memberOf) : aucun compte n'est créé, un inconnu est refusé.
"""

import base64
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from flask import current_app

import config
from . import ldap
from .exc import InvalidAuthError

TIMEOUT = 10

_discovery = {}


def only_oidc():
    return bool(getattr(config, "ONLY_OIDC_CONNEXION", False)) and is_enabled()


def is_enabled():
    return bool(
        getattr(config, "OIDC_DISCOVERY_URL", None)
        and getattr(config, "OIDC_CLIENT_ID", None))


def provider_name():
    return getattr(config, "OIDC_PROVIDER_NAME", "Échange")


def _http_json(req):
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def discovery():
    """
    Lit (une seule fois par process) le document de découverte du fournisseur
    """
    if not _discovery:
        _discovery.update(_http_json(config.OIDC_DISCOVERY_URL))
    return _discovery


# PKCE (RFC 7636) : empreinte SHA-256 en base64url (43 caractères) et
# code_verifier de 43 à 128 caractères, générés par le front
RE_CHALLENGE = re.compile(r"^[A-Za-z0-9_-]{43}$")
RE_VERIFIER = re.compile(r"^[A-Za-z0-9._~-]{43,128}$")


def authorize_url(state, code_challenge, silencieux=False):
    """
    URL vers laquelle rediriger le navigateur pour s'authentifier.

    `silencieux` : `prompt=none`, le fournisseur ne montre aucune page et
    renvoie aussitôt soit un code (utilisateur déjà connecté à Échange), soit
    une erreur (`login_required`…) sur `OIDC_REDIRECT_URI`.
    """
    params = {
        "response_type": "code",
        "client_id": config.OIDC_CLIENT_ID,
        "redirect_uri": config.OIDC_REDIRECT_URI,
        "scope": getattr(config, "OIDC_SCOPE", "openid profile email"),
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    if silencieux:
        params["prompt"] = "none"
    return discovery()["authorization_endpoint"] + "?" + urllib.parse.urlencode(params)


def exchange_code(code, code_verifier):
    """
    Échange le code d'autorisation (et le code_verifier PKCE) contre un jeton
    puis renvoie les informations de l'utilisateur (claims userinfo) et
    l'id_token (None si le fournisseur n'en donne pas)
    """
    disc = discovery()
    form = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": config.OIDC_REDIRECT_URI,
        "code_verifier": code_verifier,
    }
    headers = {"Accept": "application/json"}
    methods = disc.get("token_endpoint_auth_methods_supported", ["client_secret_basic"])
    if "client_secret_post" in methods:
        form["client_id"] = config.OIDC_CLIENT_ID
        form["client_secret"] = config.OIDC_CLIENT_SECRET
    else:
        creds = "%s:%s" % (
            urllib.parse.quote(config.OIDC_CLIENT_ID, safe=""),
            urllib.parse.quote(config.OIDC_CLIENT_SECRET, safe=""))
        headers["Authorization"] = "Basic " + base64.b64encode(
            creds.encode("utf-8")).decode("ascii")

    try:
        tokens = _http_json(urllib.request.Request(
            disc["token_endpoint"],
            data=urllib.parse.urlencode(form).encode("utf-8"),
            headers=headers,
            method="POST"))
        claims = _http_json(urllib.request.Request(
            disc["userinfo_endpoint"],
            headers={
                "Authorization": "Bearer " + tokens["access_token"],
                "Accept": "application/json",
            }))
        return claims, tokens.get("id_token")
    except (urllib.error.HTTPError, KeyError) as err:
        raise InvalidAuthError from err


def logout_url(id_token=None):
    """
    URL de déconnexion d'Échange (RP-Initiated Logout), qui renvoie ensuite
    le navigateur sur `OIDC_POST_LOGOUT_REDIRECT_URI` (à déclarer dans le
    client Nextcloud). Sans `id_token` (connexion par mot de passe, jeton
    refusé), Échange demande confirmation s'il a une session ouverte.
    None si OpenID est désactivé ou le fournisseur sans déconnexion.
    """
    if not is_enabled():
        return None
    endpoint = discovery().get("end_session_endpoint")
    if not endpoint:
        return None
    params = {
        "client_id": config.OIDC_CLIENT_ID,
        "post_logout_redirect_uri": config.OIDC_POST_LOGOUT_REDIRECT_URI,
    }
    if id_token:
        params["id_token_hint"] = id_token
    return endpoint + "?" + urllib.parse.urlencode(params)


def find_user(claims):
    """
    Retrouve dans l'annuaire le compte correspondant aux informations du
    fournisseur, par login uniquement, et renvoie un objet AuthUser.

    Jamais par e-mail : un utilisateur d'Échange peut en général modifier son
    adresse, et se serait alors connecté sous le compte LDAP qui la porte.
    """
    login = (claims.get("preferred_username") or claims.get("sub") or "").strip()
    if not login:
        raise InvalidAuthError

    user = ldap.find_user(login)
    if user is None:
        current_app.logger.warning(
            "Connexion OpenID refusée : aucun compte LDAP unique pour "
            "login=%r (email=%r)", login, claims.get("email"))
        raise InvalidAuthError
    return user
