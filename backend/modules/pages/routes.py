"""
routes pages
"""

import os
import re
import shutil

from flask import Blueprint, abort, g, request
from werkzeug.utils import secure_filename

from server import db
from core.auth.utils import check_auth
from core.contenu import normalise, slug_cible, slugs_lies, titre_depuis_html
from core.utils import (
    dossier_upload, enregistre_image, maintenant, register_module)
from modules.breves.models import Breve
from modules.menu.models import Menu, MenuDefaut
from .models import Page, PageFichier, PageRevision
from .schemas import (
    PageFichierSchema, PageResumeSchema, PageRevisionSchema, PageSchema)

routes = Blueprint("pages", __name__)

register_module("/pages", routes)

RE_SLUG = re.compile(r"^[A-Za-z0-9_-]{1,100}$")
# adresses utilisées par le front, qu'une page ne peut pas prendre (« breves »
# et « pages » sont aussi les dossiers des images insérées dans les brèves et
# les pages, voir add_image, et « bannieres » celui des images du bandeau ; « mes-pages » et « orphelines » sont aussi des
# routes de ce module)
SLUGS_RESERVES = {
    "login", "auth", "recherche", "breves", "edition", "static", "api", "assets",
    "annuaire", "fichier", "mes-pages", "pages", "pages-orphelines",
    "orphelines", "capsules", "bannieres"}


def _get_page(slug):
    return db.session.scalar(db.select(Page).where(Page.slug == slug))


def _get_page_or_404(slug):
    return db.first_or_404(db.select(Page).where(Page.slug == slug), description="not found")


def _slugs_lies():
    """
    Slugs des pages vers lesquelles pointe au moins un lien de l'intranet :
    contenu des autres pages, brèves non archivées, menus et applications par
    défaut (liens et notices). Une page qui n'y est pas
    est orpheline. La liste des dernières mises à jour, générée par le site,
    ne compte pas.
    """
    slugs = set()
    for slug, contenu in db.session.execute(db.select(Page.slug, Page.contenu)):
        slugs |= slugs_lies(contenu) - {slug}
    for contenu in db.session.scalars(
            db.select(Breve.contenu).where(Breve.archivee.is_(False))):
        slugs |= slugs_lies(contenu)

    def parcourt(element):
        if isinstance(element, list):
            for sous_element in element:
                parcourt(sous_element)
        elif isinstance(element, dict):
            for cle in ("target", "notice"):
                if isinstance(element.get(cle), str):
                    slugs.add(slug_cible(element[cle]))
            parcourt(element.get("columns"))

    for contenu in db.session.scalars(db.select(Menu.contenu)):
        parcourt(contenu)
    for lien in db.session.scalars(db.select(MenuDefaut.lien)):
        parcourt(lien)
    slugs.discard(None)
    return slugs


def _dossier_fichiers(slug):
    return dossier_upload(slug)


@routes.route("/", methods=["GET"])
@check_auth()
def get_pages():
    """
    Liste des pages, sans leur contenu, par ordre alphabétique de titre.

    Paramètres GET :
        signalees (int) : si présent, ne retourne que les N dernières pages
                          dont la modification a été signalée, la plus récente
                          en premier (liste des dernières mises à jour)
    """
    query = db.select(Page)
    signalees = request.args.get("signalees", type=int)
    if signalees:
        query = (
            query.where(Page.date_signalement.isnot(None))
            .order_by(Page.date_signalement.desc())
            .limit(min(signalees, 50)))
    else:
        query = query.order_by(Page.titre)
    return PageResumeSchema(many=True).dump(db.session.scalars(query).all())


