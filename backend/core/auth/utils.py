"""
Fonctions relatives à l'authentification
"""

import datetime
import uuid
from functools import wraps

from flask import g, request

import config
from server import db
from .models import AuthSession, AuthUser, admin_groups


def _now():
    return datetime.datetime.now(datetime.timezone.utc)


def _expiration():
    return _now() + datetime.timedelta(days=getattr(config, "SESSION_DAYS", 7))


def open_session(user):
    """
    Ouvre une session pour un utilisateur authentifié (AuthUser) et la renvoie.
    Les sessions expirées de tous les utilisateurs sont purgées au passage.
    """
    db.session.execute(
        AuthSession.__table__.delete().where(AuthSession.expiration < _now()))
    session = AuthSession(
        token=uuid.uuid4().hex,
        login=user.login,
        userdata=user.as_dict(),
        expiration=_expiration())
    db.session.add(session)
    db.session.commit()
    return session


def get_session(token):
    """
    Session valide correspondant au jeton, dont l'expiration est repoussée ;
    None si le jeton est absent, inconnu ou expiré.
    """
    if not token:
        return None
    session = db.session.get(AuthSession, token)
    if session is None or session.expiration < _now():
        return None
    session.expiration = _expiration()
    db.session.commit()
    return session


def close_session(token):
    if token:
        db.session.execute(
            AuthSession.__table__.delete().where(AuthSession.token == token))
        db.session.commit()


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
