"""
routes de l'annuaire, en lecture seule (données de tizoutis)

Mêmes adresses et mêmes réponses que le module annuaire de tizoutis, sans
l'écriture : les fiches se modifient dans tizoutis.
"""

import csv
import difflib
import io
import re
import unicodedata

from flask import Blueprint, Response, abort, request
from sqlalchemy.orm import selectin_polymorphic, selectinload

import config
from server import db
from core.auth.utils import check_auth
from core.utils import maintenant, register_module
from .models import Entite, Commune, Correspondant, Entreprise
from .schemas import EntiteSchema, CommuneSchema, CorrespondantSchema, EntrepriseSchema

routes = Blueprint("annuaire", __name__)

register_module("/annuaire", routes)

TYPES_E = {
    "entite": (Entite, EntiteSchema),
    "commune": (Commune, CommuneSchema),
    "correspondant": (Correspondant, CorrespondantSchema),
    "entreprise": (Entreprise, EntrepriseSchema),
}

# colonnes de l'export CSV, par type d'entité
CHAMPS_CSV = {
    "entite": ["id", "nom", "observations"],
    "commune": [
        "id", "nom", "adresse", "adresse2", "code_postal", "telephone", "email",
        "site_internet",
    ],
    "correspondant": [
        "id", "civilite", "nom", "prenom", "fonction", "organisme", "adresse",
        "adresse2", "code_postal", "telephone", "mobile", "email",
    ],
    "entreprise": [
        "id", "nom", "adresse", "adresse2", "code_postal", "nom_gerant",
        "prenom_gerant", "telephone", "telephone2", "email", "alt_email",
        "site_internet",
    ],
}

# chargement des sous-types et des rattachements, pour sérialiser des entités complètes
CHARGEMENT_COMPLET = (
    selectin_polymorphic(Entite, [Commune, Correspondant, Entreprise]),
    selectinload(Entite.parents),
    selectinload(Entite.relations),
)


@routes.before_request
def _annuaire_actif():
    if not config.ANNUAIRE_ACTIF and request.endpoint != "annuaire.annuaire_config":
        abort(404, "annuaire non configuré")


def _type_entite():
    """
    (classe, schéma) du type demandé par le paramètre GET `type`, ou None s'il est inconnu
    """
    return TYPES_E.get(request.args.get("type", "entite"))


def _vcard_texte(valeur):
    """Valeur texte d'une vCard : vide si absente, caractères spéciaux échappés"""
    texte = str(valeur) if valeur else ""
    for car, echappe in (("\\", "\\\\"), ("\n", "\\n"), ("\r", ""), (",", "\\,"), (";", "\\;")):
        texte = texte.replace(car, echappe)
    return texte


def _vcard(entite):
    """
    vCard d'une entité ; les champs absents de son type ou vides sont omis
    """
    def val(attr):
        return _vcard_texte(getattr(entite, attr, None))

    lignes = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        "N:%s;%s" % (val("nom"), val("prenom")),
        "FN:%s" % val("label"),
    ]
    for attr, prefixe in (
        ("fonction", "TITLE:"),
        ("telephone", "TEL;TYPE=WORK;VOICE:"),
        ("mobile", "TEL;TYPE=CELL;VOICE:"),
        ("email", "EMAIL;TYPE=PREF;INTERNET:"),
    ):
        if val(attr):
            lignes.append(prefixe + val(attr))
    lignes += ["REV:%s" % maintenant().strftime("%Y%m%dT%H%M%SZ"), "END:VCARD"]
    return "\r\n".join(lignes)


# début de cellule qu'un tableur lirait comme une formule ; un « + » ou un
# « - » suivi seulement de chiffres (téléphone, nombre) n'est pas visé
RE_FORMULE = re.compile(r"^(?:[=@\t\r]|[+-](?![\d\s.()]*$))")


def _cellule_csv(valeur):
    """Valeur d'une cellule CSV : une formule est précédée d'une apostrophe (texte)"""
    if isinstance(valeur, str) and RE_FORMULE.match(valeur):
        return "'" + valeur
    return valeur


def _fichier(contenu, mimetype, nom):
    return Response(
        contenu,
        mimetype=mimetype,
        headers={"Content-Disposition": 'attachment; filename="%s"' % nom})


def _libelle(entite):
    """{id, label, fonction} d'une entité (fonction : correspondants seulement)"""
    return {"id": entite.id, "label": entite.label, "fonction": getattr(entite, "fonction", None)}


def _membres(classe, parents):
    """
    Entités de `classe` rattachées à tous les groupes `parents`.

    Quand les critères mêlent des groupes (type « entite ») et d'autres entités
    (correspondants, entreprises, communes), seules les entités choisies qui sont
    rattachées à tous les groupes sont retenues.
    """
    groupes = [p for p in parents if p.type_entite == "entite"]
    choisies = [p.id for p in parents if p.type_entite != "entite"]
    if groupes and choisies:
        parents = groupes
        condition = [classe.id.in_(choisies)]
    else:
        condition = []
    return db.session.scalars(
        db.select(classe)
        .where(*condition, *[classe.parents.contains(p) for p in parents])
        .order_by(Entite.type_entite, Entite.label, Entite.id)
        .options(*CHARGEMENT_COMPLET)).unique().all()


