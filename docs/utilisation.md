# Guide d'utilisation

[← Sommaire](../readme.md)

## Se connecter

Tout l'intranet est réservé aux agents connectés.

```mermaid
flowchart TD
    A["J'ouvre l'intranet"] --> B{"Session intranet<br/>encore valide ?"}
    B -->|oui| OK["J'arrive sur la page demandée"]
    B -->|non| C{"Déjà connecté<br/>à Échange ?"}
    C -->|oui| OK
    C -->|non| D["Page de connexion"]
    D -->|"Se connecter avec Échange"| OK
    D -->|"identifiant et mot de passe"| OK
```

- Selon le réglage du serveur, seul le bouton « Se connecter avec Échange » peut être proposé.
- Il n'y a pas de bouton de déconnexion : on se déconnecte depuis Échange. La session intranet déjà ouverte reste valable jusqu'à son expiration (7 jours sans visite par défaut, 30 jours au plus).

## L'écran d'accueil

```mermaid
flowchart TB
    menu["Barre du haut : menu · recherche · boutons · mon nom"]
    bandeau["Bandeau : une image différente chaque jour"]
    menu ~~~ bandeau
    bandeau ~~~ gauche
    bandeau ~~~ centre
    bandeau ~~~ droite
    gauche["<b>À gauche</b><br/><br/>Annuaire<br/><br/>Dernières mises à jour"]
    centre["<b>Au centre</b><br/><br/>Capsule du jour<br/><br/>Brèves, de la plus récente<br/>à la plus ancienne"]
    droite["<b>À droite</b><br/><br/>Applications personnelles"]
```

### Boutons de la barre du haut

| Icône | Action | Visible par |
|---|---|---|
| imprimante | imprimer la page affichée | tous |
| fichier avec un « + » | ajouter une page | tous |
| fichier | « Mes pages » (mes pages et mes brèves) | tous |
| curseurs | modifier le menu (liens personnels, bannières…) | tous |
| chaîne | pages orphelines | administrateurs |
| ampoule | gestion des capsules | administrateurs |

## Trouver une information

- **Menu** : les rubriques de la barre du haut.
- **Recherche** : elle parcourt les pages et les brèves, sans tenir compte des accents ni des majuscules. Le début d'un mot suffit (« cong » trouve « congés »).

| Saisie | Résultat |
|---|---|
| `congés formation` | contient les deux mots |
| `congés OR formation` | contient l'un ou l'autre |
| `formation -sécurité` | contient « formation » mais pas « sécurité » |
| `"compte rendu"` | l'expression exacte, en mots entiers |

### Annuaire

Saisir un nom dans l'encart « Annuaire » : agent, entreprise, commune ou groupe.

- Choisir un groupe affiche ses membres.
- Avec plusieurs critères, on obtient les éléments communs à tous.
- Pour chaque liste de résultats : écrire à tous, copier les adresses, exporter en CSV ou en VCard.

Les fiches ne se modifient pas ici, mais dans **tizoutis**.

### Capsule du jour

Chaque jour, un court conseil s'affiche au-dessus des brèves. Les flèches de l'encart permettent de feuilleter les autres capsules.

## Rédiger une page

Tout agent connecté peut créer et modifier les pages.

```mermaid
flowchart TD
    A["Ajouter une page<br/>(ou Modifier la page)"] --> B["Donner un nom<br/>(nouvelle page)"]
    B --> C["Écrire le texte"]
    C --> D["Cocher « Signaler la modification »<br/>(facultatif)"]
    D --> E["Enregistrer"]
    E --> F["Page publiée"]
    E -.->|"si cochée"| G["Dernières mises à jour<br/>de l'accueil"]
    F -->|"Insérer un fichier"| H["Pièces jointes"]
```

- **Le nom** forme l'adresse de la page (`/nom_de_la_page`) : lettres sans accent, chiffres, `-` et `_`. Il ne change plus ensuite.
- **Le titre** de la page est le premier titre du texte.
- **L'éditeur** propose : taille et couleur du texte, listes, citations, alignement, liens, ancres, images (par adresse ou depuis l'ordinateur), vidéos intégrées, tableaux, icônes et smileys.
- **Les pièces jointes** s'ajoutent avec le bouton « Insérer un fichier », une fois la page enregistrée une première fois (50 Mo au plus par fichier). Si un texte est sélectionné, il devient un lien vers le fichier.
- **L'historique** garde les 5 versions précédentes, en bas de l'éditeur. « Charger dans l'éditeur » puis « Enregistrer » rétablit une version.
- **Supprimer** : possible pour un administrateur, ou pour le créateur de la page tant que personne d'autre ne l'a modifiée.

Une page est **orpheline** quand aucun lien (autre page, brève, menu) n'y mène : pensez à la relier. Les vôtres sont signalées dans « Mes pages ».

## Publier une brève

```mermaid
stateDiagram-v2
    [*] --> Publiee : ajouter une brève
    Publiee --> Archivee : archiver
    Archivee --> Publiee : décocher « Archivée »
    Publiee --> [*] : supprimer (administrateur)
    state "Publiée sur l'accueil" as Publiee
    state "Archivée (conservée, invisible)" as Archivee
```

- Le titre est facultatif.
- Seuls l'auteur et les administrateurs peuvent modifier, archiver ou désarchiver une brève.
- Modifier une brève change sa date de publication : elle repasse en tête de liste.
- On archive depuis l'éditeur de la brève ; on désarchive depuis « Mes pages », onglet « Mes brèves ».

## Personnaliser : « Modifier le menu »

| Onglet | Ce qu'on y fait | Visible par | Enregistrement |
|---|---|---|---|
| Applications personnelles | ses propres raccourcis (50 au plus), affichés à droite de l'accueil | tous | bouton « Enregistrer » |
| Applications par défaut | raccourcis ajoutés à tout le monde ou à des groupes | administrateurs | bouton « Enregistrer » |
| Menu complet | le menu de la barre du haut | administrateurs | bouton « Enregistrer » |
| Bannières | images du bandeau : ajouter, cadrer, activer, supprimer | tous | automatique |

Un raccourci a un nom, une adresse, et au choix une icône, une description et une notice. On ne supprime pas un raccourci personnel déjà enregistré : on le rend **invisible**.

## Administrer les capsules

Page « Capsules informatives » (icône ampoule), réservée aux administrateurs.

- Deux onglets : **nouveaux arrivants** et **agents**.
- Pour chaque capsule : titre, texte, position, état actif, groupes destinataires (aucun groupe = tout le monde).
- Pour chaque niveau : le nombre de passages, ou « En boucle ». 0 désactive le niveau.
- Les flèches changent l'ordre d'affichage.

L'ordre dans lequel chacun les voit est expliqué dans les [règles de fonctionnement](regles.md#capsules-informatives).
