"""
Validation des données envoyées par le client (corps JSON des requêtes)
"""

from flask import request
from werkzeug.exceptions import BadRequest

from core.contenu import normalise


class SaisieInvalide(BadRequest):
    """Données envoyées invalides : 400 {"err": "invalid data"} (gestionnaire de server.py)"""
    description = "invalid data"


def corps_json(attendu=dict):
    """
    Corps JSON de la requête. SaisieInvalide s'il est absent, illisible ou
    s'il n'est pas une instance de `attendu` (dict par défaut ; list pour une liste).
    """
    donnees = request.get_json(silent=True)
    if not isinstance(donnees, attendu):
        raise SaisieInvalide()
    return donnees


def est_entier(valeur):
    """
    Vrai pour un entier JSON (bool est une sous-classe d'int en Python, il est refusé).
    """
    return isinstance(valeur, int) and not isinstance(valeur, bool)


def contenu_saisi(valeur):
    """
    Contenu HTML saisi (str), prêt à être enregistré (core.contenu.normalise).
    SaisieInvalide si ce n'est pas une chaîne.
    """
    if not isinstance(valeur, str):
        raise SaisieInvalide()
    return normalise(valeur)


def groupes_saisis(valeur):
    """
    Groupes LDAP saisis : une liste de chaînes de 100 caractères au plus (après
    strip), ou une valeur vide (None…) pour aucun groupe. Renvoie la liste triée
    des noms en minuscules, sans doublon ni nom vide. SaisieInvalide sinon.
    """
    valeur = valeur or []
    if (not isinstance(valeur, list)
            or not all(isinstance(g, str) and len(g.strip()) <= 100 for g in valeur)):
        raise SaisieInvalide()
    return sorted({g.strip().lower() for g in valeur if g.strip()})
