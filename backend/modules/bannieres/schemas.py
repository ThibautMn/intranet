"""
sérialisation bannières
"""

from marshmallow import fields
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema

from core.utils import url_upload
from .models import DOSSIER, Banniere


class BanniereSchema(SQLAlchemyAutoSchema):
    url = fields.Function(lambda obj: url_upload(DOSSIER, obj.fichier), dump_only=True)

    class Meta:
        model = Banniere
        dump_only = ("id", "fichier", "date_creation")
