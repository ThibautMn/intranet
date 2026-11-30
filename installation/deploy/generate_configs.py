#!/usr/bin/env python3
"""
Outil de installation/install.sh : vérifie installation/config_installation.yaml
et en tire le service systemd et la configuration nginx.

Le back (backend/config.py) et le front (frontend/vite.config.js) lisent le
yaml eux-mêmes, sans passer par ce script. Celui-ci garde un petit parseur
sans dépendance car install.sh en a besoin avant la création du venv.

Usage : generate_configs.py <commande> [config_installation.yaml]

Commandes :
    check       vérifie que les valeurs obligatoires sont renseignées
    shell-vars  affiche les valeurs sous forme de variables shell CFG_*
    systemd     affiche le service systemd
    nginx       affiche la configuration nginx
"""

import os
import re
import shlex
import sys

CONFIG_YAML = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "config_installation.yaml",
)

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


def load(path=CONFIG_YAML):
    if not os.path.isfile(path):
        sys.exit(
            "Fichier introuvable : %s\n"
            "  cp installation/config_installation.yaml.sample "
            "installation/config_installation.yaml\n"
            "puis le remplir." % path
        )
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
    for key in ("api_url", "oidc_redirect_uri", "oidc_post_logout_redirect_uri"):
        if conf.get(key) and not re.match(r"^https?://", conf[key]):
            errors.append("%s : doit commencer par http:// ou https://" % key)
    for key in ("back_port", "db_port", "gunicorn_workers", "session_days", "session_max_days", "front_dev_port"):
        if conf.get(key) and not conf[key].isdigit():
            errors.append("%s : nombre entier attendu" % key)
    if bool(conf.get("ssl_certificate")) != bool(conf.get("ssl_certificate_key")):
        errors.append("ssl_certificate et ssl_certificate_key vont ensemble")
    if is_true(conf, "behind_proxy") and not re.match(r"^[0-9a-fA-F.:]+(/[0-9]+)?$", conf.get("proxy_ip", "")):
        errors.append("proxy_ip : adresse (ou plage CIDR) du proxy amont, obligatoire quand behind_proxy: true")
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


# Politique de sécurité du site (SPA et API). Les scripts ne viennent que du
# site lui-même : un script inline ou un attribut on…= placé dans le contenu
# d'une page (HTML non filtré) n'est pas exécuté. Le build Vite n'a aucun
# script inline ; les styles inline restent permis (PrimeVue, éditeur). Images,
# vidéos et cadres externes (YouTube…) sont autorisés pour le contenu.
CSP = "; ".join((
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob: https: http:",
    "media-src 'self' blob: https: http:",
    "frame-src 'self' https:",
    "font-src 'self' data:",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'self'",
))


def _entetes(conf, csp, retrait):
    """
    Directives add_header communes. nginx n'hérite pas des add_header du
    niveau supérieur dans un bloc location qui en déclare : chaque location
    qui en a besoin les reprend toutes.
    """
    entetes = [
        ("X-Content-Type-Options", "nosniff"),
        ("Referrer-Policy", "strict-origin-when-cross-origin"),
        ("X-Frame-Options", "SAMEORIGIN"),
        ("Content-Security-Policy", csp),
    ]
    if use_tls(conf):
        entetes.append(("Strict-Transport-Security", "max-age=31536000"))
    return "\n".join(
        '%sadd_header %s "%s" always;' % ((retrait,) + entete) for entete in entetes)


def _relais(conf):
    """
    En-têtes transmis à gunicorn par les locations de l'API
    """
    return "\n".join("        proxy_set_header %s %s;" % entete for entete in (
        ("Host", "$host"),
        ("X-Real-IP", "$remote_addr"),
        ("X-Forwarded-For", "$proxy_add_x_forwarded_for"),
        ("X-Forwarded-Proto", "https" if is_true(conf, "behind_proxy") else "$scheme"),
    ))


def _ip_reelle(conf):
    """
    Derrière un proxy amont, toutes les requêtes viendraient de lui : nginx
    reprend l'adresse du client qu'il transmet, sans quoi la limite de
    connexion s'appliquerait à tout le monde à la fois.
    """
    if not is_true(conf, "behind_proxy"):
        return ""
    return """
    # adresse réelle du client, transmise par le proxy amont
    set_real_ip_from %s;
    real_ip_header X-Forwarded-For;
""" % conf["proxy_ip"]


def nginx(conf):
    dist = "%s/frontend/dist" % conf["install_dir"].rstrip("/")
    body = """    server_name {domain};

    root {dist};
    index index.html;
    client_max_body_size 50m;

{entetes}
{ip_reelle}
    # Connexion par mot de passe : tentatives limitées par adresse (5 par
    # minute, 10 d'affilée tolérées), contre l'essai de mots de passe en
    # série et le verrouillage volontaire de comptes AD. Au-delà : 429.
    location = /api/auth/login {{
        limit_req zone=intranet_login burst=10 nodelay;
        limit_req_status 429;
        proxy_pass http://{ip}:{port}/auth/login;
{relais}
    }}

    # API back-end (gunicorn) : /api/xxx est relayé vers /xxx
    location /api/ {{
        proxy_pass http://{ip}:{port}/;
{relais}
    }}

    # Fichiers téléversés, liés depuis les pages en /static/upload/…
    # N'importe quel agent peut en déposer : un fichier HTML, SVG ou XML est
    # isolé (CSP sandbox : origine à part, aucun script), sans quoi il
    # s'exécuterait sous le domaine de l'intranet et lirait la session.
    # Les autres fichiers (PDF…) n'ont pas de CSP, que certaines visionneuses
    # ne supportent pas.
    location /static/upload/ {{
        alias {upload}/;
{entetes_upload}
    }}

    # Fichiers du front, renommés à chaque build : un fichier disparu doit
    # répondre 404, et non index.html
    location /assets/ {{
        try_files $uri =404;
    }}

    # index.html désigne les fichiers du build en cours : toujours revalidé
    location = /index.html {{
        add_header Cache-Control "no-cache" always;
{entetes_index}
    }}

    # Front (SPA Vue) : toute URL inconnue retombe sur index.html
    location / {{
        try_files $uri $uri/ /index.html;
    }}""".format(
        domain=conf["domain"],
        dist=dist,
        entetes=_entetes(conf, CSP, " " * 4),
        entetes_upload=_entetes(conf, "$intranet_csp_upload", " " * 8),
        entetes_index=_entetes(conf, CSP, " " * 8),
        upload="%s/backend/static/upload" % conf["install_dir"].rstrip("/"),
        ip_reelle=_ip_reelle(conf),
        relais=_relais(conf),
        ip=conf["back_listen_ip"],
        port=conf["back_port"],
    )
    print("# GÉNÉRÉ par installation/install.sh : ne pas modifier à la main.")
    # CSP des fichiers téléversés selon leur extension ; vide : en-tête omis
    # zone de la limite des tentatives de connexion (voir /api/auth/login)
    print("""
limit_req_zone $binary_remote_addr zone=intranet_login:10m rate=5r/m;

map $uri $intranet_csp_upload {
    default "";
    ~*\\.(html?|xhtml|xml|svgz?)$ "sandbox";
}
""")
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
    "systemd": systemd,
    "nginx": nginx,
}

if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    COMMANDS[sys.argv[1]](load(*sys.argv[2:]))
