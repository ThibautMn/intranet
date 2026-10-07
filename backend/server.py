"""
Démarrage de l'application
"""

import flask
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
    from core import routes
    from core.auth import routes as auth_routes  # noqa

    app.register_blueprint(routes.main)

    # Import des modules applicatifs
    import modules  # noqa

    for prefix, blueprint in registered_modules.items():
        app.register_blueprint(blueprint, url_prefix=prefix)

    app_globals["app"] = app
    return app


app = get_app()

if __name__ == "__main__":
    app.run()
