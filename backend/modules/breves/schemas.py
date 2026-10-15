"""
sérialisation brèves
"""

from marshmallow_sqlalchemy import SQLAlchemyAutoSchema

from .models import Breve


class BreveSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Breve
        exclude = ("recherche",)
        dump_only = ("id", "date_publication", "archivee")
