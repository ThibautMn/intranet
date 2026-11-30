# Installation en production

Ce document couvre une première installation, la reprise du contenu de l'ancien intranet (bascule) et les mises à jour.

L'ancien intranet n'a pas de base de données. Ses pages, ses brèves et son menu sont des fichiers sur le disque. La bascule consiste à créer une base neuve, puis à y importer ces fichiers avec `backend/import_ancien_contenu.py`. Ce script lit une copie du contenu placée dans `installation/ancien_intranet/` ; le code de l'ancienne application n'est pas nécessaire.

[← Sommaire](../readme.md)

## Architecture en production

```mermaid
flowchart LR
    nav(["Navigateur"]) -->|HTTPS| proxy["Proxy amont<br/>(facultatif)"]
    proxy --> nginx
    subgraph serveur["Serveur"]
        nginx -->|"/"| dist["frontend/dist"]
        nginx -->|"/static/upload/"| upload[("backend/static/upload")]
        nginx -->|"/api/"| gunicorn["gunicorn<br/>service intranet<br/>127.0.0.1:5001"]
        gunicorn --> upload
    end
    gunicorn --> pg[("PostgreSQL<br/>intranet")]
    gunicorn -.-> tiz[("PostgreSQL<br/>tizoutis")]
    gunicorn -.-> ldap["LDAP"]
    gunicorn -.-> ech["Échange"]
```

Les ports, adresses et chemins viennent de `config_installation.yaml`.

| HTTPS assuré par | Réglages du yaml |
|---|---|
| nginx de ce serveur | `ssl_certificate` et `ssl_certificate_key` renseignés, `behind_proxy: false` |
| un proxy en amont, qui relaie en HTTP sur le port 80 | `behind_proxy: true`, `proxy_ip` renseigné, certificats vides |

En production, `api_url` et `cors_origins` restent vides : le front et l'API partagent le même domaine, et la politique de sécurité bloquerait une autre adresse.

## Les étapes

```mermaid
flowchart TD
    A["1. Installer<br/>install.sh --sans-service"] --> B["2. Geler l'ancien intranet<br/>et copier son contenu"]
    B --> C["Importer<br/>--simulation puis import"]
    C --> D{"Bilan correct ?"}
    D -->|non| B
    D -->|oui| E["3. Mettre en service<br/>install.sh"]
    E --> F["Charger les capsules,<br/>vérifier le site"]
    F --> G{"Problème bloquant ?"}
    G -->|oui| H["4. Retour à l'ancien serveur"]
    G -->|non| I["Après quelques semaines :<br/>nettoyer"]
```

## Prérequis

- Python 3.11+ avec `python3-venv`
- Node.js 20+ et npm
- PostgreSQL 13+ (sur ce serveur ou joignable). La migration `f1c7a2e9d4b3` exécute `CREATE EXTENSION unaccent`. À partir de la version 13, le propriétaire de la base peut le faire lui-même. Sinon, un superutilisateur doit créer l'extension à l'avance : `sudo -u postgres psql -d intranet -c "CREATE EXTENSION unaccent"`. La base doit être encodée en UTF8 : avec une base en SQL_ASCII, ce qui arrive quand le cluster a été initialisé avec la locale C ou POSIX, psycopg 3 renvoie des octets au lieu de texte et les migrations échouent (`TypeError: cannot use a string pattern on a bytes-like object`). `install.sh` la crée donc avec `ENCODING 'UTF8' TEMPLATE template0`, et il faut faire de même pour une base créée à la main.
- nginx
- `rsync`, et un accès en lecture au serveur de l'ancien intranet

## 1. Installer la nouvelle application

1. Cloner le dépôt à son emplacement définitif (par exemple `/opt/intranet`), avec l'utilisateur système qui fera tourner le service.

2. Créer le fichier de configuration et le remplir :

   ```bash
   cp installation/config_installation.yaml.sample installation/config_installation.yaml
   ```

   Ce fichier contient les mots de passe, les clés, les noms de serveur et le proxy. Il est ignoré par git. C'est la seule source de configuration : le back le lit à chaque démarrage et le front au moment du build. Il doit être lisible par l'utilisateur système du service.

3. Lancer l'installation, **sans sudo** (le script appelle lui-même `sudo` quand il en a besoin et demande alors le mot de passe), avec `--sans-service` pour cette première fois :

   ```bash
   ./installation/install.sh --sans-service
   ```

   Le script installe les dépendances du back et du front. Il crée la base si `create_db: true`, applique les migrations et construit le front. Sur une base vide, les migrations qui convertissaient des données existantes (Markdown → HTML, limite des révisions) ne trouvent rien à convertir. C'est normal : l'import de l'étape 2 fait lui-même ces conversions.

