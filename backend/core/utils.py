"""
Utilitaires communs à tous les modules
"""

import datetime
import os
import re
import unicodedata
import uuid
from zoneinfo import ZoneInfo

from flask import abort, current_app, request
from werkzeug.utils import secure_filename

import config

registered_modules = {}

# les changements « du jour » (capsule, bannière) se font à minuit, heure française
FUSEAU = ZoneInfo("Europe/Paris")


def maintenant():
    """
    Date et heure courantes en UTC (avec fuseau), pour les colonnes
    `DateTime(timezone=True)`.
    """
    return datetime.datetime.now(datetime.timezone.utc)


def aujourdhui():
    """
    Date du jour en France (voir FUSEAU).
    """
    return datetime.datetime.now(FUSEAU).date()


def sans_accents(texte):
    """
    `texte` sans accents (décomposition NFKD, caractères combinants retirés) ;
    None donne "".
    """
    decompose = unicodedata.normalize("NFKD", texte or "")
    return "".join(c for c in decompose if not unicodedata.combining(c))


def register_module(prefix, blueprint):
    """
    Déclare le blueprint d'un module applicatif ; get_app() le monte sous `prefix`.
    """
    registered_modules[prefix] = blueprint


def dossier_upload(*parties):
    """
    Chemin sur disque de `<UPLOAD_DIR>/<parties…>`.
    """
    return os.path.join(current_app.root_path, config.UPLOAD_DIR, *parties)


def url_upload(*parties):
    """
    Adresse publique de `<UPLOAD_DIR>/<parties…>` :
    url_upload("accueil", "plan.pdf") → "/static/upload/accueil/plan.pdf".
    """
    return "/".join(("", config.UPLOAD_DIR) + parties)


def nom_televerse(envoi):
    """
    Nom utilisable d'un fichier téléversé (secure_filename) ; "" si `envoi` est
    absent ou sans nom, ou si le nom est inutilisable.
    """
    return secure_filename(envoi.filename) if envoi and envoi.filename else ""


RE_IMAGE = re.compile(r"\.(png|jpe?g|gif|webp|svg)$", re.IGNORECASE)


def enregistre_image(envoi, *dossier):
    """
    Range une image téléversée (insérée dans un texte depuis l'éditeur) dans
    `<UPLOAD_DIR>/<dossier…>/`, sous un nom préfixé au hasard pour ne jamais
    remplacer une autre image. Ces images ne sont pas suivies en base.

    Retour : {"nom": str, "url": str}, ou None si `envoi` n'est pas une image
    ou si son nom est inutilisable.
    """
    nom = nom_televerse(envoi)
    if not RE_IMAGE.search(nom):
        return None
    nom = "%s_%s" % (uuid.uuid4().hex[:8], nom)
    chemin = dossier_upload(*dossier)
    os.makedirs(chemin, exist_ok=True)
    envoi.save(os.path.join(chemin, nom))
    return {"nom": nom, "url": url_upload(*dossier, nom)}


def televerse_image(*dossier):
    """
    Range dans `<UPLOAD_DIR>/<dossier…>/` l'image du champ de formulaire
    `fichier` de la requête (voir enregistre_image).

    Retour : {"nom": str, "url": str} ; 400 {"err": "invalid file"} si ce n'est
    pas une image ou si son nom est inutilisable.
    """
    image = enregistre_image(request.files.get("fichier"), *dossier)
    if image is None:
        abort(400, "invalid file")
    return image


def supprime_upload(*parties):
    """
    Supprime le fichier `<UPLOAD_DIR>/<parties…>` s'il existe.
    """
    chemin = dossier_upload(*parties)
    if os.path.isfile(chemin):
        os.remove(chemin)
