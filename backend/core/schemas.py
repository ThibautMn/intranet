"""
sérialisation commune
"""

from marshmallow import fields
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema

from core.contenu import render


class ContenuSchema(SQLAlchemyAutoSchema):
    """
    Objet dont le `contenu` HTML est renvoyé aussi sous sa forme à afficher
    (`html`, voir core.contenu.render).
    """
    html = fields.Function(lambda obj: render(obj.contenu), dump_only=True)
