# Architecture

[← Sommaire](../readme.md)

L'application se compose d'une API JSON (`backend/`) et d'une application monopage (`frontend/`). La production est décrite dans [l'installation](../installation/INSTALL.md).

## Back-end

```mermaid
flowchart TB
    wsgi["wsgi.py (production)<br/>flask run (développement)"] --> server["server.py :: get_app()"]
    server --> config["config.py"]
    config --> yaml[/"installation/config_installation.yaml"/]
    server --> core["core/<br/>fonctions communes"]
    server --> modules["modules/<br/>importés automatiquement"]
    modules --> liste["pages · breves · menu · capsules<br/>bannieres · annuaire · recherche"]
```

### Un module

```mermaid
flowchart LR
    routes["routes.py<br/>adresses, droits"] --> schemas["schemas.py<br/>mise en JSON (marshmallow)"]
    routes --> models["models.py<br/>tables (SQLAlchemy)"]
    schemas --> models
    routes --> core["core/"]
```

`modules/__init__.py` importe `models` et `routes` de chaque sous-dossier. Un module s'enregistre avec `register_module('/prefixe', blueprint)`.

| Module | Préfixe | Rôle |
|---|---|---|
| `pages` | `/pages` | pages, versions, fichiers, orphelines |
| `breves` | `/breves` | brèves et archivage |
| `menu` | `/menu` | menu principal, raccourcis personnels, applications par défaut |
| `capsules` | `/capsules` | capsules et progression de chacun |
| `bannieres` | `/bannieres` | images du bandeau |
| `annuaire` | `/annuaire` | consultation de l'annuaire de tizoutis |
| `recherche` | `/recherche` | recherche plein texte |
| `core/auth` | `/auth` | connexion et sessions ([détail](authentification.md)) |

### Fonctions communes (`core/`)

| Fichier | Contenu |
|---|---|
| `auth/` | LDAP, OpenID, sessions, décorateurs `check_auth` / `check_admin` |
| `saisie.py` | validation des données reçues (`SaisieInvalide` → 400) |
| `utils.py` | date du jour à Paris, texte sans accents, téléversements |
| `contenu.py` | HTML affiché, titre d'une page, liens entre pages |
| `recherche.py` | colonne et requête de recherche plein texte |
| `bdd.py` | ligne créée puis verrouillée (accès simultanés) |
| `groupes.py` | contenus réservés à des groupes LDAP |
| `schemas.py` | base des schémas à contenu HTML |
| `markdown.py` | conversion du Markdown, pour l'import seulement |

## Front-end

```mermaid
flowchart TB
    main["main.js<br/>PrimeVue, Pinia, routeur"] --> app["App.vue<br/>menu, bandeau, notifications"]
    app --> router["router/router.js<br/>contrôle d'accès"]
    router --> vues["modules/*<br/>une vue par écran"]
    vues --> comp["components/<br/>éléments réutilisés"]
    vues --> stores["store/<br/>auth, menu (Pinia)"]
    vues --> api["core/api.js<br/>axios + jeton"]
    stores --> api
    api -->|HTTP JSON| back(["API"])
```

### Écrans

| Adresse | Vue | Accès |
|---|---|---|
| `/` | `accueil/Accueil.vue` | connectés |
| `/login`, `/auth` | `auth/Login.vue`, `auth/RetourOidc.vue` | tous |
| `/recherche?q=` | `recherche/Recherche.vue` | connectés |
| `/annuaire?s=` | `annuaire/Annuaire.vue` | connectés |
| `/mes-pages` | `pages/MesPages.vue` | connectés |
| `/pages-orphelines` | `pages/PagesOrphelines.vue` | administrateurs |
| `/capsules` | `capsules/CapsulesGestion.vue` | administrateurs |
| `/edition/page/:slug?` | `pages/PageEdition.vue` | connectés |
| `/edition/breve/:id?` | `breves/BreveEdition.vue` | connectés |
| `/edition/menu` | `menu/MenuEdition.vue` | connectés |
| `/fichier/<chemin>` | `pages/FichierVue.vue` | connectés |
| `/:slug` | `pages/PageVue.vue` | connectés |