@routes.route("/mes-pages", methods=["GET"])
@check_auth()
def get_mes_pages():
    """
    Pages de l'utilisateur connecté (auteur reconnu à son login LDAP), sans
    leur contenu.

    Retour :
        creees    : pages qu'il a créées, la plus récemment créée en premier
        modifiees : pages dont il a enregistré une version, hors celles
                    qu'il a créées (déjà dans `creees`),
                    avec la date de sa dernière version (`date_ma_modification`),
                    la plus récente en premier. Seules les MAX_REVISIONS
                    dernières versions de chaque page étant conservées, ses
                    modifications plus anciennes ne sont pas retrouvées.
        Chaque page porte `orpheline` : aucun lien de l'intranet (autres
        pages, brèves, menu) n'y mène.
    """
    login = g.user.login
    creees = db.session.scalars(
        db.select(Page)
        .where(Page.login_creation == login)
        .order_by(Page.date_creation.desc())).all()

    # date de chaque version enregistrée par l'utilisateur : la version
    # courante et les révisions
    versions = db.union_all(
        db.select(Page.id.label("page_id"), Page.date_modification.label("date"))
        .where(Page.login_modification == login),
        db.select(PageRevision.page_id, PageRevision.date)
        .where(PageRevision.login == login)).subquery()
    derniere = db.func.max(versions.c.date).label("date_ma_modification")
    modifiees = []
    for page, date in db.session.execute(
            db.select(Page, derniere)
            .join(versions, versions.c.page_id == Page.id)
            .where(Page.login_creation.is_distinct_from(login))
            .group_by(Page.id)
            .order_by(derniere.desc())):
        data = PageResumeSchema().dump(page)
        data["date_ma_modification"] = date.isoformat()
        modifiees.append(data)
    creees = PageResumeSchema(many=True).dump(creees)

    lies = _slugs_lies()
    for data in creees + modifiees:
        data["orpheline"] = data["slug"] not in lies
    return {"creees": creees, "modifiees": modifiees}


@routes.route("/orphelines", methods=["GET"])
@check_auth(groups=[])
def get_orphelines():
    """
    Pages orphelines (aucun lien de l'intranet n'y mène, voir _slugs_lies),
    sans leur contenu, la plus récemment modifiée en premier. Réservé aux
    administrateurs.
    """
    pages = db.session.scalars(
        db.select(Page)
        .where(Page.slug.not_in(_slugs_lies()))
        .order_by(Page.date_modification.desc())).all()
    resultat = []
    for page in pages:
        data = PageResumeSchema().dump(page)
        data["auteur_creation"] = page.auteur_creation
        data["auteur_modification"] = page.auteur_modification
        resultat.append(data)
    return resultat


@routes.route("/images", methods=["POST"])
@check_auth()
def add_image():
    """
    Téléverse une image à insérer dans une page depuis l'éditeur (champ de
    formulaire `fichier`), utilisable aussi avant la création de la page.
    Elle est rangée dans `<UPLOAD_DIR>/pages/` (nom réservé : aucune page n'a
    ce dossier), sous un nom préfixé pour ne jamais remplacer une autre image.
    Contrairement aux fichiers joints, elle n'est pas suivie en base : elle
    reste si la page est modifiée ou supprimée.

    Retour :
        200 {"nom": str, "url": str}
        400 {"err": "invalid file"} si ce n'est pas une image ou si le nom est inutilisable
    """
    image = enregistre_image(request.files.get("fichier"), "pages")
    if image is None:
        abort(400, "invalid file")
    return image


@routes.route("/<slug>", methods=["GET"])
@check_auth()
def get_page(slug):
    """
    Une page, avec son contenu (HTML enregistré) et sa version à afficher
    (`html`, voir core.contenu.render).

    Retour : 404 {"err": "not found"} si la page n'existe pas
    """
    page = _get_page_or_404(slug)
    return PageSchema().dump(page)


@routes.route("/<slug>", methods=["PUT"])
@check_auth()
def save_page(slug):
    """
    Crée la page ou enregistre une nouvelle version de son contenu. La version
    précédente est conservée dans les révisions (les MAX_REVISIONS dernières,
    les plus anciennes sont supprimées). Le titre est le premier titre
    du contenu (à défaut, le slug).

    Données attendues :
        contenu (str)   : HTML
        signaler (bool) : inscrire la page dans les dernières mises à jour

    Retour :
        200 / 201 la page (201 si elle vient d'être créée)
        400 {"err": "invalid slug"} ou {"err": "invalid data"}
    """
    data = request.get_json(silent=True) or {}
    contenu = data.get("contenu")
    if not isinstance(contenu, str):
        abort(400, "invalid data")
    contenu = normalise(contenu)
    now = maintenant()

    page = _get_page(slug)
    cree = page is None
    if cree:
        if not RE_SLUG.match(slug) or slug.lower() in SLUGS_RESERVES:
            abort(400, "invalid slug")
        page = Page(
            slug=slug, contenu=contenu,
            date_creation=now, auteur_creation=g.user.name, login_creation=g.user.login,
            date_modification=now, auteur_modification=g.user.name,
            login_modification=g.user.login)
        db.session.add(page)
    elif contenu != page.contenu:
        page.ajoute_revision(PageRevision(
            contenu=page.contenu,
            date=page.date_modification,
            auteur=page.auteur_modification,
            login=page.login_modification))
        page.contenu = contenu
        page.date_modification = now
        page.auteur_modification = g.user.name
        page.login_modification = g.user.login
        page.note_contribution(g.user)
    page.titre = titre_depuis_html(contenu) or slug
    if data.get("signaler"):
        page.date_signalement = now
    db.session.commit()
    return PageSchema().dump(page), 201 if cree else 200


