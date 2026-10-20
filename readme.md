# Intranet

Intranet du Parc national des Cévennes : pages de documentation, brèves, outils.

## Structure

| Dossier | Rôle |
|---|---|
| `backend/` | API Flask + SQLAlchemy + alembic + marshmallow, base PostgreSQL |
| `frontend/` | Application Vue 3 construite avec Vite |
| `installation/` | Installation sur le serveur de production (`install.sh`, `config_installation.yaml`), et dans `ancien_intranet/` le contenu de l'ancien intranet à importer (non versionné) |

## Développement

Toute la configuration (base, secrets, LDAP, URL…) est dans `installation/config_installation.yaml`, lu directement par le back et par le front :

```bash
cp installation/config_installation.yaml.sample installation/config_installation.yaml
```

En développement, y renseigner au minimum `db_*`, `secret_key`, `api_url`, `cors_origins` et `oidc_redirect_uri` (valeurs de développement indiquées en commentaire dans le fichier).

### Back

```bash
cd backend
make install                  # crée venv/ et installe requirements.txt
make upgrade                  # applique les migrations alembic
make develop                  # API sur http://127.0.0.1:5001
```

Créer une migration après modification des modèles : `make migrate MSG="description"`.

### Front

```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173
npm run build                 # génère dist/
```

### Contenu de l'ancien intranet

L'ancien intranet (Flask, sans base de données) a été retiré du dépôt le 2026-10-20 ; son code reste dans l'historique git. Pour remplir une base de développement avec son contenu :

1. copier dans `installation/ancien_intranet/` ses dossiers `pages/` et `breves/` et son fichier `static/menu.json` ;
2. copier son dossier `static/upload/` dans `backend/static/upload/` ;
3. lancer l'import :

```bash
cd backend
venv/bin/python import_ancien_contenu.py --simulation   # bilan, rien n'est enregistré
venv/bin/python import_ancien_contenu.py               # ajouter --remplacer si la base contient déjà du contenu
```

Le contenu de ces deux dossiers est ignoré par git.

## Production

Voir [`installation/INSTALL.md`](installation/INSTALL.md).
