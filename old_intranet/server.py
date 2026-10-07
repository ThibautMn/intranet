from flask import Flask, request, redirect, url_for, g
from itsdangerous import (
        TimedSerializer,
        SignatureExpired,
        BadSignature)

import config
from routes import base, admin, breves, outils
from utils.auth import AuthUser

app = Flask('__name__')


app.register_blueprint(base.views)
app.register_blueprint(admin.views)
app.register_blueprint(breves.views, url_prefix='/breves')
app.register_blueprint(outils.views, url_prefix='/outils')


@app.before_request
def _check_user():
    g.user = None
    serializer = TimedSerializer(config.SECRET_KEY)

    try:
        userdata = serializer.loads(request.cookies.get('user', None))
        g.user = AuthUser(userdata)
    except SignatureExpired:
        return redirect(url_for('main.login_view'))
    except BadSignature:
        g.user = AuthUser()
    except TypeError:
        g.user = AuthUser()


if __name__ == '__main__':
    from flask_script import Manager
    Manager(app).run()
