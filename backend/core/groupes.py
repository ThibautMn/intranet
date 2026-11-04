"""
Réservation d'un contenu à des groupes LDAP (capsules, applications par défaut)
"""

from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import declared_attr

from server import db


class ReserveAuxGroupes:
    """
    Mixin des modèles réservables à des groupes LDAP : ajoute la colonne `groupes`.

    `groupes` contient des noms de groupes LDAP en minuscules ; vide, le contenu
    est destiné à tout le monde.
    """

    @declared_attr
    def groupes(cls):
        return db.Column(ARRAY(db.Unicode(100)), nullable=False, server_default="{}")

    def pour_groupes(self, groupes):
        """
        Vrai si un membre de `groupes` (ensemble de noms en minuscules) est concerné
        """
        return not self.groupes or bool(set(self.groupes) & groupes)

    @classmethod
    def groupes_utilises(cls):
        """
        Noms de groupes (distincts) déjà utilisés par les lignes de la table
        """
        return db.session.scalars(db.select(db.func.unnest(cls.groupes)).distinct())
