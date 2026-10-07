# Intranet

Intranet du Parc national des Cévennes : pages de documentation, brèves, outils.

## Structure

| Dossier | Rôle |
|---|---|
| `backend/` | API Flask + SQLAlchemy + alembic + marshmallow, base PostgreSQL |
| `frontend/` | Application Vue 3 construite avec Vite |
| `installation/` | Installation sur le serveur de production (`install.sh`, `config_installation.yaml`) |

Les autres fichiers et dossiers à la racine (`server.py`, `routes/`, `utils/`, `templates/`, `static/`, `config.py`, `makefile`, `requirements.txt`…) sont l'**ancienne application**. Ils sont conservés tant que le nouveau back et le nouveau front ne sont pas opérationnels, puis seront supprimés.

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

## Production

Voir [`installation/INSTALL.md`](installation/INSTALL.md).
