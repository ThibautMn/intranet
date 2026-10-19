"""
sérialisation pages
"""

from marshmallow import fields
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema

from core.schemas import ContenuSchema

from .models import Page, PageFichier, PageRevision


class PageRevisionSchema(ContenuSchema):
    class Meta:
        model = PageRevision
        include_fk = True
        dump_only = ("id", "date")


class PageFichierSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = PageFichier
        include_fk = True
        dump_only = ("id", "date_ajout")


class PageSchema(ContenuSchema):
    """
    Page complète, avec ses fichiers (les révisions se demandent à part).
    """
    class Meta:
        model = Page
        exclude = ("recherche",)
        dump_only = (
            "id", "date_creation", "date_modification", "date_signalement",
            "modifiee_par_autres")

    fichiers = fields.Method("get_fichiers", dump_only=True)

    def get_fichiers(self, page):
        fichiers = PageFichierSchema(many=True).dump(page.fichiers)
        for fichier in fichiers:
            fichier["url"] = "/static/upload/%s/%s" % (page.slug, fichier["nom"])
        return fichiers


class PageResumeSchema(SQLAlchemyAutoSchema):
    """
    Page sans son contenu, pour les listes et les résultats de recherche.
    """
    class Meta:
        model = Page
        fields = (
            "id", "slug", "titre", "date_creation", "date_modification",
            "date_signalement")
