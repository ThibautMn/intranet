"""
Import du contenu de l'ancienne application (fichiers) dans la base.

Lit, dans le dossier du contenu de l'ancienne application
(installation/ancien_intranet/ par défaut, voir --source) :
    pages/<slug>/current.md, current.htm, rev_*.md   -> page, page_revision
    pages/last_updates.json                          -> page.date_signalement
    breves/<fil>/breves.json                         -> breve (hors « index » : archivées)
    static/menu.json                                 -> menu "principal", et
                                                        menu_defaut (liens du groupe
                                                        « Applications internes »)

Les fichiers téléversés ne sont pas copiés par ce script : le dossier
static/upload/ de l'ancienne application est à recopier au préalable dans
static/upload/ du back (rsync), où ils sont servis. Ceux qui s'y trouvent
dans le dossier d'une page (static/upload/<slug>/*) sont alors rattachés à
cette page (page_fichier).

Usage :
    venv/bin/python import_ancien_contenu.py [--source DOSSIER] [--simulation] [--remplacer]
    venv/bin/python import_ancien_contenu.py --contenu-seul [--source DOSSIER] [--simulation]
    venv/bin/python import_ancien_contenu.py --fichiers [--simulation]
    venv/bin/python import_ancien_contenu.py --logins [--simulation]

--contenu-seul réinitialise uniquement les pages (révisions, fichiers rattachés)
et les brèves : ils sont vidés puis réimportés depuis les fichiers, sans
--remplacer et même si la base en contient déjà. Les menus (principal,
applications par défaut, applications personnelles) et les capsules ne sont ni
lus ni modifiés (menu.json est ignoré).

--fichiers ne fait que rattacher aux pages déjà en base les fichiers présents
sur le disque et pas encore enregistrés (après une nouvelle copie de
static/upload/ par exemple) ; rien d'autre n'est modifié.

--logins ne fait que renseigner le login LDAP des auteurs de pages, de
révisions et de brèves qui n'en ont pas (page.login_creation,
page.login_modification, page_revision.login, breve.login), d'après leur nom
cherché dans l'annuaire (cn ne désignant qu'un seul compte). Les droits sur
les pages et la liste « Mes brèves » reposent sur ces logins. L'import complet le fait aussi à la fin ; à relancer s'il n'a pas pu
joindre l'annuaire.

Tout l'import se fait dans une seule transaction. Si la base contient déjà des
pages ou des brèves, le script s'arrête sauf avec --remplacer, qui VIDE les
tables page, page_revision, page_fichier, breve et le menu "principal" avant
de réimporter.
"""

import argparse
import datetime
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

from ldap3.core.exceptions import LDAPException
from sqlalchemy import func, select, text, update

from server import db, get_app
from core.auth.ldap import logins_par_nom
from core.contenu import titre_depuis_html
from core.markdown import markdown_vers_html
from core.utils import dossier_upload
from modules.breves.models import Breve
from modules.menu.models import Menu, MenuDefaut, liens_du_groupe
from modules.pages.models import MAX_REVISIONS, Page, PageFichier, PageRevision

TZ = ZoneInfo("Europe/Paris")
MENU_CODE = "principal"
# groupe du menu dont les liens deviennent des applications par défaut
GROUPE_DEFAUTS = "Applications internes"

# mention ajoutée par l'ancienne appli à la fin de chaque .md
RE_PIED_MD = re.compile(
    r"^`dernière modification le (\d\d/\d\d/\d{4} à \d\d:\d\d:\d\d) par (.*)`$")
# même mention dans current.htm, où le nom de l'auteur est toujours correct
RE_PIED_HTM = re.compile(
    r"Dernière modification le (\d\d/\d\d/\d{4} à \d\d:\d\d:\d\d) par (.*)")
RE_REV = re.compile(r"^rev_(\d{4})_(\d\d)_(\d\d)\.md$")


def parse_date(chaine):
    return datetime.datetime.strptime(chaine, "%d/%m/%Y à %H:%M:%S").replace(tzinfo=TZ)


def nettoie_auteur(auteur):
    """
    L'ancienne appli a parfois écrit la représentation de l'objet utilisateur
    à la place de son nom : l'auteur est alors inconnu.
    """
    auteur = (auteur or "").strip()
    if not auteur or auteur.startswith("<"):
        return None
    return auteur


