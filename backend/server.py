"""
Démarrage de l'application
"""

import flask
from werkzeug.exceptions import HTTPException
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
cors = CORS()

app_globals = {}


def get_app():
    if app_globals.get("app", False):
        return app_globals["app"]
    app = flask.Flask(__name__)
    app.config.from_pyfile("./config.py")

    db.init_app(app)
    cors.init_app(app, origins=app.config.get("CORS_ORIGINS", []))

    # Import des modules coeur
    from core.utils import registered_modules
    from core.auth import routes as auth_routes  # noqa
    from core import routes

    app.register_blueprint(routes.main)

    @app.errorhandler(HTTPException)
    def erreur_http(err):
        # erreurs HTTP (abort, get_or_404…) en JSON : {"err": description}
        response = err.get_response()
        response.data = flask.json.dumps({"err": err.description})
        response.content_type = "application/json"
        return response

    # Import des modules applicatifs
    import modules  # noqa

    for prefix, blueprint in registered_modules.items():
        app.register_blueprint(blueprint, url_prefix=prefix)

    app_globals["app"] = app
    return app


app = get_app()

if __name__ == "__main__":
    app.run()
