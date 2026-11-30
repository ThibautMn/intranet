# Données

[← Sommaire](../readme.md)

## Base de l'intranet

Il n'y a **pas de table des utilisateurs** : les comptes viennent de l'annuaire LDAP. Les contenus gardent le nom de l'auteur (affichage) et son login (droits).

### Contenus

```mermaid
erDiagram
    page ||--o{ page_revision : "versions (5 au plus)"
    page ||--o{ page_fichier : "fichiers joints"

    page {
        int id PK
        string slug UK "adresse de la page"
        string titre
        text contenu "HTML"
        datetime date_creation
        string auteur_creation
        string login_creation
        datetime date_modification
        string auteur_modification
        string login_modification
        bool modifiee_par_autres
        datetime date_signalement "dernières mises à jour"
        tsvector recherche "calculée"
    }
    page_revision {
        int id PK
        int page_id FK
        text contenu
        datetime date
        string auteur
        string login
    }
    page_fichier {
        int id PK
        int page_id FK
        string nom "unique par page"
        datetime date_ajout
        string auteur
    }
    breve {
        int id PK
        string titre "peut être vide"
        text contenu "HTML"
        string auteur
        string login
        datetime date_publication
        bool archivee
        tsvector recherche "calculée"
    }
    banniere {
        int id PK
        string fichier
        int position
        bool active
        int cadrage "0 à 100"
        string auteur
        datetime date_creation
    }
```

### Menus, capsules et sessions

Les traits en pointillés sont des liens logiques, sans clé étrangère.

```mermaid
erDiagram
    menu_defaut }o..o{ menu_personnel : "defauts_recus"
    capsule_niveau ||..o{ capsule : "niveau"
    capsule ||..o{ capsule_suivi : "dernière vue"

    menu {
        int id PK
        string code UK "principal"
        jsonb contenu "arbre du menu"
        datetime date_modification
        string auteur_modification
    }
    menu_personnel {
        string login PK
        jsonb contenu "liste de liens"
        int_array defauts_recus
        datetime date_modification
    }
    menu_defaut {
        int id PK
        int position
        jsonb lien
        string_array groupes "vide : tous"
    }
    capsule {
        int id PK
        string niveau
        int position
        string titre
        text contenu "HTML"
        string_array groupes "vide : tous"
        bool active
        string auteur
        datetime date_creation
        datetime date_modification
    }
    capsule_niveau {
        string niveau PK
        int nb_cycles "-1 sans fin, 0 désactivé"
    }
    capsule_suivi {
        string login PK
        string niveau
        int cycle
        int capsule_id
        int position
        date date_vue
        int nouvelle_id
        datetime vu_le
    }
    auth_session {
        string token PK
        string login
        jsonb userdata "nom, groupes, e-mail"
        datetime date_creation
        datetime expiration
        text oidc_id_token
    }
```

### Format d'un menu

```mermaid
flowchart TD
    m["menu : liste d'éléments"] --> l["lien<br/>type, label, target, open_ext"]
    m --> g["groupe<br/>type, label, columns"]
    g --> c["colonnes : listes d'éléments"]
    c --> l
    c --> g
    l -.-> opt["facultatifs : icone, description,<br/>notice, desactive"]
```

La profondeur est limitée à 6 niveaux (`PROFONDEUR_MAX`).

## Annuaire (base de tizoutis, lecture seule)

```mermaid
erDiagram
    ann_entite ||--o| ann_correspondant : "est un"
    ann_entite ||--o| ann_entreprise : "est un"
    ann_entite ||--o| ann_commune : "est une"
    ann_entite ||--o{ ann_relations : "contient"
    ann_entite ||--o{ ann_relations : "appartient à"

    ann_entite {
        int id PK
        string type_entite
        string nom_complet
        string observations
    }
    ann_relations {
        int id_parent PK
        int id_enfant PK
    }
    ann_correspondant {
        int id_entite PK
        string fonction
        string email
    }
    ann_entreprise {
        int id_entite PK
        string nom_gerant
        string email
    }
    ann_commune {
        int id_entite PK
        string code_postal
        string email
    }
```

Seules les colonnes principales figurent ici (voir `modules/annuaire/models.py`). Ces tables appartiennent à tizoutis, qui les crée et les modifie.

## Migrations

```bash
cd backend
make migrate MSG="description"   # génère une migration d'après les modèles
make upgrade                     # applique les migrations
```

Relire la migration générée avant de l'appliquer. Certaines migrations transforment les données **sans retour arrière** (passage au HTML `b7c1d94e52a0`, limite de l'historique `d3a9f61c2b07`…) : sauvegarder la base (`pg_dump`) avant une mise à jour.
