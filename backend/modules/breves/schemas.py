"""
sérialisation brèves
"""

from core.schemas import ContenuSchema
from .models import Breve


class BreveSchema(ContenuSchema):
    class Meta:
        model = Breve
        # login : droits seulement, jamais publié
        exclude = ("recherche", "login")
        dump_only = ("id", "date_publication", "archivee")
