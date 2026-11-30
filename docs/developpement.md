# Développement

[← Sommaire](../readme.md)

## Prérequis

Python 3.11+ avec `python3-venv`, Node.js 20+ et npm, PostgreSQL 13+, et un accès au réseau interne pour joindre le LDAP.

## Configuration

Un seul fichier, `installation/config_installation.yaml` (ignoré par git, car il contient des secrets), sert au développement comme à la production.

```mermaid
flowchart LR
    yaml[/"config_installation.yaml"/]
    yaml -->|"au démarrage"| back["backend/config.py"]
    yaml -->|"au lancement et au build"| front["frontend/vite.config.js"]
    yaml -->|"à l'installation"| gen["deploy/generate_configs.py"]
    gen --> sys["service systemd"]
    gen --> ng["configuration nginx"]
```

Après modification : redémarrer le back, relancer ou reconstruire le front.

```bash
cp installation/config_installation.yaml.sample installation/config_installation.yaml
```

| Clés | Valeur en développement |
|---|---|
| `db_*` | base PostgreSQL locale |
| `secret_key` | chaîne aléatoire |
| `api_url` | `http://127.0.0.1:5001` |
| `cors_origins` | `http://localhost:5173,http://127.0.0.1:5173` |
| `ldap_*` | annuaire LDAP |
| `oidc_*` | facultatif ; `oidc_redirect_uri: http://localhost:5173/auth`, à déclarer dans Nextcloud |
| `annuaire_db_*` | facultatif (base de tizoutis) |

Chaque clé est commentée dans le modèle. Un nouveau réglage s'ajoute au `.sample`, puis se lit dans `config.py` ou `vite.config.js`.

## Base de données

La base doit être en **UTF8** :

```bash
sudo -u postgres psql -c "CREATE ROLE intranet LOGIN PASSWORD '…'"
sudo -u postgres psql -c "CREATE DATABASE intranet OWNER intranet ENCODING 'UTF8' TEMPLATE template0"
```

## Lancer l'application

```bash
cd backend
make install      # crée venv/ et installe requirements.txt
make upgrade      # applique les migrations
make develop      # API sur le port 5001
```

```bash
cd frontend
npm install
npm run dev       # http://localhost:5173
npm run build     # génère dist/
```

```mermaid
flowchart LR
    nav(["Navigateur"]) -->|"port 5173"| vite["Vite"]
    nav -->|"port 5001"| flask["Flask"]
    vite -->|"relaie /static/upload/"| flask
    flask --> pg[("PostgreSQL")]
```

## Remplir la base avec l'ancien contenu

L'ancien intranet (Flask, sans base de données) a été retiré du dépôt le 2026-10-20 ; son code reste dans l'historique git.

1. Copier dans `installation/ancien_intranet/` ses dossiers `pages/` et `breves/` et son fichier `static/menu.json`.
2. Copier son dossier `static/upload/` dans `backend/static/upload/`.
3. Importer :

```bash
cd backend
venv/bin/python import_ancien_contenu.py --simulation   # bilan, rien n'est enregistré
venv/bin/python import_ancien_contenu.py                # --remplacer si la base contient déjà du contenu
venv/bin/python ../installation/capsules.py             # capsules rédigées
```

| Option | Effet |
|---|---|
| `--source DOSSIER` | autre dossier que `installation/ancien_intranet/` |
| `--simulation` | n'enregistre rien |
| `--remplacer` | vide pages, brèves et menu principal avant d'importer |
| `--contenu-seul` | réimporte seulement pages et brèves |
| `--fichiers` | rattache seulement les fichiers présents aux pages |
| `--logins` | retrouve seulement les logins des auteurs dans le LDAP |

## Ajouter une fonctionnalité

```mermaid
flowchart TD
    A["backend/modules/x/models.py"] --> B["make migrate puis make upgrade"]
    B --> C["schemas.py"]
    C --> D["routes.py<br/>register_module + check_auth"]
    D --> E["frontend/src/modules/x/"]
    E --> F["router.js"]
    F --> G["si nouvelle adresse à la racine :<br/>SLUGS_RESERVES"]
    G --> H["mettre à jour docs/"]
```

## Conventions

**Partout** : code, commentaires, identifiants et textes d'interface en français. Aucun secret dans un fichier versionné. Les conventions suivent le projet voisin tizoutis.

**Back**

- Réutiliser `core/` : `corps_json()` et les contrôles de `core/saisie.py`, `televerse_image`, `ligne_verrouillee`, `ReserveAuxGroupes`.
- Ajouter une version de page avec `Page.ajoute_revision()` uniquement.
- Comparer les logins, jamais les noms.
- Dans un script, importer `server` avant tout module `core.*` ou `modules.*` (imports circulaires).

**Front**

- Appels à l'API par `core/api.js` ; chargement d'une vue avec `useChargement()` et `EtatChargement.vue`.
- Messages et confirmations avec `useToast()` et `useConfirm()`, jamais `window.confirm`.
- Onglets avec `components/Onglets.vue` ; titre d'onglet avec `meta.titre` ou `titreOnglet()`.
- Aucun script intégré ni `eval` : la politique de sécurité de production les bloque.
- Toute nouvelle ressource externe (police, API sur un autre domaine…) s'ajoute à `CSP` dans `deploy/generate_configs.py`.
- Prévoir des textes et des boutons lisibles pour les utilisateurs presbytes (classe `dialogue-large`).

## Vérifications

Le projet n'a pas de tests automatisés. Avant de livrer : `npm run build`, puis essai dans le navigateur avec un compte ordinaire et un compte administrateur.
