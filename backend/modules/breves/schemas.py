"""
sérialisation brèves
"""

from core.schemas import ContenuSchema
from .models import Breve


class BreveSchema(ContenuSchema):
    class Meta:
        model = Breve
        exclude = ("recherche",)
        dump_only = ("id", "date_publication", "archivee")
