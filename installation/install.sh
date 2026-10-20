#!/usr/bin/env bash
# =====================================================================
# Installation de l'intranet sur un serveur de production.
#
# Prérequis : installation/config_installation.yaml rempli (voir
# config_installation.yaml.sample), Python 3.11+, Node.js 20+,
# PostgreSQL accessible.
#
# Usage : ./installation/install.sh [--sans-service]
#   --sans-service : ne pas installer ni (re)démarrer le service systemd
#                    et nginx (première installation, avant l'import).
#
# Les commandes qui nécessitent root sont lancées avec sudo : le mot de
# passe de l'utilisateur est demandé au moment voulu.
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

SANS_SERVICE=false
for arg in "$@"; do
    case "$arg" in
        --sans-service) SANS_SERVICE=true ;;
        *) echo "Option inconnue : $arg" >&2
           echo "Usage : $0 [--sans-service]" >&2
           exit 1 ;;
    esac
done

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
    echo "node_modules, dist/...) appartiendrait à root, alors" >&2
    echo "que le service tourne sous l'utilisateur '${CFG_SYSTEM_USER}'." >&2
    echo "Lancez-le en utilisateur normal : il appelle lui-même sudo pour" >&2
    echo "la création de la base (si create_db=true) et l'installation du" >&2
    echo "service et de nginx à la fin." >&2
    exit 1
fi

if ! command -v sudo >/dev/null; then
    echo "sudo est introuvable : il est nécessaire pour installer le service." >&2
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

echo "== Backend : répertoire des fichiers téléversés =="
mkdir -p "$BACK/static/upload"

if [[ "${CFG_CREATE_DB:-false}" == "true" ]]; then
    echo "== PostgreSQL : création du rôle / de la base (sudo) =="
    sudo -v
    sudo -u postgres psql -v ON_ERROR_STOP=1 -tA \
        -c "SELECT 1 FROM pg_roles WHERE rolname = '${CFG_DB_USER}'" | grep -q 1 || \
        sudo -u postgres psql -v ON_ERROR_STOP=1 -v pw="$CFG_DB_PASSWORD" <<SQL
CREATE ROLE "${CFG_DB_USER}" LOGIN PASSWORD :'pw';
SQL
    sudo -u postgres psql -v ON_ERROR_STOP=1 -tA \
        -c "SELECT 1 FROM pg_database WHERE datname = '${CFG_DB_NAME}'" | grep -q 1 || \
        sudo -u postgres psql -v ON_ERROR_STOP=1 \
            -c "CREATE DATABASE \"${CFG_DB_NAME}\" OWNER \"${CFG_DB_USER}\" ENCODING 'UTF8' TEMPLATE template0"
else
    echo "== PostgreSQL : create_db=false, base supposée déjà provisionnée =="
fi

echo "== Backend : migrations alembic =="
venv/bin/alembic upgrade head

echo "== Frontend : dépendances =="
cd "$FRONT"
npm install

echo "== Frontend : build de production =="
npm run build

echo "== Service systemd et reverse proxy nginx =="
"$PY" "$GEN" systemd "$CONFIG_YAML" > "$DEPLOY/intranet.service"
"$PY" "$GEN" nginx "$CONFIG_YAML" > "$DEPLOY/intranet.nginx.conf"

if [[ "$SANS_SERVICE" == "true" ]]; then
    echo
    echo "install.sh terminé (--sans-service : service et nginx non installés)."
    echo "Fichiers générés : installation/deploy/intranet.service et"
    echo "installation/deploy/intranet.nginx.conf. Relancer install.sh sans"
    echo "--sans-service pour les installer."
    exit 0
fi

echo "== Installation du service systemd (sudo) =="
sudo -v
sudo cp "$DEPLOY/intranet.service" /etc/systemd/system/intranet.service
sudo systemctl daemon-reload
sudo systemctl enable intranet
sudo systemctl restart intranet

echo "== Installation de la configuration nginx (sudo) =="
sudo cp "$DEPLOY/intranet.nginx.conf" /etc/nginx/sites-available/intranet.conf
sudo ln -sf /etc/nginx/sites-available/intranet.conf /etc/nginx/sites-enabled/intranet.conf
sudo nginx -t
sudo systemctl reload nginx

echo
echo "install.sh terminé : service intranet (re)démarré, nginx rechargé."
echo "Le back et le front lisent directement config_installation.yaml"
echo "(le front au moment du build : relancer install.sh après modification)."
echo "Fichiers générés : installation/deploy/intranet.service et"
echo "installation/deploy/intranet.nginx.conf (recréés depuis le yaml à chaque"
echo "exécution — non suivis par git)."