4. `--sans-service` laisse de côté le service et nginx : il faut d'abord importer le contenu (étape 2), puis l'ouvrir aux utilisateurs (étape 3).

## 2. Reprendre le contenu de l'ancien intranet

### Où placer le contenu

```
installation/ancien_intranet/      lu par import_ancien_contenu.py (option --source pour un autre dossier)
├── pages/                         pages/ de l'ancien intranet
├── breves/                        breves/ de l'ancien intranet
└── static/menu.json               static/menu.json de l'ancien intranet
backend/static/upload/             static/upload/ de l'ancien intranet (servi tel quel par le nouveau site)
```

Le dossier `installation/ancien_intranet/` existe dans le dépôt (il ne contient qu'un `.gitkeep`) ; ce qu'on y copie est ignoré par git, comme `backend/static/upload/`.

### Ce qui est repris

| Ancien intranet (fichiers) | Nouvelle base / disque |
|---|---|
| `pages/<slug>/current.md`, `current.htm` | table `page` (contenu converti en HTML, titre tiré du premier titre) |
| `pages/<slug>/rev_*.md` | table `page_revision`, seulement les 5 plus récentes |
| `pages/last_updates.json` | « Dernières mises à jour » de l'accueil |
| `breves/<fil>/breves.json` | table `breve` (les brèves des fils autres que `index` sont archivées) |
| `static/menu.json` | menu `principal` |
| `static/upload/` | copié tel quel dans `backend/static/upload/`. Les fichiers de `static/upload/<slug>/` sont rattachés à leur page (table `page_fichier`). |

Pendant la conversion, les liens vers `intranet.pnc.int` et `intra.cevennes-parcnational.net` deviennent relatifs. Il arrive que l'ancienne application ait écrit `<AuthUser …>` à la place du nom de l'auteur : ces auteurs sont importés vides. Les pages sans créateur n'apparaissent dans « Mes pages » de personne, et seul un administrateur peut les supprimer.

Les capsules informatives ne viennent pas de l'ancien intranet : `installation/capsules.py` charge celles rédigées en développement (voir « Le jour de la bascule »). Aucune session n'est reprise : chacun devra se reconnecter.

### Répétition (recommandée)

La même procédure peut être jouée autant de fois que nécessaire avant le jour J, avec une copie du contenu de production placée aux mêmes endroits (voir « Où placer le contenu »). `--remplacer` vide alors les données de l'essai précédent. La répétition permet de vérifier le bilan de l'import et de parcourir le nouveau site sans toucher à l'ancien.

### Le jour de la bascule

Dans les commandes ci-dessous, `ancien-serveur:/chemin/old_intranet` désigne le dossier de l'ancienne application en production, c'est-à-dire celui qui contient `pages/`, `breves/` et `static/`. `/opt/intranet` est le dossier d'installation.

1. **Geler l'ancien intranet.** Prévenir les rédacteurs : toute modification faite après la copie sera perdue.

2. **Copier le contenu** sur le nouveau serveur :

   ```bash
   cd /opt/intranet/installation/ancien_intranet
   mkdir -p static
   rsync -a ancien-serveur:/chemin/old_intranet/pages/           pages/
   rsync -a ancien-serveur:/chemin/old_intranet/breves/          breves/
   rsync -a ancien-serveur:/chemin/old_intranet/static/menu.json static/menu.json
   rsync -a ancien-serveur:/chemin/old_intranet/static/upload/   /opt/intranet/backend/static/upload/
   ```

   Les pages, les brèves et le menu sont copiés dans `installation/ancien_intranet/`, que le script d'import lit par défaut. Les fichiers téléversés, eux, vont directement dans le back : ils doivent être en place **avant** l'import, puisque c'est l'import qui les rattache aux pages. Ils doivent appartenir à l'utilisateur du service (pour l'ajout et la suppression de fichiers depuis le site), et nginx doit pouvoir les lire.

3. **Faire un essai à blanc.** Le script lit et contrôle tout, affiche le bilan et n'enregistre rien :

   ```bash
   cd /opt/intranet/backend
   venv/bin/python import_ancien_contenu.py --simulation
   ```

4. **Importer** :

   ```bash
   venv/bin/python import_ancien_contenu.py
   ```

   L'import se fait en une seule transaction : en cas d'erreur, rien n'est enregistré. Si la base contient déjà des pages ou des brèves (une répétition, par exemple), le script refuse de continuer. Il faut alors ajouter `--remplacer`, qui **vide** les tables `page`, `page_revision`, `page_fichier`, `breve` et le menu `principal` avant de réimporter.

