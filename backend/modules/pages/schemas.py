"""
sérialisation pages
"""

from marshmallow import fields
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema

from .models import Page, PageFichier, PageRevision


class PageRevisionSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = PageRevision
        include_fk = True
        dump_only = ("id", "date")


class PageFichierSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = PageFichier
        include_fk = True
        dump_only = ("id", "date_ajout")


class PageSchema(SQLAlchemyAutoSchema):
    """
    Page complète, avec ses fichiers (les révisions se demandent à part).
    """
    class Meta:
        model = Page
        exclude = ("recherche",)
        dump_only = (
            "id", "date_creation", "date_modification", "date_signalement")

    fichiers = fields.List(fields.Nested(PageFichierSchema), dump_only=True)


class PageResumeSchema(SQLAlchemyAutoSchema):
    """
    Page sans son contenu, pour les listes et les résultats de recherche.
    """
    class Meta:
        model = Page
        fields = ("id", "slug", "titre", "date_modification", "date_signalement")
