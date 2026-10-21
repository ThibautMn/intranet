"""
Fonctions d'authentification via annuaire LDAP
"""

from flask import current_app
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


def _connexion_service():
    """
    Connexion au LDAP avec le compte de service (LDAPException si elle est
    refusée : c'est une erreur de configuration, pas un refus d'accès)
    """
    try:
        return ldap_connect(config.LDAP_USER, config.LDAP_PASS)
    except InvalidAuthError as err:
        raise LDAPException("connexion du compte de service LDAP refusée") from err


def _cherche(ldap_cnx, attribut, valeur):
    """
    Recherche les utilisateurs dont l'attribut vaut la valeur donnée et
    renvoie les entrées trouvées
    """
    ldap_cnx.search(
        config.LDAP_BASE_PATH,
        "(%s=%s)" % (attribut, escape_filter_chars(valeur)),
        attributes=USER_ATTRIBUTES)
    return ldap_cnx.entries


def check_user_login(login, passwd):
    """
    Vérifie les identifiants sur le serveur LDAP et renvoie un objet AuthUser
    (InvalidAuthError s'ils sont refusés ou si le compte est introuvable)
    """
    # un mot de passe vide ne doit jamais atteindre l'annuaire : selon sa
    # configuration, il serait accepté comme connexion anonyme
    if not login or not passwd:
        raise InvalidAuthError
    entries = _cherche(ldap_connect(login, passwd), "sAMAccountName", login)
    if not entries:
        raise InvalidAuthError
    return _auth_user(entries[0])


def find_user(login):
    """
    Recherche (avec le compte de service) l'utilisateur par login et renvoie
    un objet AuthUser (None si introuvable ou ambigu). Utilisé par la
    connexion OpenID, où l'identité est déjà prouvée par le fournisseur.
    """
    entries = _cherche(_connexion_service(), "sAMAccountName", login)
    if len(entries) != 1:
        return None
    return _auth_user(entries[0])


def logins_par_nom(noms):
    """
    Login (sAMAccountName) de chaque nom (cn) qui ne désigne qu'un seul
    compte de l'annuaire, lus avec le compte de service : {nom: login}. Les
    noms introuvables ou ambigus sont absents du résultat.
    """
    ldap_cnx = _connexion_service()
    logins = {}
    for nom in noms:
        entries = _cherche(ldap_cnx, "cn", nom)
        if len(entries) == 1:
            logins[nom] = str(entries[0].sAMAccountName)
    return logins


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
    entries = _connexion_service().extend.standard.paged_search(
        config.LDAP_BASE_PATH,
        "(objectClass=group)",
        attributes=["cn", "member"],
        paged_size=500,
        generator=False)
    groupes = [
        {"nom": str(entry["attributes"]["cn"]), "membres": len(entry["attributes"].get("member") or [])}
        for entry in entries if entry.get("type") == "searchResEntry"]
    return sorted(groupes, key=lambda groupe: groupe["nom"].lower())


def groupes_proposes(utilises):
    """
    Groupes proposés pour réserver un contenu à leurs membres (capsules,
    applications par défaut) : ceux de l'annuaire LDAP, plus ceux de
    `utilises` (noms déjà enregistrés) s'ils n'y sont plus. Les noms sont en
    minuscules, comme dans les colonnes `groupes`.

    Retour : {"groupes": [{"nom": str, "libelle": str, "membres": int | null}],
              "ldap": bool (faux si l'annuaire n'a pas pu être lu)}
    """
    groupes = {}
    ldap_ok = True
    try:
        for groupe in list_groups():
            groupes[groupe["nom"].lower()] = {
                "nom": groupe["nom"].lower(), "libelle": groupe["nom"], "membres": groupe["membres"]}
    except LDAPException as err:
        current_app.logger.warning("groupes LDAP illisibles : %s", err)
        ldap_ok = False
    for nom in utilises:
        groupes.setdefault(nom, {"nom": nom, "libelle": nom, "membres": None})
    return {
        "groupes": sorted(groupes.values(), key=lambda groupe: groupe["nom"]),
        "ldap": ldap_ok,
    }