5. **Fichiers copiés après coup.** Si des fichiers sont recopiés plus tard (par un nouveau `rsync` de `static/upload/`), cette commande rattache seulement les nouveaux fichiers aux pages, sans rien modifier d'autre. Elle peut être relancée sans risque :

   ```bash
   venv/bin/python import_ancien_contenu.py --fichiers
   ```

6. **Logins des auteurs.** L'import retrouve dans l'annuaire LDAP le login de chaque auteur de page, d'après son nom : c'est sur ce login que reposent les droits (suppression d'une page par son créateur, « Mes pages »). Les auteurs introuvables sont signalés ; seuls les administrateurs pourront supprimer leurs pages. Si l'annuaire était injoignable pendant l'import (avertissement « annuaire LDAP injoignable »), relancer seulement cette étape, sans risque :

   ```bash
   venv/bin/python import_ancien_contenu.py --logins
   ```

7. **Réinitialiser seulement les pages et les brèves.** Une fois le site en service, pour repartir du contenu de `installation/ancien_intranet/` (après un nouveau `rsync` de ce dossier et de `static/upload/`) sans toucher au reste :

   ```bash
   venv/bin/python import_ancien_contenu.py --contenu-seul --simulation   # contrôle
   venv/bin/python import_ancien_contenu.py --contenu-seul
   ```

   Les pages, leurs révisions et fichiers rattachés, et les brèves sont **vidés puis réimportés** : toute modification faite sur le site depuis est perdue. Les menus (principal, applications par défaut et personnelles) et les capsules ne sont ni lus ni modifiés (`menu.json` est ignoré). Les sessions restent valides. Les fichiers déjà présents dans `static/upload/` ne sont pas supprimés. Faire une sauvegarde de la base avant (`pg_dump`).

## 3. Mettre en service

1. Relancer `./installation/install.sh`, sans option : il installe le service systemd et la configuration nginx (`/etc/systemd/system/intranet.service`, `/etc/nginx/sites-available/intranet.conf` et son lien dans `sites-enabled`), démarre le service et recharge nginx, avec `sudo`.
2. Faire pointer le nom de domaine (ou le reverse proxy en amont) vers le nouveau serveur.
3. Vérifier :
   - la connexion LDAP, et Échange si `oidc_discovery_url` est renseigné ;
   - quelques pages, avec leurs images et leurs fichiers joints ;
   - les brèves de l'accueil ;
   - la recherche ;
   - l'annuaire, si `annuaire_db_name` est renseigné ;
   - l'édition d'une page.
4. Charger les capsules informatives (depuis `backend/`) : `venv/bin/python ../installation/capsules.py --simulation`, puis sans `--simulation` (`--remplacer` si la table en contient déjà, qui les supprime). Elles se modifient ensuite sur `/capsules` (administrateurs).

Les adresses de pages (`/<slug>`) restent les mêmes : les favoris continuent de fonctionner. Les brèves sont toutes sur l'accueil : les anciennes adresses de fils (`/breves/<fil>`) y renvoient. D'autres adresses de l'ancien intranet n'existent plus : `/edit/…`, `/breves/edit/…`, `/breves/histo/…`, `/outils/agendas`, `/static/menu_edit.htm`. L'édition passe désormais par `/edition/…`.

## 4. Retour en arrière et nettoyage

L'import ne modifie pas l'ancien intranet. Tant qu'il n'est pas supprimé, revenir en arrière consiste à rediriger le domaine vers l'ancien serveur, puis à le dégeler. Les modifications faites entre-temps sur le nouveau site seraient alors perdues.

Garder l'ancien serveur, ainsi que le contenu de `installation/ancien_intranet/`, quelques semaines. Ensuite seulement, vider ce dossier sur le serveur (le code de l'ancienne application a été retiré du dépôt le 2026-10-20 ; il reste dans l'historique git).

## Mise à jour

```mermaid
flowchart LR
    A["pg_dump<br/>(sauvegarde)"] --> B["git pull"] --> C["install.sh"]
    C --> D["dépendances, migrations,<br/>build, redémarrage"]
```

Sauvegarder la base avant la mise à jour (certaines migrations ne se défont pas), ainsi que `backend/static/upload/`, qui n'est ni en base ni dans git.

```bash
pg_dump -h localhost -U intranet -Fc intranet > intranet_$(date +%F).dump
git pull
./installation/install.sh   # redémarre aussi le service et recharge nginx
```
