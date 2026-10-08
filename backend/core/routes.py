"""
Routes coeur de l'application
"""

from flask import Blueprint, jsonify

main = Blueprint("main", __name__)


@main.route("/")
def index():
    return jsonify({"app": "intranet", "status": "ok"})
