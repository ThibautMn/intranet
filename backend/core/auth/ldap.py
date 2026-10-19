"""
Fonctions d'authentification via annuaire LDAP
"""

import ldap3
from ldap3.core.exceptions import LDAPException
from ldap3.utils.conv import escape_filter_chars
from ldap3.utils.dn import parse_dn

import config
from .exc import InvalidAuthError
from .models import AuthUser

USER_ATTRIBUTES = ["sAMAccountName", "cn", "memberOf", "mail"]
TIMEOUT = 10


def ldap_connect(login, passwd):
    """
    Connexion au LDAP avec les identifiants donnés (InvalidAuthError s'ils
    sont refusés)
    """
    ldap_srv = ldap3.Server(config.LDAP_SERVER, connect_timeout=TIMEOUT)
    ldap_cnx = ldap3.Connection(
        ldap_srv,
        user=config.LDAP_PREFIX % login,
        password=passwd,
        receive_timeout=TIMEOUT)

    if ldap_cnx.bind():
        return ldap_cnx

    raise InvalidAuthError


def check_user_login(login, passwd):
    """
    Vérifie les identifiants sur le serveur LDAP et renvoie un objet AuthUser
    (InvalidAuthError s'ils sont refusés ou si le compte est introuvable)
    """
    # un mot de passe vide ne doit jamais atteindre l'annuaire : selon sa
    # configuration, il serait accepté comme connexion anonyme
    if not login or not passwd:
        raise InvalidAuthError
    ldap_cnx = ldap_connect(login, passwd)
    ldap_cnx.search(
        config.LDAP_BASE_PATH,
        "(sAMAccountName=%s)" % escape_filter_chars(login),
        attributes=USER_ATTRIBUTES)
    if not ldap_cnx.entries:
        raise InvalidAuthError
    return _auth_user(ldap_cnx.entries[0])


def find_user(login, email=None):
    """
    Recherche (avec le compte de service) l'utilisateur par login, puis par
    email si celui-ci ne désigne qu'une seule entrée, et renvoie un objet
    AuthUser (None si introuvable). Utilisé par la connexion OpenID, où
    l'identité est déjà prouvée par le fournisseur.
    """
    try:
        ldap_cnx = ldap_connect(config.LDAP_USER, config.LDAP_PASS)
    except InvalidAuthError as err:
        # erreur de configuration (compte de service), pas un refus d'accès
        raise LDAPException("connexion du compte de service LDAP refusée") from err
    ldap_cnx.search(
        config.LDAP_BASE_PATH,
        "(sAMAccountName=%s)" % escape_filter_chars(login),
        attributes=USER_ATTRIBUTES)
    if len(ldap_cnx.entries) != 1 and email:
        ldap_cnx.search(
            config.LDAP_BASE_PATH,
            "(mail=%s)" % escape_filter_chars(email),
            attributes=USER_ATTRIBUTES)
    if len(ldap_cnx.entries) != 1:
        return None
    return _auth_user(ldap_cnx.entries[0])


def _values(entry, attribute):
    """
    Valeurs non vides d'un attribut d'une entrée LDAP ([] s'il est absent)
    """
    if attribute not in entry.entry_attributes:
        return []
    return [str(v).strip() for v in entry[attribute].values if v and str(v).strip()]


def _auth_user(entry):
    """
    Construit un objet AuthUser à partir d'une entrée LDAP
    """
    return AuthUser({
        "login": str(entry.sAMAccountName),
        "name": str(entry.cn),
        # nom court de chaque groupe : première composante de son DN
        "groups": [parse_dn(dn)[0][1] for dn in _values(entry, "memberOf")],
        "mail": next(iter(_values(entry, "mail")), ""),
    })


def list_groups():
    """
    Groupes de l'annuaire (lus avec le compte de service), triés par nom :
    [{"nom": str, "membres": int (membres directs)}]
    """
    try:
        ldap_cnx = ldap_connect(config.LDAP_USER, config.LDAP_PASS)
    except InvalidAuthError as err:
        raise LDAPException("connexion du compte de service LDAP refusée") from err
    entries = ldap_cnx.extend.standard.paged_search(
        config.LDAP_BASE_PATH,
        "(objectClass=group)",
        attributes=["cn", "member"],
        paged_size=500,
        generator=False)
    groupes = [
        {"nom": str(entry["attributes"]["cn"]), "membres": len(entry["attributes"].get("member") or [])}
        for entry in entries if entry.get("type") == "searchResEntry"]
    return sorted(groupes, key=lambda groupe: groupe["nom"].lower())
