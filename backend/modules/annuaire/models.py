"""
mapping de l'annuaire de tizoutis (base « annuaire », lecture seule)

Copie simplifiée des modèles de tizoutis (modules/annuaire/models.py) : les
tables appartiennent à tizoutis, qui les crée et les modifie. Elles sont dans
une autre base : leur MetaData, distincte de db.metadata (alembic les ignore
donc), porte la clé « annuaire » de SQLALCHEMY_BINDS, que la session de
Flask-SQLAlchemy suit pour choisir la connexion.
"""

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

from server import db


class AnnuaireModel(DeclarativeBase):
    metadata = MetaData(info={"bind_key": "annuaire"})


class RelationEntite(AnnuaireModel):
    __tablename__ = "ann_relations"
    id_parent = db.Column(db.Integer, db.ForeignKey("ann_entite.id"), primary_key=True)
    id_enfant = db.Column(db.Integer, db.ForeignKey("ann_entite.id"), primary_key=True)


class Entite(AnnuaireModel):
    """
    Groupe de l'annuaire, et classe mère des autres types d'entités
    (héritage joint, discriminé par type_entite)
    """
    __tablename__ = "ann_entite"
    __mapper_args__ = {
        "polymorphic_identity": "entite",
        "polymorphic_on": "type_entite",
    }
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column("_nom", db.Unicode(length=255))
    # « nom prénom » pour un correspondant, nom sinon (calculé par tizoutis)
    label = db.Column("nom_complet", db.Unicode(length=255))
    type_entite = db.Column(db.Unicode(50))
    observations = db.Column(db.Unicode(length=1000))
    # entités contenues dans ce groupe ; backref parents : groupes de l'entité
    relations = db.relationship(
        "Entite",
        secondary="ann_relations",
        primaryjoin=id == RelationEntite.id_parent,
        secondaryjoin=id == RelationEntite.id_enfant,
        join_depth=0,
        backref="parents",
    )


class Commune(Entite):
    __tablename__ = "ann_commune"
    __mapper_args__ = {"polymorphic_identity": "commune"}
    id_entite = db.Column(db.Integer, db.ForeignKey("ann_entite.id"), primary_key=True)
    adresse = db.Column(db.Unicode(length=255))
    adresse2 = db.Column(db.Unicode(length=255))
    code_postal = db.Column(db.Unicode(length=50))
    telephone = db.Column(db.Unicode(length=20))
    email = db.Column(db.Unicode(length=255))
    site_internet = db.Column(db.Unicode(length=255))


class Correspondant(Entite):
    __tablename__ = "ann_correspondant"
    __mapper_args__ = {"polymorphic_identity": "correspondant"}
    id_entite = db.Column(db.Integer, db.ForeignKey("ann_entite.id"), primary_key=True)
    civilite = db.Column(db.Unicode(length=50))
    organisme = db.Column(db.UnicodeText)
    prenom = db.Column(db.Unicode(length=100))
    adresse = db.Column(db.Unicode(length=255))
    adresse2 = db.Column(db.Unicode(length=255))
    code_postal = db.Column(db.Unicode(length=50))
    telephone = db.Column(db.Unicode(length=20))
    mobile = db.Column(db.Unicode(length=20))
    email = db.Column(db.Unicode(length=255))
    fonction = db.Column(db.UnicodeText)


class Entreprise(Entite):
    __tablename__ = "ann_entreprise"
    __mapper_args__ = {"polymorphic_identity": "entreprise"}
    id_entite = db.Column(db.Integer, db.ForeignKey("ann_entite.id"), primary_key=True)
    nom_gerant = db.Column(db.Unicode(length=100))
    prenom_gerant = db.Column(db.Unicode(length=100))
    fonction_gerant = db.Column(db.Unicode(length=255))
    adresse = db.Column(db.Unicode(length=255))
    adresse2 = db.Column(db.Unicode(length=255))
    code_postal = db.Column(db.Unicode(length=50))
    telephone = db.Column(db.Unicode(length=20))
    telephone2 = db.Column(db.Unicode(length=20))
    email = db.Column(db.Unicode(length=255))
    alt_email = db.Column(db.Unicode(length=255))
    site_internet = db.Column(db.Unicode(length=255))
