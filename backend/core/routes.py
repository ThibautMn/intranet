"""
Routes coeur de l'application
"""

from flask import Blueprint, jsonify, request

from core.auth.utils import check_auth
from core.markdown import render

main = Blueprint("main", __name__)


@main.route("/")
def index():
    return jsonify({"app": "intranet", "status": "ok"})


@main.route("/markdown", methods=["POST"])
@check_auth()
def markdown_view():
    """
    Prévisualisation : convertit une source Markdown en HTML.

    Données POST attendues : {"contenu": str}
    Retour : {"html": str}
    """
    data = request.get_json(silent=True) or {}
    return {"html": render(str(data.get("contenu") or ""))}