def lit_md(chemin):
    """
    Retourne (contenu sans la mention finale, date, auteur) d'un fichier .md.
    date et auteur valent None si la mention est absente.
    """
    with open(chemin, "r", encoding="utf-8") as fp:
        lignes = fp.read().replace("\r\n", "\n").split("\n")
    while lignes and not lignes[-1].strip():
        lignes.pop()
    date = auteur = None
    if lignes:
        pied = RE_PIED_MD.match(lignes[-1].strip())
        if pied:
            date = parse_date(pied.group(1))
            auteur = nettoie_auteur(pied.group(2))
            lignes.pop()
    return "\n".join(lignes).rstrip() + "\n", date, auteur


def lit_pied_htm(chemin):
    if not os.path.isfile(chemin):
        return None, None
    with open(chemin, "r", encoding="utf-8") as fp:
        pied = RE_PIED_HTM.search(fp.read())
    if not pied:
        return None, None
    return parse_date(pied.group(1)), nettoie_auteur(pied.group(2))


def importe_pages(source, rapport):
    dossier = os.path.join(source, "pages")
    signalements = {}
    chemin_maj = os.path.join(dossier, "last_updates.json")
    if os.path.isfile(chemin_maj):
        with open(chemin_maj, "r", encoding="utf-8") as fp:
            for item in json.load(fp):
                signalements[item["name"]] = parse_date(item["date"])

    for slug in sorted(os.listdir(dossier)):
        rep = os.path.join(dossier, slug)
        courant = os.path.join(rep, "current.md")
        if not os.path.isdir(rep):
            continue
        if not os.path.isfile(courant):
            rapport["avertissements"].append("page %s : pas de current.md, ignorée" % slug)
            continue

        contenu, date_modif, auteur_modif = lit_md(courant)
        date_htm, auteur_htm = lit_pied_htm(os.path.join(rep, "current.htm"))
        if date_modif is None:
            date_modif = date_htm
        if auteur_modif is None and date_htm == date_modif:
            auteur_modif = auteur_htm

        # anciennes versions : la date fiable est celle de la mention finale,
        # le nom du fichier pouvant être décalé d'un jour
        versions = {}
        for fichier in sorted(os.listdir(rep)):
            nom = RE_REV.match(fichier)
            if not nom:
                continue
            rev_contenu, rev_date, rev_auteur = lit_md(os.path.join(rep, fichier))
            if rev_date is None:
                rev_date = datetime.datetime(
                    int(nom.group(1)), int(nom.group(2)), int(nom.group(3)), tzinfo=TZ)
                rapport["revisions_sans_date"] += 1
            if rev_date == date_modif and rev_contenu == contenu:
                continue
            versions[(rev_date, rev_contenu)] = rev_auteur

        revisions = sorted(
            ((date, auteur, texte) for (date, texte), auteur in versions.items()),
            key=lambda rev: rev[0])
        if date_modif is None:
            date_modif = revisions[-1][0] if revisions else datetime.datetime.fromtimestamp(
                os.path.getmtime(courant), TZ)
            rapport["avertissements"].append(
                "page %s : date de modification absente, %s retenue"
                % (slug, date_modif.strftime("%d/%m/%Y")))

        # le Markdown de l'ancienne application est converti en HTML
        contenu = markdown_vers_html(contenu)
        titre = titre_depuis_html(contenu)
        if titre is None:
            titre = slug
            rapport["avertissements"].append(
                "page %s : pas de titre dans le texte, slug utilisé" % slug)

        premiere = revisions[0] if revisions and revisions[0][0] < date_modif else None
        page = Page(
            slug=slug,
            titre=titre,
            contenu=contenu,
            date_creation=premiere[0] if premiere else date_modif,
            auteur_creation=premiere[1] if premiere else auteur_modif,
            date_modification=date_modif,
            auteur_modification=auteur_modif,
            date_signalement=signalements.get(slug))
        # seules les MAX_REVISIONS plus récentes sont conservées
        for date, auteur, texte in revisions[-MAX_REVISIONS:]:
            page.revisions.append(PageRevision(
                contenu=markdown_vers_html(texte), date=date, auteur=auteur))
            rapport["revisions"] += 1
            if auteur is None:
                rapport["revisions_sans_auteur"] += 1
        if auteur_modif is None:
            rapport["pages_sans_auteur"] += 1

        db.session.add(page)
        rapport["pages"] += 1

    for slug in signalements:
        if not os.path.isfile(os.path.join(dossier, slug, "current.md")):
            rapport["avertissements"].append(
                "last_updates.json : page %s introuvable" % slug)


