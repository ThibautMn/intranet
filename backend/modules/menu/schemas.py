"""
sérialisation menu
"""

from marshmallow_sqlalchemy import SQLAlchemyAutoSchema

from .models import Menu


class MenuSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Menu
        dump_only = ("id", "date_modification")
