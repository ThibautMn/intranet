"""
sérialisation brèves
"""

from flask import g
from marshmallow import fields

from core.schemas import ContenuSchema
from .models import Breve


class BreveSchema(ContenuSchema):
    # l'utilisateur connecté peut-il modifier cette brève (auteur ou admin)
    modifiable = fields.Function(lambda breve: breve.modifiable_par(g.user), dump_only=True)

    class Meta:
        model = Breve
        # login : droits seulement, jamais publié
        exclude = ("recherche", "login")
        dump_only = ("id", "date_publication", "archivee")
