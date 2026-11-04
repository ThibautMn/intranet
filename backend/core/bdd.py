"""
Utilitaires de base de données
"""

from sqlalchemy.dialects.postgresql import insert

from server import db


def ligne_verrouillee(modele, cle, **valeurs_initiales):
    """
    Ligne de `modele` dont la clé primaire vaut `cle` (dict {colonne: valeur}),
    créée avec `valeurs_initiales` si elle n'existe pas, puis verrouillée
    (SELECT … FOR UPDATE) jusqu'à la fin de la transaction et relue
    (populate_existing). Le verrou évite que deux requêtes simultanées du même
    utilisateur (deux onglets) modifient la ligne en même temps.
    """
    db.session.execute(
        insert(modele).values(**cle, **valeurs_initiales).on_conflict_do_nothing())
    return db.session.scalars(
        db.select(modele)
        .where(*(getattr(modele, colonne) == valeur for colonne, valeur in cle.items()))
        .with_for_update()
        .execution_options(populate_existing=True)).one()
