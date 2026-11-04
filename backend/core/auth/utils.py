"""
Fonctions relatives à l'authentification
"""

import datetime
import secrets
from functools import wraps

from flask import g, request

import config
from server import db
from core.utils import maintenant
from .models import AuthSession, AuthUser, admin_groups


def _expiration(date_creation):
    """
    Expiration d'une session utilisée maintenant : dans SESSION_DAYS, mais
    jamais plus de SESSION_MAX_DAYS après la connexion.
    """
    return min(
        maintenant() + datetime.timedelta(days=config.SESSION_DAYS),
        date_creation + datetime.timedelta(days=config.SESSION_MAX_DAYS))


def open_session(user, oidc_id_token=None):
    """
    Ouvre une session pour un utilisateur authentifié (AuthUser) et la renvoie.
    Les sessions expirées de tous les utilisateurs sont purgées au passage.
    `oidc_id_token` : id_token d'Échange, pour la déconnexion.
    """
    db.session.execute(
        AuthSession.__table__.delete().where(AuthSession.expiration < maintenant()))
    now = maintenant()
    session = AuthSession(
        token=secrets.token_hex(32),
        login=user.login,
        userdata=user.as_dict(),
        date_creation=now,
        expiration=_expiration(now),
        oidc_id_token=oidc_id_token)
    db.session.add(session)
    db.session.commit()
    return session


def get_session(token):
    """
    Session valide correspondant au jeton, dont l'expiration est repoussée
    (dans la limite de la durée maximale) ; None si le jeton est absent,
    inconnu ou expiré.
    """
    if not token:
        return None
    session = db.session.get(AuthSession, token)
    if session is None or session.expiration < maintenant():
        return None
    session.expiration = _expiration(session.date_creation)
    db.session.commit()
    return session


def close_session(token):
    """
    Ferme la session du jeton et la renvoie (None si absente ou inconnue)
    """
    session = db.session.get(AuthSession, token) if token else None
    if session is not None:
        db.session.delete(session)
        db.session.commit()
    return session


def check_auth(groups=None):
    """
    Décorateur des routes réservées aux utilisateurs connectés.

    Lit le jeton de session dans l'en-tête `token` et place l'utilisateur dans
    g.user (AuthUser). `groups` restreint la route aux membres d'au moins un
    de ces groupes ; les administrateurs sont toujours acceptés
    (groups=[] réserve donc la route aux administrateurs).

    Réponses d'erreur :
        401 {"err": "not authentified"}  jeton absent
        401 {"err": "invalid auth"}      jeton inconnu ou expiré
        403 {"err": "invalid groups"}    groupes insuffisants
    """
    def _check_auth(fn):
        @wraps(fn)
        def __check_auth(*args, **kwargs):
            token = request.headers.get("token")
            if not token:
                return {"err": "not authentified"}, 401
            session = get_session(token)
            if session is None:
                return {"err": "invalid auth"}, 401
            user = AuthUser(session.userdata)
            if groups is not None and not any(
                    user.has_group(group) for group in tuple(groups) + admin_groups()):
                return {"err": "invalid groups"}, 403
            g.user = user
            return fn(*args, **kwargs)

        return __check_auth

    return _check_auth


def check_admin():
    """
    Décorateur des routes réservées aux administrateurs (check_auth(groups=[]))
    """
    return check_auth(groups=[])
