"""
mapping pages
"""

from sqlalchemy.dialects.postgresql import TSVECTOR

from server import db

# nombre de révisions conservées par page : les plus anciennes sont supprimées
MAX_REVISIONS = 5


class Page(db.Model):
    """
    Page de l'intranet.

    `contenu` porte la version courante ; les versions précédentes sont
    conservées dans PageRevision.
    """
    __tablename__ = "page"
    id = db.Column(db.Integer, primary_key=True)
    # identifiant de la page dans l'URL (ex. "pnc_organigramme")
    slug = db.Column(db.Unicode(100), nullable=False, unique=True)
    titre = db.Column(db.Unicode(255), nullable=False)
    # HTML produit par l'éditeur visuel
    contenu = db.Column(db.UnicodeText, nullable=False, server_default="")
    date_creation = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    auteur_creation = db.Column(db.Unicode(150))
    date_modification = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    auteur_modification = db.Column(db.Unicode(150))
    # renseignée quand l'auteur demande à signaler la modification : alimente
    # la liste des dernières mises à jour
    date_signalement = db.Column(db.DateTime(timezone=True), index=True)
    # index plein texte, calculé par PostgreSQL (le titre pèse plus que le
    # contenu ; l'analyseur de texte ignore les balises HTML ; la configuration
    # french_unaccent, créée par la migration f1c7a2e9d4b3, ignore les accents)
    recherche = db.Column(
        TSVECTOR,
        db.Computed(
            "setweight(to_tsvector('french_unaccent', coalesce(titre, '')), 'A') || "
            "setweight(to_tsvector('french_unaccent', coalesce(contenu, '')), 'B')",
            persisted=True))

    revisions = db.relationship(
        "PageRevision",
        back_populates="page",
        cascade="all, delete-orphan",
        order_by="PageRevision.date.desc()")
    fichiers = db.relationship(
        "PageFichier",
        back_populates="page",
        cascade="all, delete-orphan",
        order_by="PageFichier.nom")

    __table_args__ = (
        db.Index("ix_page_recherche", "recherche", postgresql_using="gin"),
    )

    def ajoute_revision(self, revision):
        """
        Ajoute une révision et supprime les plus anciennes au-delà de
        MAX_REVISIONS.
        """
        self.revisions.append(revision)
        self.revisions.sort(key=lambda rev: rev.date, reverse=True)
        del self.revisions[MAX_REVISIONS:]


class PageRevision(db.Model):
    """
    Ancienne version du contenu d'une page.
    """
    __tablename__ = "page_revision"
    id = db.Column(db.Integer, primary_key=True)
    page_id = db.Column(
        db.Integer,
        db.ForeignKey("page.id", ondelete="CASCADE"),
        nullable=False,
        index=True)
    contenu = db.Column(db.UnicodeText, nullable=False)
    # date et auteur de l'enregistrement de cette version
    date = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    auteur = db.Column(db.Unicode(150))

    page = db.relationship("Page", back_populates="revisions")


class PageFichier(db.Model):
    """
    Fichier téléversé, rattaché à une page (stocké dans UPLOAD_DIR/<slug>/<nom>).
    """
    __tablename__ = "page_fichier"
    id = db.Column(db.Integer, primary_key=True)
    page_id = db.Column(
        db.Integer,
        db.ForeignKey("page.id", ondelete="CASCADE"),
        nullable=False,
        index=True)
    nom = db.Column(db.Unicode(255), nullable=False)
    date_ajout = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    auteur = db.Column(db.Unicode(150))

    page = db.relationship("Page", back_populates="fichiers")

    __table_args__ = (
        db.UniqueConstraint("page_id", "nom", name="uq_page_fichier_page_id_nom"),
    )
