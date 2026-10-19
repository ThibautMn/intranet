"""
sérialisation capsules
"""

from core.schemas import ContenuSchema
from .models import Capsule


class CapsuleSchema(ContenuSchema):
    class Meta:
        model = Capsule
        dump_only = ("id", "date_modification")
