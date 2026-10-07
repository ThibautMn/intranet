#!/usr/bin/env python3
"""
Lit installation/config_installation.yaml et produit les fichiers de
configuration de l'installation.

Usage : generate_configs.py <commande> <config_installation.yaml>

Commandes :
    check       vérifie que les valeurs obligatoires sont renseignées
    shell-vars  affiche les valeurs sous forme de variables shell CFG_*
    backend     affiche backend/config.py
    frontend    affiche frontend/src/config.js
    systemd     affiche le service systemd
    nginx       affiche la configuration nginx
"""

import re
import shlex
import sys
from urllib.parse import quote

REQUIRED = [
    "domain",
    "public_url",
    "back_listen_ip",
    "back_port",
    "gunicorn_workers",
    "secret_key",
    "db_host",
    "db_port",
    "db_name",
    "db_user",
    "db_password",
    "install_dir",
    "system_user",
]


def parse_value(raw):
    raw = raw.strip()
    if raw[:1] == '"':
        end = raw.find('"', 1)
        while end > 0 and raw[end - 1] == "\\":
            end = raw.find('"', end + 1)
        if end < 0:
            raise ValueError("guillemet non fermé")
        return raw[1:end].replace('\\"', '"').replace("\\\\", "\\")
    if raw[:1] == "'":
        end = raw.find("'", 1)
        if end < 0:
            raise ValueError("guillemet non fermé")
        return raw[1:end]
    return raw.split("#", 1)[0].strip()


