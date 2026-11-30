# Authentification

[← Sommaire](../readme.md)

Deux moyens de connexion, qui aboutissent à la même session. Dans les deux cas le compte et ses groupes sont lus dans l'annuaire LDAP ; aucun compte n'est créé par l'intranet.

## Identifiant et mot de passe (LDAP)

```mermaid
sequenceDiagram
    actor U as Agent
    participant F as Front
    participant A as API
    participant L as LDAP
    U->>F: identifiant, mot de passe
    F->>A: POST /auth/login
    A->>L: connexion avec ces identifiants
    L-->>A: acceptée, compte et groupes
    A->>A: ouvre une session
    A-->>F: token, userdata
    F->>F: garde le token (localStorage)
```

Un mot de passe vide n'est jamais envoyé à l'annuaire. En production, nginx limite cette route à 5 tentatives par minute et par adresse (10 d'affilée tolérées).

Avec `only_oidc_connexion: true` (et OpenID activé), le formulaire est masqué et la route refusée.

## Échange (OpenID Connect avec PKCE)

```mermaid
sequenceDiagram
    actor U as Agent
    participant F as Front
    participant A as API
    participant E as Échange
    participant L as LDAP
    F->>F: crée state et code_verifier (sessionStorage)
    F->>A: GET /auth/oidc/authorize (state, code_challenge)
    A-->>F: adresse d'Échange
    F->>E: redirection du navigateur
    U->>E: s'identifie (si nécessaire)
    E-->>F: retour sur /auth (code, state)
    F->>F: vérifie le state
    F->>A: POST /auth/oidc/callback (code, code_verifier)
    A->>E: échange le code (secret client)
    E-->>A: jeton, identité (userinfo)
    A->>L: cherche preferred_username (compte de service)
    L-->>A: compte et groupes
    A-->>F: token, userdata
```

La personne est retrouvée **par son login uniquement**, jamais par son adresse e-mail, qu'un utilisateur d'Échange peut en général modifier.

À déclarer dans le client OpenID de Nextcloud :

| Réglage Nextcloud | Valeur | Clé du yaml |
|---|---|---|
| URL de redirection | `<public_url>/auth` | `oidc_redirect_uri` |
| *Logout redirect URIs* | `<public_url>/login` | `oidc_post_logout_redirect_uri` |

## Connexion automatique

```mermaid
flowchart TD
    A["Page réservée, sans session<br/>(ou session perdue)"] --> B{"Déjà tentée dans cet onglet<br/>depuis la dernière connexion ?"}
    B -->|oui| L["Page de connexion"]
    B -->|non| C{"OpenID activé ?"}
    C -->|non| L
    C -->|oui| D["Redirection vers Échange<br/>prompt=none"]
    D --> E{"Connecté à Échange ?"}
    E -->|oui| OK["Session ouverte,<br/>retour à la page demandée"]
    E -->|"non : login_required"| L
```

Une seule tentative par onglet entre deux connexions : il ne peut pas y avoir de boucle de redirections.

## Sessions

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Ouverte : connexion
    Ouverte --> Expiree : SESSION_DAYS sans requête
    Ouverte --> Expiree : SESSION_MAX_DAYS après la connexion
    Ouverte --> Fermee : POST /auth/logout
    Expiree --> [*] : purgée à la prochaine connexion
    Fermee --> [*]
    state "Expirée" as Expiree
    state "Fermée" as Fermee
```

Chaque requête repousse l'expiration, sans dépasser la durée maximale.

| Réglage | Défaut | Effet |
|---|---|---|
| `session_days` | 7 | durée sans activité |
| `session_max_days` | 30 | durée maximale, même avec activité |
| `admin_groups` | `admin-intranet` | groupes administrateurs |

- Une session par navigateur, enregistrée dans `auth_session`.
- Le jeton voyage dans l'en-tête HTTP `token`.
- Les **groupes sont lus à la connexion** : un changement de groupe prend effet à la connexion suivante.

## Déconnexion

Le front n'a pas de bouton de déconnexion : on se déconnecte depuis Échange, ce qui **ne ferme pas** la session intranet en cours ; elle vit jusqu'à son expiration. La route `POST /auth/logout` existe toujours : elle ferme la session et renvoie l'adresse de déconnexion d'Échange, mais le front ne l'appelle plus.

## Protéger une route

```python
@check_auth()                      # tout agent connecté
@check_auth(groups=["SI"])         # membres du groupe, et administrateurs
@check_admin()                     # administrateurs
```

L'utilisateur est alors disponible dans `g.user` (`login`, `name`, `groups`, `mail`, `is_admin`).

| Réponse | Cause |
|---|---|
| `401 {"err": "not authentified"}` | jeton absent |
| `401 {"err": "invalid auth"}` | jeton inconnu ou expiré |
| `403 {"err": "invalid groups"}` | droits insuffisants |

## Routes ouvertes

`/`, `/auth/login`, `/auth/oidc/*`, `/auth/reconnect`, `/auth/logout`, `/annuaire/config`, ainsi que les fichiers de `/static/upload/`.
