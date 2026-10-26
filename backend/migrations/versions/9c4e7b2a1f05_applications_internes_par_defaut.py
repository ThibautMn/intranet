"""applications internes par defaut

Revision ID: 9c4e7b2a1f05
Revises: e2efda422321
Create Date: 2026-10-26 10:00:00.000000

"""
import json
import unicodedata
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '9c4e7b2a1f05'
down_revision: Union[str, None] = 'e2efda422321'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

GROUPE = "Applications internes"


def _normalise(texte):
    texte = unicodedata.normalize("NFD", texte)
    return "".join(c for c in texte if not unicodedata.combining(c)).strip().lower()


def _groupe(elements, label):
    """
    Premier groupe portant ce libellé (sans casse ni accents), à n'importe
    quelle profondeur ; None s'il n'y en a pas
    """
    for element in elements:
        if element.get("type") != "group":
            continue
        if _normalise(element.get("label", "")) == _normalise(label):
            return element
        for colonne in element.get("columns", []):
            trouve = _groupe(colonne, label)
            if trouve:
                return trouve
    return None


def upgrade() -> None:
    # La bande commune « Applications internes » de l'accueil disparaît : ses
    # liens (menu « accueil », ou à défaut le groupe de même nom du menu
    # principal, que la bande reprenait tant que « accueil » était vide)
    # deviennent des applications par défaut pour tout le monde, placées avant
    # les autres. Le menu principal n'est pas modifié.
    connexion = op.get_bind()
    menus = dict(connexion.execute(sa.text(
        "SELECT code, contenu FROM menu WHERE code IN ('accueil', 'principal')")).all())
    source = menus.get("accueil") or menus.get("principal") or []
    groupe = _groupe(source, GROUPE)
    liens = [
        lien for colonne in (groupe["columns"] if groupe else []) for lien in colonne
        if lien.get("type") == "link"]
    adresses = set(connexion.execute(sa.text("SELECT lien->>'target' FROM menu_defaut")).scalars())
    nouveaux = []
    for lien in liens:
        if lien["target"] in adresses:
            continue
        adresses.add(lien["target"])
        nouveaux.append({cle: valeur for cle, valeur in lien.items() if cle != "desactive"})
    if nouveaux:
        connexion.execute(
            sa.text("UPDATE menu_defaut SET position = position + :n"), {"n": len(nouveaux)})
        for position, lien in enumerate(nouveaux, start=1):
            connexion.execute(
                sa.text("INSERT INTO menu_defaut (position, lien) VALUES (:position, CAST(:lien AS jsonb))"),
                {"position": position, "lien": json.dumps(lien, ensure_ascii=False)})
    connexion.execute(sa.text("DELETE FROM menu WHERE code = 'accueil'"))


def downgrade() -> None:
    # pas de retour : les applications par défaut ont pu être distribuées
    # et modifiées depuis
    pass
