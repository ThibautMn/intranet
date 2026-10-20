"""
Utilitaires communs à tous les modules
"""

import datetime
import os
import re
import uuid

from flask import current_app
from werkzeug.utils import secure_filename

import config

registered_modules = {}


def maintenant():
    """
    Date et heure courantes en UTC (avec fuseau), pour les colonnes
    `DateTime(timezone=True)`.
    """
    return datetime.datetime.now(datetime.timezone.utc)


def register_module(prefix, blueprint):
    """
    Déclare le blueprint d'un module applicatif ; get_app() le monte sous `prefix`.
    """
    registered_modules[prefix] = blueprint


def dossier_televersement(*dossier):
    """
    Chemin sur disque de `<UPLOAD_DIR>/<dossier…>`.
    """
    return os.path.join(current_app.root_path, config.UPLOAD_DIR, *dossier)


def url_televersement(*chemin):
    """
    Adresse publique d'un fichier ou dossier de `<UPLOAD_DIR>` :
    url_televersement("accueil", "plan.pdf") → "/static/upload/accueil/plan.pdf".
    """
    return "/".join(("", config.UPLOAD_DIR) + chemin)


RE_IMAGE = re.compile(r"\.(png|jpe?g|gif|webp|svg)$", re.IGNORECASE)


def enregistre_image(envoi, *dossier):
    """
    Range une image téléversée (insérée dans un texte depuis l'éditeur) dans
    `<UPLOAD_DIR>/<dossier…>/`, sous un nom préfixé au hasard pour ne jamais
    remplacer une autre image. Ces images ne sont pas suivies en base.

    Retour : {"nom": str, "url": str}, ou None si `envoi` n'est pas une image
    ou si son nom est inutilisable.
    """
    nom = secure_filename(envoi.filename) if envoi and envoi.filename else ""
    if not RE_IMAGE.search(nom):
        return None
    nom = "%s_%s" % (uuid.uuid4().hex[:8], nom)
    chemin = dossier_televersement(*dossier)
    os.makedirs(chemin, exist_ok=True)
    envoi.save(os.path.join(chemin, nom))
    return {"nom": nom, "url": url_televersement(*dossier, nom)}
