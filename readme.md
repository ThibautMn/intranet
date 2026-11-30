# Intranet du Parc national des Cévennes

L'intranet réunit les brèves, les pages de documentation, l'annuaire et les liens vers les applications internes. Il est réservé aux agents connectés (comptes de l'annuaire LDAP).

## Vue d'ensemble

```mermaid
flowchart LR
    agent(["Agent<br/>(navigateur)"])

    subgraph serveur["Serveur de l'intranet"]
        nginx["nginx"]
        front["frontend/<br/>application Vue 3"]
        back["backend/<br/>API Flask (gunicorn)"]
        upload[("Fichiers téléversés<br/>backend/static/upload/")]
    end

    base[("PostgreSQL<br/>base intranet")]
    tizoutis[("PostgreSQL<br/>base de tizoutis")]
    ldap["Annuaire LDAP<br/>(Active Directory)"]
    echange["Échange<br/>(Nextcloud, OpenID)"]

    agent --> nginx
    nginx -->|"/"| front
    nginx -->|"/api/"| back
    nginx -->|"/static/upload/"| upload
    back --> base
    back -->|"lecture seule<br/>(annuaire)"| tizoutis
    back -->|"comptes et groupes"| ldap
    back -->|"vérifie la connexion"| echange
    back --> upload
    agent -.->|"redirection de connexion"| echange
```

## Documentation

| Document | Pour qui | Contenu |
|---|---|---|
| [Guide d'utilisation](docs/utilisation.md) | agents, rédacteurs, administrateurs | se connecter, lire, chercher, rédiger, administrer |
| [Règles de fonctionnement](docs/regles.md) | administrateurs, développeurs | droits, capsules, applications par défaut, bannières, historique des pages |
| [Architecture](docs/architecture.md) | développeurs | organisation du back et du front, trajet d'une requête, contenu, recherche |
| [Données](docs/donnees.md) | développeurs | tables de la base et leurs liens, migrations |
| [Authentification](docs/authentification.md) | développeurs, service informatique | LDAP, Échange, sessions |
| [API](docs/api.md) | développeurs | liste des routes et de leurs droits |
| [Développement](docs/developpement.md) | développeurs | poste de développement, configuration, conventions |
| [Installation](installation/INSTALL.md) | service informatique | production, reprise de l'ancien intranet, mises à jour |

## Structure du dépôt

| Dossier | Rôle |
|---|---|
| `backend/` | API Flask + SQLAlchemy + alembic + marshmallow, base PostgreSQL |
| `frontend/` | Application Vue 3 construite avec Vite (PrimeVue, Pinia, Tiptap) |
| `installation/` | Installation en production (`install.sh`), configuration, contenu de l'ancien intranet à importer |
| `docs/` | Documentation |

## Démarrage rapide (développement)

```bash
cp installation/config_installation.yaml.sample installation/config_installation.yaml
# y renseigner db_*, secret_key, api_url, cors_origins, ldap_*

cd backend && make install && make upgrade && make develop   # API sur le port 5001
cd frontend && npm install && npm run dev                    # http://localhost:5173
```

Le détail est dans [Développement](docs/developpement.md).