`/:slug` est la dernière route : toute adresse non reconnue désigne une page. Les vues d'édition et de gestion sont chargées à la demande, pour garder l'éditeur hors du paquet principal.

Les droits vérifiés par le routeur ne servent qu'à l'affichage : **l'API les revérifie toujours**.

## Trajet d'une requête

```mermaid
sequenceDiagram
    participant V as Vue
    participant A as core/api.js
    participant N as nginx
    participant R as Route Flask
    participant B as PostgreSQL
    V->>A: api.get('/pages/accueil')
    A->>N: GET /api/pages/accueil + en-tête token
    N->>R: GET /pages/accueil
    R->>B: check_auth : session valide ?
    alt jeton absent ou expiré
        R-->>A: 401 {"err": …}
        A->>A: oublie la session
    else session valide
        R->>B: lit la page
        R-->>V: 200 JSON (schéma marshmallow)
    end
```

En développement, il n'y a pas de nginx : le front appelle directement l'API (`api_url`).

## Contenu des pages et des brèves

Le contenu est enregistré en **HTML**, tel que le produit l'éditeur visuel (Tiptap).

```mermaid
flowchart TD
    ed["EditeurHtml.vue"] -->|"contenu"| put["PUT /pages/slug"]
    put --> db[("contenu")]
    put -->|"premier titre"| titre[("titre")]
    db --> idx[("recherche<br/>colonne calculée")]
    db --> render["render()"]
    render -->|"html"| vue["ContenuMd.vue"]
    vue --> lien{"clic sur un lien"}
    lien -->|"page interne"| routeur["vue-router"]
    lien -->|"fichier téléversé"| fichier["/fichier/…"]
    lien -->|"site externe"| onglet["nouvel onglet"]
```

- `render()` ajoute un identifiant à chaque titre (liens vers une section) et ouvre les liens externes dans un nouvel onglet. Ces ajouts ne sont pas enregistrés.
- Tiptap supprime les balises qu'il ne connaît pas. `core/editeurExtensions.js` ajoute les vidéos, cadres intégrés, ancres et icônes.
- Le HTML **n'est pas filtré** (les rédacteurs sont des agents). La protection repose sur la politique de sécurité envoyée par nginx : aucun script intégré au contenu ne s'exécute.

## Recherche

```mermaid
flowchart LR
    s["saisie"] --> q["requete_recherche()<br/>début de mot ou de racine"]
    t[("titre (poids fort)<br/>+ contenu")] --> v[("colonne tsvector<br/>index GIN")]
    q --> m{"correspondance"}
    v --> m
    m --> r["30 pages et 30 brèves au plus,<br/>par pertinence, avec extraits"]
```

Deux configurations PostgreSQL sans accents sont combinées : `french_unaccent` (racines françaises) et `simple_unaccent` (mots entiers). La colonne `recherche` est calculée par PostgreSQL : ne jamais y écrire.

## Annuaire

L'annuaire lit directement les tables `ann_*` de la base de **tizoutis**, par une seconde connexion en lecture seule (`SQLALCHEMY_BINDS["annuaire"]`). Ses modèles ont leurs propres métadonnées : alembic les ignore. Sans `annuaire_db_name`, l'annuaire est désactivé.

## Choix techniques

| Sujet | Choix |
|---|---|
| PrimeVue | version 4 : la version 5 est sous licence commerciale, ne pas monter de version (idem `@primeuix/themes` 2 et `primeicons` 7) |
| Pilote PostgreSQL | psycopg 3 ; la base doit être en UTF8 |
| Styles | CSS simple sur les variables du thème, sans Sass ni primeflex ; pas de mode sombre |
| Icônes | PrimeIcons et Tabler Icons, au trait uniquement |
| Langue | code, commentaires et interface en français |