@routes.route("/config", methods=["GET"])
def annuaire_config():
    """
    Indique au front si l'annuaire est configuré.

    Retour : 200 {"enabled": bool}
    """
    return {"enabled": config.ANNUAIRE_ACTIF}


def _normalise(texte):
    """minuscules sans accents"""
    texte = unicodedata.normalize("NFKD", texte or "")
    return "".join(c for c in texte if not unicodedata.combining(c)).lower()


def _score_ressemblance(libelle, saisie):
    """
    Clé de tri : plus petit = plus proche de la saisie (identique, commence
    par, mot commençant par, contient, puis proximité).
    """
    lib, sai = _normalise(libelle), " ".join(_normalise(saisie).split())
    mots = lib.replace("-", " ").replace("'", " ").split()
    if lib == sai:
        rang, pos = 0, 0
    elif lib.startswith(sai):
        rang, pos = 1, 0
    elif any(m.startswith(sai) for m in mots):
        rang, pos = 2, lib.find(" " + sai)
    elif sai in lib:
        rang, pos = 3, lib.find(sai)
    else:
        # saisie en plusieurs termes : tous les termes présents
        rang, pos = 4, 0
    ratio = difflib.SequenceMatcher(None, lib, sai).ratio()
    return (rang, pos, -ratio, len(lib), lib)


@routes.route("/entites/<nom>", methods=["GET"])
@check_auth()
def get_entites_nom(nom):
    """
    Entités dont le libellé contient les mots de `nom`, dans l'ordre et sans
    tenir compte des accents ni de la casse (autocomplétion).

    Paramètres GET :
        type (str) : entite (tous types, par défaut), commune, correspondant, entreprise

    Retour : [{id, label, fonction}]
    """
    type_e = _type_entite()
    if type_e is None:
        abort(400, "type inconnu")
    classe = type_e[0]
    motif = "%%%s%%" % "%".join(nom.split())
    # le tri par ressemblance se fait après la requête : on lit tous les
    # candidats (le limit ne doit pas écarter les plus proches)
    entites = db.session.scalars(
        db.select(classe)
        .where(db.func.unaccent(classe.label).ilike(db.func.unaccent(motif)))
        .order_by(classe.label)).all()
    entites.sort(key=lambda e: _score_ressemblance(e.label, nom))
    return [_libelle(e) for e in entites[:50]]


@routes.route("/lib_entites", methods=["GET"])
@check_auth()
def get_lib_entites():
    """
    Libellés des entités `params` (critères d'une recherche affichée).

    Retour : [{id, label, fonction}]
    """
    ids = request.args.getlist("params", type=int)
    entites = db.session.scalars(db.select(Entite).where(Entite.id.in_(ids))).all()
    return [_libelle(e) for e in entites]


@routes.route("/entites", methods=["GET"])
@check_auth()
def get_entites():
    """
    Recherche : les entités `params` et celles qui leur sont communes
    (rattachées à toutes).

    Paramètres GET :
        params (int, répété) : identifiants des entités recherchées
        format (str)         : csv ou vcard pour un export, JSON sinon
        type (str)           : type d'entités exportées (correspondant par défaut)

    Retour : {"recherche": list, "liste": list}, ou le fichier exporté
    """
    ids = request.args.getlist("params", type=int)
    format_ = request.args.get("format")
    if not ids:
        return {"recherche": [], "liste": []}
    parents = db.session.scalars(
        db.select(Entite)
        .where(Entite.id.in_(ids))
        .options(*CHARGEMENT_COMPLET)).all()

    if format_ in ("csv", "vcard"):
        type_nom = request.args.get("type", "correspondant")
        if type_nom not in TYPES_E:
            abort(400, "type inconnu")
        entites = _membres(TYPES_E[type_nom][0], parents)
        if format_ == "vcard":
            return _fichier(
                "\r\n".join(_vcard(e) for e in entites), "text/vcard", "annuaire.vcf")
        champs = CHAMPS_CSV[type_nom]
        donnees = TYPES_E[type_nom][1](only=champs, many=True).dump(entites)
        sortie = io.StringIO()
        ecrivain = csv.DictWriter(sortie, fieldnames=champs, delimiter=";")
        ecrivain.writeheader()
        ecrivain.writerows(
            {champ: _cellule_csv(valeur) for champ, valeur in ligne.items()} for ligne in donnees)
        # BOM : accents lus correctement par les tableurs
        return _fichier("﻿" + sortie.getvalue(), "text/csv", "annuaire.csv")

    schemas = {t: schema() for t, (_, schema) in TYPES_E.items()}
    return {
        "recherche": [schemas[e.type_entite].dump(e) for e in parents],
        "liste": [schemas[e.type_entite].dump(e) for e in _membres(Entite, parents)],
    }


@routes.route("/entite/<int:id_entite>", methods=["GET"])
@check_auth()
def get_entite(id_entite):
    """
    Une entité ; avec format=vcard, sa vCard.
    """
    entite = db.get_or_404(Entite, id_entite, description="entité inexistante")
    if request.args.get("format") == "vcard":
        # nom de fichier en ASCII (accents retirés) : sûr dans un en-tête HTTP
        nom = unicodedata.normalize("NFKD", entite.label or "")
        nom = nom.encode("ascii", "ignore").decode().replace('"', "") or "contact"
        return _fichier(_vcard(entite), "text/vcard", "%s.vcf" % nom)
    return TYPES_E[entite.type_entite][1]().dump(entite)
