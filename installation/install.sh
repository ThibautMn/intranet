#!/usr/bin/env bash
# =====================================================================
# Installation de l'intranet sur un serveur de production.
#
# Prérequis : installation/config_installation.yaml rempli (voir
# config_installation.yaml.sample), Python 3.11+, Node.js 20+,
# PostgreSQL accessible.
#
# Usage : ./installation/install.sh
# =====================================================================
set -euo pipefail

INSTALL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$INSTALL_DIR")"
BACK="$ROOT/backend"
FRONT="$ROOT/frontend"
CONFIG_YAML="$INSTALL_DIR/config_installation.yaml"
DEPLOY="$INSTALL_DIR/deploy"
GEN="$DEPLOY/generate_configs.py"
PY=python3

if [[ ! -f "$CONFIG_YAML" ]]; then
    echo "Fichier introuvable : $CONFIG_YAML" >&2
    echo "  cp installation/config_installation.yaml.sample installation/config_installation.yaml" >&2
    echo "puis le remplir avant de relancer ce script." >&2
    exit 1
fi

echo "== Vérification de config_installation.yaml =="
"$PY" "$GEN" check "$CONFIG_YAML"

# Charge les valeurs du yaml comme variables shell CFG_*
eval "$("$PY" "$GEN" shell-vars "$CONFIG_YAML")"

if [[ "${CFG_INSTALL_DIR%/}" != "${ROOT%/}" ]]; then
    echo "install_dir (${CFG_INSTALL_DIR}) dans config_installation.yaml ne" >&2
    echo "correspond pas à l'emplacement réel de ce dépôt (${ROOT})." >&2
    echo "C'est ce chemin qui est écrit dans le service systemd et la" >&2
    echo "configuration nginx. Corrigez dans config_installation.yaml :" >&2
    echo "  install_dir: \"${ROOT}\"" >&2
    exit 1
fi

if [[ "$(id -u)" -eq 0 ]]; then
    echo "Ne pas lancer install.sh avec sudo : tout ce qu'il crée (venv," >&2
    echo "config.py, node_modules, dist/...) appartiendrait à root, alors" >&2
    echo "que le service tourne sous l'utilisateur '${CFG_SYSTEM_USER}'." >&2
    echo "Lancez-le en utilisateur normal ; seules la création de la base" >&2
    echo "(si create_db=true) et l'installation du service à la fin" >&2
    echo "demandent sudo." >&2
    exit 1
fi

# Proxy sortant pour pip et npm
if [[ -n "${CFG_HTTP_PROXY:-}" ]]; then
    export http_proxy="$CFG_HTTP_PROXY" HTTP_PROXY="$CFG_HTTP_PROXY"
fi
if [[ -n "${CFG_HTTPS_PROXY:-}" ]]; then
    export https_proxy="$CFG_HTTPS_PROXY" HTTPS_PROXY="$CFG_HTTPS_PROXY"
fi
if [[ -n "${CFG_NO_PROXY:-}" ]]; then
    export no_proxy="$CFG_NO_PROXY" NO_PROXY="$CFG_NO_PROXY"
fi

echo "== Backend : environnement virtuel =="
cd "$BACK"
[[ -x venv/bin/pip ]] || "$PY" -m venv venv
if [[ ! -x venv/bin/pip ]]; then
    echo "venv créé sans pip (paquet python3-venv/python3-pip manquant ?)." >&2
    echo "  sudo apt install -y python3-venv python3-pip" >&2
    echo "puis relancer install.sh." >&2
    exit 1
fi
venv/bin/pip install --upgrade pip
venv/bin/pip install -r requirements.txt

echo "== Backend : config.py =="
( umask 077; "$PY" "$GEN" backend "$CONFIG_YAML" > "$BACK/config.py" )

echo "== Backend : répertoire des fichiers téléversés =="
mkdir -p "$BACK/static/upload"

if [[ "${CFG_CREATE_DB:-false}" == "true" ]]; then
    echo "== PostgreSQL : création du rôle / de la base =="
    sudo -u postgres psql -v ON_ERROR_STOP=1 -tA \
        -c "SELECT 1 FROM pg_roles WHERE rolname = '${CFG_DB_USER}'" | grep -q 1 || \
        sudo -u postgres psql -v ON_ERROR_STOP=1 -v pw="$CFG_DB_PASSWORD" <<SQL
CREATE ROLE "${CFG_DB_USER}" LOGIN PASSWORD :'pw';
SQL
    sudo -u postgres psql -v ON_ERROR_STOP=1 -tA \
        -c "SELECT 1 FROM pg_database WHERE datname = '${CFG_DB_NAME}'" | grep -q 1 || \
        sudo -u postgres psql -v ON_ERROR_STOP=1 \
            -c "CREATE DATABASE \"${CFG_DB_NAME}\" OWNER \"${CFG_DB_USER}\""
else
    echo "== PostgreSQL : create_db=false, base supposée déjà provisionnée =="
fi

echo "== Backend : migrations alembic =="
venv/bin/alembic upgrade head

echo "== Frontend : dépendances et config =="
cd "$FRONT"
"$PY" "$GEN" frontend "$CONFIG_YAML" > "$FRONT/src/config.js"
npm install

echo "== Frontend : build de production =="
npm run build

echo "== Service systemd et reverse proxy nginx =="
"$PY" "$GEN" systemd "$CONFIG_YAML" > "$DEPLOY/intranet.service"
"$PY" "$GEN" nginx "$CONFIG_YAML" > "$DEPLOY/intranet.nginx.conf"

echo
echo "install.sh terminé."
echo "Fichiers générés : backend/config.py, frontend/src/config.js,"
echo "installation/deploy/intranet.service et installation/deploy/intranet.nginx.conf"
echo "(recréés depuis le yaml à chaque exécution — non suivis par git)."
echo
echo "Pour installer/mettre à jour le service systemd (nécessite root) :"
echo "  sudo cp $DEPLOY/intranet.service /etc/systemd/system/intranet.service"
echo "  sudo systemctl daemon-reload"
echo "  sudo systemctl enable --now intranet   # ou 'restart' s'il tourne déjà"
echo
echo "Pour installer le reverse proxy nginx (nécessite root) :"
echo "  sudo cp $DEPLOY/intranet.nginx.conf /etc/nginx/sites-available/intranet.conf"
echo "  sudo ln -sf /etc/nginx/sites-available/intranet.conf /etc/nginx/sites-enabled/intranet.conf"
echo "  sudo nginx -t && sudo systemctl reload nginx"
