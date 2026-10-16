"""
sérialisation de l'annuaire (lecture seule)
"""

from marshmallow import fields
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema

from .models import Entite, Commune, Correspondant, Entreprise


def format_telephone(tel):
    """
    Numéro regroupé par paires de chiffres : "0123456789" → "01 23 45 67 89"
    (repris de tizoutis, core.utils.formatting.format_phone)
    """
    try:
        tel = tel.replace(" ", "").replace(".", "").replace("/", "").replace("-", "")
        return " ".join(a + b for a, b in zip(tel[::2], tel[1::2]))
    except Exception:
        return tel


class TelephoneField(fields.Field):
    def _serialize(self, value, attr, obj, **kwargs):
        return format_telephone(value)


class RelationsField(fields.Field):
    """
    Groupes (`parents`) ou membres (`relations`) d'une entité : [{id, label}]
    """

    def _serialize(self, value, attr, obj, **kwargs):
        return [{"id": e.id, "label": e.label} for e in (value or []) if e]


class EntiteSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Entite

    parents = RelationsField()
    relations = RelationsField()


class CommuneSchema(EntiteSchema):
    class Meta:
        model = Commune
        exclude = ("id_entite",)

    telephone = TelephoneField()


class CorrespondantSchema(EntiteSchema):
    class Meta:
        model = Correspondant
        exclude = ("id_entite",)

    telephone = TelephoneField()
    mobile = TelephoneField()


class EntrepriseSchema(EntiteSchema):
    class Meta:
        model = Entreprise
        exclude = ("id_entite",)

    telephone = TelephoneField()
    telephone2 = TelephoneField()