@routes.route("/<slug>", methods=["DELETE"])
@check_auth()
def delete_page(slug):
    """
    Supprime une page, ses révisions et ses fichiers : administrateurs, ou
    auteur de la création si personne d'autre ne l'a modifiée
    (Page.supprimable_par).

    Retour : 403 {"err": "invalid groups"} si l'utilisateur n'y a pas droit
    """
    page = _get_page_or_404(slug)
    if not page.supprimable_par(g.user):
        abort(403, "invalid groups")
    db.session.delete(page)
    db.session.commit()
    shutil.rmtree(_dossier_fichiers(slug), ignore_errors=True)
    return {"slug": slug}


@routes.route("/<slug>/droits", methods=["GET"])
@check_auth()
def get_droits(slug):
    """
    Droits de l'utilisateur connecté sur la page (l'éditeur n'affiche le
    bouton de suppression que s'il y a droit).

    Retour : {"supprimable": bool}
    """
    return {"supprimable": _get_page_or_404(slug).supprimable_par(g.user)}


@routes.route("/<slug>/revisions", methods=["GET"])
@check_auth()
def get_revisions(slug):
    """
    Anciennes versions d'une page, de la plus récente à la plus ancienne,
    sans leur contenu.
    """
    page = _get_page_or_404(slug)
    return PageRevisionSchema(many=True, exclude=("contenu", "html")).dump(page.revisions)


@routes.route("/<slug>/revisions/<int:id_revision>", methods=["GET"])
@check_auth()
def get_revision(slug, id_revision):
    """
    Une ancienne version, avec son contenu et sa version à afficher (`html`).
    """
    revision = db.session.get(PageRevision, id_revision)
    if revision is None or revision.page.slug != slug:
        abort(404, "not found")
    return PageRevisionSchema().dump(revision)


@routes.route("/<slug>/fichiers", methods=["POST"])
@check_auth()
def add_fichier(slug):
    """
    Téléverse un fichier rattaché à la page (champ de formulaire `fichier`).
    Un fichier du même nom est remplacé.

    Retour :
        200 le fichier, avec son `url`
        400 {"err": "invalid file"} si le fichier est absent ou son nom inutilisable
    """
    page = _get_page_or_404(slug)
    envoi = request.files.get("fichier")
    nom = secure_filename(envoi.filename) if envoi and envoi.filename else ""
    if not nom:
        abort(400, "invalid file")

    dossier = _dossier_fichiers(slug)
    os.makedirs(dossier, exist_ok=True)
    envoi.save(os.path.join(dossier, nom))

    fichier = next((f for f in page.fichiers if f.nom == nom), None)
    if fichier is None:
        fichier = PageFichier(nom=nom)
        page.fichiers.append(fichier)
    fichier.date_ajout = maintenant()
    fichier.auteur = g.user.name
    page.note_contribution(g.user)
    db.session.commit()
    return PageFichierSchema().dump(fichier)


@routes.route("/<slug>/fichiers/<int:id_fichier>", methods=["DELETE"])
@check_auth()
def delete_fichier(slug, id_fichier):
    """
    Supprime un fichier rattaché à la page.
    """
    fichier = db.session.get(PageFichier, id_fichier)
    if fichier is None or fichier.page.slug != slug:
        abort(404, "not found")
    chemin = os.path.join(_dossier_fichiers(slug), fichier.nom)
    db.session.delete(fichier)
    db.session.commit()
    if os.path.isfile(chemin):
        os.remove(chemin)
    return {"id": id_fichier}