def importe_breves(source, rapport):
    dossier = os.path.join(source, "breves")
    for depot in sorted(os.listdir(dossier)):
        chemin = os.path.join(dossier, depot, "breves.json")
        if not os.path.isfile(chemin):
            continue
        with open(chemin, "r", encoding="utf-8") as fp:
            items = json.load(fp)
        # la liste est rangée de la plus récente à la plus ancienne et les
        # dates n'ont pas d'heure : on ajoute quelques secondes pour conserver
        # l'ordre entre brèves du même jour. Les fils de service n'existent
        # plus (seul « index », l'accueil, reste) : leurs brèves sont archivées.
        for rang, item in enumerate(reversed(items)):
            jour = datetime.datetime.strptime(item["date"], "%d/%m/%Y").replace(tzinfo=TZ)
            db.session.add(Breve(
                archivee=depot != "index",
                titre=item["title"].strip()[:255],
                contenu=markdown_vers_html(item["content"].replace("\r\n", "\n")),
                auteur=nettoie_auteur(item.get("author")),
                date_publication=jour + datetime.timedelta(seconds=rang)))
            rapport["breves"] += 1


def importe_menu(source, rapport):
    chemin = os.path.join(source, "static", "menu.json")
    if not os.path.isfile(chemin):
        rapport["avertissements"].append("static/menu.json introuvable : menu non importé")
        return
    with open(chemin, "r", encoding="utf-8") as fp:
        contenu = json.load(fp)
    db.session.add(Menu(code=MENU_CODE, contenu=contenu))
    rapport["menu"] = len(contenu)
    # les applications internes sont proposées à tous (bande « Applications
    # personnelles » de l'accueil), sauf si des applications par défaut ont
    # déjà été choisies
    if db.session.scalar(select(func.count()).select_from(MenuDefaut)):
        return
    for position, lien in enumerate(liens_du_groupe(contenu, GROUPE_DEFAUTS), start=1):
        db.session.add(MenuDefaut(position=position, lien=lien))
        rapport["defauts"] += 1


def importe_fichiers(rapport):
    """
    Rattache à chaque page les fichiers de son dossier static/upload/<slug>/
    (celui du back) qui ne sont pas encore enregistrés.
    """
    racine = dossier_upload()
    if not os.path.isdir(racine) or not os.listdir(racine):
        rapport["avertissements"].append(
            "aucun fichier dans %s : static/upload/ de l'ancienne application "
            "n'a pas été copié" % racine)
        return
    for page in db.session.scalars(select(Page)).all():
        dossier = os.path.join(racine, page.slug)
        if not os.path.isdir(dossier):
            continue
        connus = {fichier.nom for fichier in page.fichiers}
        for nom in sorted(os.listdir(dossier)):
            chemin = os.path.join(dossier, nom)
            if nom in connus or not os.path.isfile(chemin):
                continue
            page.fichiers.append(PageFichier(
                nom=nom,
                date_ajout=datetime.datetime.fromtimestamp(os.path.getmtime(chemin), TZ)))
            rapport["fichiers"] += 1


def renseigne_logins(rapport):
    """
    Renseigne le login des auteurs de pages, de révisions et de brèves qui n'en ont pas,
    d'après leur nom (cn) dans l'annuaire LDAP.
    """
    colonnes = (
        (Page, Page.auteur_creation, Page.login_creation),
        (Page, Page.auteur_modification, Page.login_modification),
        (PageRevision, PageRevision.auteur, PageRevision.login),
        (Breve, Breve.auteur, Breve.login),
    )
    noms = set()
    for _, auteur, login in colonnes:
        noms.update(db.session.scalars(
            select(auteur).where(auteur.isnot(None), login.is_(None)).distinct()))
    if not noms:
        return
    try:
        logins = logins_par_nom(sorted(noms))
    except LDAPException as err:
        rapport["avertissements"].append(
            "annuaire LDAP injoignable (%s) : logins des auteurs non renseignés, "
            "relancer avec --logins" % err)
        return
    for modele, auteur, login in colonnes:
        for nom, valeur in logins.items():
            rapport["logins"] += db.session.execute(
                update(modele).where(auteur == nom, login.is_(None))
                .values({login: valeur})).rowcount
    for nom in sorted(noms - set(logins)):
        rapport["avertissements"].append(
            "auteur %r introuvable (ou ambigu) dans l'annuaire : sans login, ses "
            "pages ne sont supprimables que par un administrateur et ses brèves "
            "n'apparaissent pas dans « Mes brèves »" % nom)


