"""
mapping sessions et utilisateur authentifié
"""

from sqlalchemy.dialects.postgresql import JSONB

import config
from server import db


def admin_groups():
    """
    Groupes LDAP dont les membres ont tous les droits (config.ADMIN_GROUPS)
    """
    return tuple(getattr(config, "ADMIN_GROUPS", ("admin-intranet",)))


class AuthSession(db.Model):
    """
    Session ouverte par un utilisateur.

    Les comptes viennent de l'annuaire LDAP : il n'y a pas de table
    d'utilisateurs, les informations lues à la connexion sont conservées ici.
    Un utilisateur peut avoir plusieurs sessions (une par navigateur).
    """
    __tablename__ = "auth_session"
    token = db.Column(db.Unicode(64), primary_key=True)
    login = db.Column(db.Unicode(100), nullable=False, index=True)
    # {login, name, groups, mail}
    userdata = db.Column(JSONB, nullable=False)
    # connexion : la session ne dure jamais plus de SESSION_MAX_DAYS après
    # (les groupes LDAP, lus à la connexion, sont alors relus)
    date_creation = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    # repoussée à chaque utilisation, sans dépasser la durée maximale
    expiration = db.Column(db.DateTime(timezone=True), nullable=False)
    # id_token remis par Échange (connexion OpenID uniquement), joint à la
    # demande de déconnexion d'Échange pour qu'elle se fasse sans confirmation
    oidc_id_token = db.Column(db.UnicodeText)

    def as_dict(self):
        return {"token": self.token, "userdata": self.userdata}


class AuthUser:
    """
    Utilisateur authentifié : identifiant, nom, groupes LDAP et adresse e-mail
    """

    def __init__(self, data):
        self.login = data["login"]
        self.name = data["name"]
        self.groups = list(data.get("groups") or [])
        self.mail = data.get("mail") or ""

    def has_group(self, group):
        return group in self.groups

    @property
    def is_admin(self):
        return any(group in self.groups for group in admin_groups())

    @property
    def groupes_minuscules(self):
        return {groupe.lower() for groupe in self.groups}

    def as_dict(self):
        return {
            "login": self.login,
            "name": self.name,
            "groups": self.groups,
            "mail": self.mail,
            "is_admin": self.is_admin,
        }
