# API

[← Sommaire](../readme.md)

API JSON. En production elle est servie sous `<public_url>/api`, en développement sur le port 5001. Le jeton de session se transmet dans l'en-tête `token`. Les erreurs ont la forme `{"err": "…"}`. Le détail des données attendues et renvoyées est dans la docstring de chaque route.

**Accès** : 🌐 ouvert · 👤 connecté · ✍️ auteur ou administrateur · 🔒 administrateur

## Général et authentification

| Méthode | Adresse | Accès | Rôle |
|---|---|:-:|---|
| GET | `/` | 🌐 | état de l'API |
| POST | `/auth/login` | 🌐 | connexion par mot de passe |
| GET | `/auth/oidc/config` | 🌐 | OpenID activé ? |
| GET | `/auth/oidc/authorize` | 🌐 | adresse de connexion chez Échange |
| POST | `/auth/oidc/callback` | 🌐 | ouvre la session après Échange |
| POST | `/auth/reconnect` | 🌐 | restaure une session à partir du jeton |
| POST | `/auth/logout` | 🌐 | ferme la session |
| GET | `/auth/me` | 👤 | utilisateur connecté |

## Pages

| Méthode | Adresse | Accès | Rôle |
|---|---|:-:|---|
| GET | `/pages/` | 👤 | liste ; `?signalees=N` : dernières mises à jour |
| GET | `/pages/mes-pages` | 👤 | pages créées et modifiées par moi |
| GET | `/pages/orphelines` | 🔒 | pages sans lien entrant |
| POST | `/pages/images` | 👤 | image à insérer dans une page |
| GET | `/pages/<slug>` | 👤 | une page |
| PUT | `/pages/<slug>` | 👤 | crée ou modifie |
| DELETE | `/pages/<slug>` | ✍️ | supprime ([conditions](regles.md#suppression)) |
| GET | `/pages/<slug>/droits` | 👤 | puis-je la supprimer ? |
| GET | `/pages/<slug>/revisions` | 👤 | versions précédentes |
| GET | `/pages/<slug>/revisions/<id>` | 👤 | une version |
| POST | `/pages/<slug>/fichiers` | 👤 | joint un fichier |
| DELETE | `/pages/<slug>/fichiers/<id>` | 👤 | retire un fichier |

## Brèves

| Méthode | Adresse | Accès | Rôle |
|---|---|:-:|---|
| GET | `/breves` | 👤 | brèves publiées (`limite`, `debut`) |
| GET | `/breves/mes-breves` | 👤 | les miennes (toutes pour un administrateur) |
| GET | `/breves/<id>` | 👤 | une brève |
| POST | `/breves` | 👤 | publie |
| PUT | `/breves/<id>` | ✍️ | modifie |
| POST | `/breves/images` | 👤 | image à insérer dans une brève |
| POST | `/breves/<id>/archive` | ✍️ | archive |
| DELETE | `/breves/<id>/archive` | ✍️ | désarchive |
| DELETE | `/breves/<id>` | 🔒 | supprime |

## Menus

| Méthode | Adresse | Accès | Rôle |
|---|---|:-:|---|
| GET | `/menu/<code>` | 👤 | un menu (`principal`) |
| PUT | `/menu/<code>` | 🔒 | enregistre un menu |
| GET | `/menu/personnel` | 👤 | mes raccourcis (distribue les défauts) |
| PUT | `/menu/personnel` | 👤 | enregistre mes raccourcis |
| GET | `/menu/defauts` | 🔒 | applications par défaut |
| PUT | `/menu/defauts` | 🔒 | enregistre les applications par défaut |
| GET | `/menu/groupes` | 🔒 | groupes LDAP proposés |

## Capsules

| Méthode | Adresse | Accès | Rôle |
|---|---|:-:|---|
| GET | `/capsules/du-jour` | 👤 | capsule du jour (fait avancer la progression) |
| GET | `/capsules/visibles` | 👤 | toutes celles que je peux voir |
| POST | `/capsules/<id>/vue` | 👤 | note une capsule feuilletée |
| GET | `/capsules` | 🔒 | toutes, avec les passages |
| POST | `/capsules` | 🔒 | crée |
| PUT | `/capsules/<id>` | 🔒 | modifie |
| DELETE | `/capsules/<id>` | 🔒 | supprime |
| POST | `/capsules/ordre` | 🔒 | réordonne un niveau |
| PUT | `/capsules/cycles` | 🔒 | nombre de passages |
| GET | `/capsules/groupes` | 🔒 | groupes LDAP proposés |

## Bannières

| Méthode | Adresse | Accès | Rôle |
|---|---|:-:|---|
| GET | `/bannieres/du-jour` | 👤 | image du jour |
| GET | `/bannieres` | 👤 | toutes |
| POST | `/bannieres` | 👤 | ajoute une image |
| PUT | `/bannieres/<id>` | 👤 | activation, cadrage |
| DELETE | `/bannieres/<id>` | 👤 | supprime |

## Annuaire et recherche

| Méthode | Adresse | Accès | Rôle |
|---|---|:-:|---|
| GET | `/annuaire/config` | 🌐 | annuaire activé ? |
| GET | `/annuaire/entites/<nom>` | 👤 | autocomplétion (`type`) |
| GET | `/annuaire/lib_entites` | 👤 | libellés (`params`) |
| GET | `/annuaire/entites` | 👤 | recherche (`params`), export (`format=csv` ou `vcard`) |
| GET | `/annuaire/entite/<id>` | 👤 | une fiche (`format=vcard`) |
| GET | `/recherche/` | 👤 | pages et brèves (`q`) |