def base_non_vide(avec_menu=True):
    return any(
        db.session.scalar(select(func.count()).select_from(modele))
        for modele in (Page, Breve)
    ) or (avec_menu and db.session.scalar(
        select(func.count()).select_from(Menu).where(Menu.code == MENU_CODE)))


def vide_tables(avec_menu=True):
    db.session.execute(text(
        "TRUNCATE page, page_revision, page_fichier, breve RESTART IDENTITY"))
    if avec_menu:
        db.session.execute(Menu.__table__.delete().where(Menu.code == MENU_CODE))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    parser.add_argument(
        "--source",
        default=os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "installation", "ancien_intranet"),
        help="dossier du contenu de l'ancienne application (pages/, breves/, "
             "static/menu.json) ; défaut : installation/ancien_intranet/")
    parser.add_argument(
        "--simulation", action="store_true",
        help="lit et contrôle tout, affiche le bilan, n'enregistre rien")
    parser.add_argument(
        "--remplacer", action="store_true",
        help="vide les pages, révisions, fichiers, brèves et le menu avant d'importer")
    parser.add_argument(
        "--contenu-seul", action="store_true",
        help="vide et réimporte seulement les pages et les brèves ; menus, "
             "applications par défaut et personnelles, capsules intacts")
    parser.add_argument(
        "--fichiers", action="store_true",
        help="rattache seulement aux pages en base les fichiers de static/upload/ du back")
    parser.add_argument(
        "--logins", action="store_true",
        help="renseigne seulement le login LDAP des auteurs de pages et de brèves qui n'en ont pas")
    args = parser.parse_args()

    if args.logins:
        rapport = {"logins": 0, "avertissements": []}
        with get_app().app_context():
            renseigne_logins(rapport)
            for message in rapport["avertissements"]:
                print("ATTENTION :", message)
            print("Logins renseignés : %d" % rapport["logins"])
            if args.simulation:
                db.session.rollback()
                print("Simulation : rien n'a été enregistré.")
            else:
                db.session.commit()
        return

    if args.fichiers:
        rapport = {"fichiers": 0, "avertissements": []}
        with get_app().app_context():
            importe_fichiers(rapport)
            for message in rapport["avertissements"]:
                print("ATTENTION :", message)
            print("Fichiers rattachés : %d" % rapport["fichiers"])
            if args.simulation:
                db.session.rollback()
                print("Simulation : rien n'a été enregistré.")
            else:
                db.session.commit()
        return

    for attendu in ("pages", "breves"):
        if not os.path.isdir(os.path.join(args.source, attendu)):
            sys.exit("Dossier introuvable : %s" % os.path.join(args.source, attendu))

    rapport = {
        "pages": 0, "revisions": 0, "fichiers": 0, "breves": 0, "menu": 0, "defauts": 0, "logins": 0,
        "pages_sans_auteur": 0, "revisions_sans_auteur": 0, "revisions_sans_date": 0,
        "avertissements": [],
    }

    with get_app().app_context():
        avec_menu = not args.contenu_seul
        if base_non_vide(avec_menu):
            if not (args.remplacer or args.contenu_seul):
                sys.exit(
                    "La base contient déjà des pages, des brèves ou un menu.\n"
                    "Relancer avec --remplacer pour les SUPPRIMER et réimporter.")
            vide_tables(avec_menu)

        importe_pages(args.source, rapport)
        importe_breves(args.source, rapport)
        if avec_menu:
            importe_menu(args.source, rapport)
        db.session.flush()
        importe_fichiers(rapport)
        renseigne_logins(rapport)

        for message in rapport["avertissements"]:
            print("ATTENTION :", message)
        print("Pages      : %d (dont %d sans auteur connu)"
              % (rapport["pages"], rapport["pages_sans_auteur"]))
        print("Révisions  : %d (dont %d sans auteur connu, %d datées par le nom du fichier)"
              % (rapport["revisions"], rapport["revisions_sans_auteur"],
                 rapport["revisions_sans_date"]))
        print("Fichiers   : %d" % rapport["fichiers"])
        print("Logins     : %d auteurs de pages, de révisions et de brèves" % rapport["logins"])
        print("Brèves     : %d" % rapport["breves"])
        if avec_menu:
            print("Menu       : %d entrées de premier niveau" % rapport["menu"])
            print("Par défaut : %d applications" % rapport["defauts"])
        else:
            print("Menus et capsules : non touchés.")

        if args.simulation:
            db.session.rollback()
            print("Simulation : rien n'a été enregistré.")
        else:
            db.session.commit()
            print("Import enregistré.")


if __name__ == "__main__":
    main()
