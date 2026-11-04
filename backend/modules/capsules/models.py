"""
mapping capsules
"""

from server import db
from core.groupes import ReserveAuxGroupes

# niveaux de capsules, dans l'ordre où un utilisateur les parcourt
NIVEAUX = ("nouvel_arrivant", "agent")
# nombre de passages dans un niveau tant qu'il n'a pas été réglé
NB_CYCLES_DEFAUT = 2


class Capsule(ReserveAuxGroupes, db.Model):
    """
    Capsule informative : texte court affiché au-dessus des brèves de
    l'accueil (bons usages, fonctionnement interne, nouveautés…). Chaque
    utilisateur connecté en voit une par jour, dans l'ordre de `position`
    (voir routes.py).
    """
    __tablename__ = "capsule"
    id = db.Column(db.Integer, primary_key=True)
    # "nouvel_arrivant" ou "agent"
    niveau = db.Column(db.Unicode(20), nullable=False, index=True)
    # ordre d'affichage dans le niveau
    position = db.Column(db.Integer, nullable=False, server_default="0")
    titre = db.Column(db.Unicode(255))
    # HTML produit par l'éditeur visuel
    contenu = db.Column(db.UnicodeText, nullable=False, server_default="")
    # une capsule inactive n'est montrée à personne
    active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())
    auteur = db.Column(db.Unicode(150))
    # sert à montrer une nouvelle capsule à tout le monde dès le lendemain
    date_creation = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    date_modification = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=db.func.now(),
        onupdate=db.func.now())

    def visible_par(self, groupes):
        """
        Vrai si un utilisateur membre de `groupes` (en minuscules) peut voir la capsule
        """
        return self.active and self.pour_groupes(groupes)


class CapsuleNiveau(db.Model):
    """
    Réglage d'un niveau de capsules, modifiable depuis la page de gestion
    """
    __tablename__ = "capsule_niveau"
    niveau = db.Column(db.Unicode(20), primary_key=True)
    # nombre de passages d'un utilisateur dans les capsules du niveau :
    # -1 sans fin, 0 niveau désactivé
    nb_cycles = db.Column(db.Integer, nullable=False, server_default=str(NB_CYCLES_DEFAUT))

    @staticmethod
    def cycles():
        """
        {niveau: nombre de passages} pour tous les niveaux
        """
        regles = dict(db.session.execute(
            db.select(CapsuleNiveau.niveau, CapsuleNiveau.nb_cycles)).all())
        return {niveau: regles.get(niveau, NB_CYCLES_DEFAUT) for niveau in NIVEAUX}


class CapsuleSuivi(db.Model):
    """
    Avancement d'un utilisateur (reconnu à son identifiant LDAP) dans les
    capsules : niveau et cycle en cours, dernière capsule montrée et jour où
    elle l'a été. On ne garde pas de clé étrangère vers la capsule : sa
    position et son identifiant suffisent à trouver la suivante, même si
    elle a été supprimée depuis.
    """
    __tablename__ = "capsule_suivi"
    login = db.Column(db.Unicode(100), primary_key=True)
    niveau = db.Column(db.Unicode(20), nullable=False, server_default=NIVEAUX[0])
    # numéro du passage dans les capsules du niveau, à partir de 1
    cycle = db.Column(db.Integer, nullable=False, server_default="1")
    # dernière capsule montrée dans ce cycle (NULL : aucune encore)
    capsule_id = db.Column(db.Integer)
    position = db.Column(db.Integer)
    date_vue = db.Column(db.Date)
    # dernière capsule montrée hors séquence (nouvelle capsule du lendemain) :
    # elle ne déplace pas capsule_id / position, la séquence reprend ensuite
    nouvelle_id = db.Column(db.Integer)
    # instant de la dernière attribution ; une capsule créée après est « nouvelle »
    vu_le = db.Column(db.DateTime(timezone=True))

    def recommence(self, niveau=None):
        """
        Repart du début du cycle en cours ; avec `niveau`, passe à ce niveau,
        au cycle 1.
        """
        self.capsule_id = self.position = None
        if niveau is not None:
            self.niveau, self.cycle = niveau, 1

    def place(self, capsule):
        """
        Note `capsule` comme dernière capsule montrée du cycle
        """
        self.capsule_id, self.position = capsule.id, capsule.position
