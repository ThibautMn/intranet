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
        # logins : droits seulement, jamais publiés (lecture des pages ouverte à tous)
        exclude = ("login",)
        dump_only = ("id", "date")


class PageFichierSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = PageFichier
        include_fk = True
        dump_only = ("id", "date_ajout")

    url = fields.String(dump_only=True)


class PageSchema(ContenuSchema):
    """
    Page complète, avec ses fichiers (les révisions se demandent à part).
    """
    class Meta:
        model = Page
        exclude = ("recherche", "login_creation", "login_modification")
        dump_only = (
            "id", "date_creation", "date_modification", "date_signalement",
            "modifiee_par_autres")

    fichiers = fields.Nested(PageFichierSchema, many=True, dump_only=True)


class PageResumeSchema(SQLAlchemyAutoSchema):
    """
    Page sans son contenu, pour les listes et les résultats de recherche.
    """
    class Meta:
        model = Page
        fields = (
            "id", "slug", "titre", "date_creation", "date_modification",
            "date_signalement")


class PageOrphelineSchema(PageResumeSchema):
    """
    Résumé d'une page avec le nom de ses auteurs (liste des pages orphelines).
    """
    class Meta(PageResumeSchema.Meta):
        fields = PageResumeSchema.Meta.fields + ("auteur_creation", "auteur_modification")