def load(path):
    conf = {}
    with open(path, "r", encoding="utf-8") as fp:
        for num, line in enumerate(fp, 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            match = re.match(r"^([a-z0-9_]+)\s*:(.*)$", line.rstrip("\n"))
            if not match:
                sys.exit("%s:%d : ligne illisible (attendu `cle: valeur`)" % (path, num))
            try:
                conf[match.group(1)] = parse_value(match.group(2))
            except ValueError as err:
                sys.exit("%s:%d : %s" % (path, num, err))
    return conf


def is_true(conf, key):
    return conf.get(key, "").lower() == "true"


def use_tls(conf):
    return bool(conf.get("ssl_certificate")) and not is_true(conf, "behind_proxy")


def check(conf):
    errors = ["%s : valeur obligatoire manquante" % key for key in REQUIRED if not conf.get(key)]
    if conf.get("domain") and not re.match(r"^[a-zA-Z0-9.-]+$", conf["domain"]):
        errors.append("domain : nom de domaine ou IP seul, sans schéma, port ni chemin")
    if conf.get("public_url"):
        if not re.match(r"^https?://", conf["public_url"]):
            errors.append("public_url : doit commencer par http:// ou https://")
        if conf["public_url"].endswith("/"):
            errors.append("public_url : pas de / final")
    if conf.get("oidc_discovery_url"):
        for key in ("oidc_client_id", "oidc_client_secret", "ldap_server", "ldap_user", "ldap_pass"):
            if not conf.get(key):
                errors.append("%s : obligatoire quand oidc_discovery_url est renseigné" % key)
    for key in ("back_port", "db_port", "gunicorn_workers", "session_days"):
        if conf.get(key) and not conf[key].isdigit():
            errors.append("%s : nombre entier attendu" % key)
    if bool(conf.get("ssl_certificate")) != bool(conf.get("ssl_certificate_key")):
        errors.append("ssl_certificate et ssl_certificate_key vont ensemble")
    if conf.get("ssl_certificate") and is_true(conf, "behind_proxy"):
        errors.append("behind_proxy: true est incompatible avec ssl_certificate")
    if use_tls(conf) and not conf.get("public_url", "").startswith("https://"):
        errors.append("public_url : doit être en https:// quand ssl_certificate est renseigné")
    if errors:
        sys.exit("\n".join(errors))
    print("config_installation.yaml : OK")


def shell_vars(conf):
    for key, value in sorted(conf.items()):
        print("CFG_%s=%s" % (key.upper(), shlex.quote(value)))


def backend(conf):
    db_uri = "postgresql://%s:%s@%s:%s/%s" % (
        quote(conf["db_user"], safe=""),
        quote(conf["db_password"], safe=""),
        conf["db_host"],
        conf["db_port"],
        conf["db_name"],
    )
    lines = [
        "'''",
        "Fichier de configuration générale de l'application",
        "",
        "GÉNÉRÉ par installation/install.sh depuis config_installation.yaml :",
        "ne pas modifier à la main, il est réécrit à chaque installation.",
        "'''",
        "",
        "SQLALCHEMY_DATABASE_URI = %r" % db_uri,
        "SQLALCHEMY_TRACK_MODIFICATIONS = False",
        "",
        "SECRET_KEY = %r" % conf["secret_key"],
        "",
        "# front et API servis sous le même domaine : aucune origine tierce",
        "CORS_ORIGINS = []",
        "",
        "UPLOAD_DIR = 'static/upload'",
        "",
        "LDAP_SERVER = %r" % conf.get("ldap_server", ""),
        "LDAP_PREFIX = %r" % conf.get("ldap_prefix", ""),
        "LDAP_USER = %r" % conf.get("ldap_user", ""),
        "LDAP_PASS = %r" % conf.get("ldap_pass", ""),
        "LDAP_BASE_PATH = %r" % conf.get("ldap_base_path", ""),
        "",
        "ADMIN_GROUPS = %r" % [
            g.strip() for g in conf.get("admin_groups", "admin-intranet").split(",") if g.strip()],
        "MAX_CONTENT_LENGTH = 50 * 1024 * 1024",
        "",
        "SESSION_DAYS = %d" % int(conf.get("session_days") or 7),
        "",
        "OIDC_PROVIDER_NAME = %r" % conf.get("oidc_provider_name", "Échange"),
        "OIDC_DISCOVERY_URL = %r" % conf.get("oidc_discovery_url", ""),
        "OIDC_CLIENT_ID = %r" % conf.get("oidc_client_id", ""),
        "OIDC_CLIENT_SECRET = %r" % conf.get("oidc_client_secret", ""),
        "OIDC_REDIRECT_URI = %r" % (conf["public_url"] + "/auth"),
        "OIDC_SCOPE = %r" % conf.get("oidc_scope", "openid profile email"),
    ]
    print("\n".join(lines))


def frontend(conf):
    print("// GÉNÉRÉ par installation/install.sh : ne pas modifier à la main.")
    print("")
    print("// URL de l'API back-end, sans / final")
    print("export const SERVER = '%s/api'" % conf["public_url"])


def systemd(conf):
    back = "%s/backend" % conf["install_dir"].rstrip("/")
    print(
        """[Unit]
Description=Intranet (back-end Flask / gunicorn)
After=network.target postgresql.service

[Service]
User={user}
WorkingDirectory={back}
ExecStart={back}/venv/bin/gunicorn -w {workers} -b {ip}:{port} -n intranet wsgi:app
Restart=on-failure

[Install]
WantedBy=multi-user.target""".format(
            user=conf["system_user"],
            back=back,
            workers=conf["gunicorn_workers"],
            ip=conf["back_listen_ip"],
            port=conf["back_port"],
        )
    )


def nginx(conf):
    dist = "%s/frontend/dist" % conf["install_dir"].rstrip("/")
    body = """    server_name {domain};

    root {dist};
    index index.html;
    client_max_body_size 50m;

    # API back-end (gunicorn) : /api/xxx est relayé vers /xxx
    location /api/ {{
        proxy_pass http://{ip}:{port}/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto {proto};
    }}

    # Fichiers téléversés, liés depuis les pages en /static/upload/…
    location /static/upload/ {{
        alias {upload}/;
    }}

    # Front (SPA Vue) : toute URL inconnue retombe sur index.html
    location / {{
        try_files $uri $uri/ /index.html;
    }}""".format(
        domain=conf["domain"],
        dist=dist,
        upload="%s/backend/static/upload" % conf["install_dir"].rstrip("/"),
        ip=conf["back_listen_ip"],
        port=conf["back_port"],
        proto="https" if is_true(conf, "behind_proxy") else "$scheme",
    )
    print("# GÉNÉRÉ par installation/install.sh : ne pas modifier à la main.")
    if use_tls(conf):
        print(
            """server {{
    listen 80;
    server_name {domain};
    return 301 https://$host$request_uri;
}}

server {{
    listen 443 ssl;
    ssl_certificate {cert};
    ssl_certificate_key {key};

{body}
}}""".format(
                domain=conf["domain"],
                cert=conf["ssl_certificate"],
                key=conf["ssl_certificate_key"],
                body=body,
            )
        )
    else:
        print("server {\n    listen 80;\n\n%s\n}" % body)


COMMANDS = {
    "check": check,
    "shell-vars": shell_vars,
    "backend": backend,
    "frontend": frontend,
    "systemd": systemd,
    "nginx": nginx,
}

if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    COMMANDS[sys.argv[1]](load(sys.argv[2]))
