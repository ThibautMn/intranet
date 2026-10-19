"""
sérialisation capsules
"""

from marshmallow_sqlalchemy import SQLAlchemyAutoSchema

from .models import Capsule


class CapsuleSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Capsule
        dump_only = ("id", "date_modification")
