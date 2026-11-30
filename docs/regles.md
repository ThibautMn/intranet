# Règles de fonctionnement

[← Sommaire](../readme.md)

## Droits

Les comptes et les groupes viennent de l'annuaire LDAP. Un **administrateur** est membre d'un des groupes du réglage `admin_groups` (par défaut `admin-intranet`).

| Action | Agent connecté | Auteur | Administrateur |
|---|:-:|:-:|:-:|
| Lire, chercher, consulter l'annuaire | ✅ | ✅ | ✅ |
| Créer ou modifier une page, ajouter ou retirer ses fichiers | ✅ | ✅ | ✅ |
| Supprimer une page | ❌ | ✅ (sous condition) | ✅ |
| Publier une brève | ✅ | ✅ | ✅ |
| Modifier, archiver, désarchiver une brève | ❌ | ✅ | ✅ |
| Supprimer une brève | ❌ | ❌ | ✅ |
| Modifier ses applications personnelles | ✅ | ✅ | ✅ |
| Gérer les bannières | ✅ | ✅ | ✅ |
| Menu complet, applications par défaut | ❌ | ❌ | ✅ |
| Capsules, pages orphelines | ❌ | ❌ | ✅ |

L'auteur est reconnu par son **login LDAP**, jamais par son nom (homonymes, changements de nom). Un contenu importé dont le login est inconnu n'a pas d'auteur : seuls les administrateurs ont les droits de l'auteur.

> Les fichiers de `/static/upload/` sont servis sans contrôle de connexion : qui connaît l'adresse d'un fichier peut le télécharger.

## Pages

### Suppression

```mermaid
flowchart TD
    A["Demande de suppression"] --> B{"Administrateur ?"}
    B -->|oui| OK["Autorisée"]
    B -->|non| C{"Créateur de la page ?"}
    C -->|non| KO["Refusée (403)"]
    C -->|oui| D{"Un autre agent a-t-il enregistré<br/>une version ou joint un fichier ?"}
    D -->|oui| KO
    D -->|non| OK
```

La réponse à la dernière question est mémorisée dans `page.modifiee_par_autres` : l'historique, limité, ne suffirait pas. La suppression d'une page efface ses versions et son dossier de fichiers.

### Historique

```mermaid
flowchart LR
    new["Nouveau texte"] --> courant["Version courante<br/>(page.contenu)"]
    courant -->|"l'ancienne version passe"| rev["Historique<br/>5 versions au plus"]
    rev -->|"la plus ancienne"| bin["supprimée"]
```

Enregistrer sans changer le texte ne crée pas de version.

### Noms réservés

Une page ne peut pas porter le nom d'une adresse déjà utilisée par le site : voir `SLUGS_RESERVES` dans `backend/modules/pages/routes.py`.

### Pages orphelines

Une page est orpheline si aucun lien n'y mène depuis : une autre page, une brève non archivée, un menu ou une application par défaut (adresse ou notice). Les « Dernières mises à jour » ne comptent pas. Le calcul est refait à chaque affichage.

## Capsules informatives

Chaque agent voit **une capsule par jour**. Il parcourt le niveau « nouveaux arrivants », puis le niveau « agents », chacun le nombre de fois réglé.

```mermaid
flowchart TD
    A["Affichage de l'accueil"] --> B{"Une capsule déjà attribuée<br/>aujourd'hui, encore visible ?"}
    B -->|oui| R["Montrer la même"]
    B -->|non| C{"Une capsule créée depuis<br/>ma dernière attribution,<br/>avant aujourd'hui ?"}
    C -->|oui| N["Montrer cette nouveauté<br/>(la séquence ne bouge pas)"]
    C -->|non| D{"Reste-t-il une capsule<br/>après la dernière vue<br/>dans ce passage ?"}
    D -->|oui| S["La montrer"]
    D -->|non| E{"Reste-t-il un passage<br/>dans ce niveau ?"}
    E -->|oui| F["Recommencer au début<br/>du niveau"] --> D
    E -->|non| G{"Y a-t-il un niveau suivant ?"}
    G -->|oui| H["Passer au niveau suivant"] --> D
    G -->|non| Z["Aucune capsule"]
```

| Règle | Détail |
|---|---|
| Changement de jour | à minuit, heure de Paris |
| Jours sans visite | aucune capsule n'est sautée |
| Passages | par niveau : 2 par défaut, `-1` sans fin, `0` niveau désactivé |
| Niveau vide ou terminé | « nouveaux arrivants » est quitté définitivement ; « agents » reprend si on le rouvre |
| Groupes | une capsule réservée à des groupes n'est vue que de leurs membres, administrateurs compris |
| Feuilletage | les flèches montrent toutes les capsules visibles ; la progression avance seulement si on va plus loin que sa position |

## Applications personnelles et par défaut

```mermaid
sequenceDiagram
    actor Admin as Administrateur
    participant API
    actor Agent
    Admin->>API: ajoute une application par défaut (groupes au choix)
    Note over API: enregistrée dans menu_defaut
    Agent->>API: visite suivante (GET /menu/personnel)
    API->>API: concerné et pas encore reçue ?
    API->>API: copie à la fin de ses raccourcis
    API-->>Agent: ses raccourcis
    Note over Agent: il peut la rendre invisible
    Admin->>API: modifie ou supprime le défaut
    Note over Agent: sa copie ne change pas
```

- Chaque application par défaut n'est distribuée **qu'une fois** par agent.
- Si l'adresse figure déjà dans ses raccourcis, elle est comptée comme reçue, sans doublon.
- Au-delà de 50 raccourcis, la distribution attend qu'une place se libère.

## Bannières

- Une image par jour, la même pour tout le monde.
- Les bannières actives sont mélangées sur un cycle d'autant de jours qu'il y en a : chacune paraît une fois par cycle.
- Ajouter, activer ou désactiver une bannière modifie le tirage.
- Sans bannière active, l'image par défaut est affichée.
- « Cadrage » choisit la partie visible en hauteur (0 : haut, 100 : bas).

## Images insérées et fichiers joints

| | Fichiers joints à une page | Images insérées dans un texte | Bannières |
|---|---|---|---|
| Dossier dans `static/upload/` | `<nom de la page>/` | `pages/` ou `breves/` | `bannieres/` |
| Suivi en base | oui (`page_fichier`) | non | oui (`banniere`) |
| Même nom envoyé deux fois | remplacé | jamais (préfixe aléatoire) | jamais (préfixe aléatoire) |
| Supprimé avec son contenu | oui | non | oui |
