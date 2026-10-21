import api from '@/core/api'

// clés des valeurs conservées pendant l'aller-retour chez le fournisseur
const CLE_STATE = 'intranet:oidc_state'
const CLE_RETOUR = 'intranet:oidc_retour'
const CLE_VERIFIER = 'intranet:oidc_verifier'
const CLE_SILENCIEUX = 'intranet:oidc_silencieux'
// connexion silencieuse déjà tentée dans cet onglet depuis la dernière
// connexion (sessionStorage) : une seule tentative, donc pas de boucle
const CLE_TENTEE = 'intranet:oidc_tentee'

// base64url sans remplissage, comme l'exige PKCE (RFC 7636)
const base64url = (octets) =>
  btoa(String.fromCharCode(...octets)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')

// accès au stockage du navigateur, qui peut être refusé (navigation privée…)
function lit (stockage, cle) {
  try {
    return stockage.getItem(cle)
  } catch (err) {
    return null
  }
}

function ecrit (stockage, cle, valeur) {
  try {
    if (valeur === null) stockage.removeItem(cle)
    else stockage.setItem(cle, valeur)
  } catch (err) {
    // sans stockage, la connexion silencieuse n'est simplement pas tentée
  }
}

// configuration OpenID du back, lue une fois (null si l'API ne répond pas)
let config = null
export async function configOidc () {
  if (!config) config = api.get('/auth/oidc/config').then(({ data }) => data, () => null)
  return config
}

// redirige le navigateur vers le fournisseur OpenID (« Échange »). PKCE : le
// fournisseur ne reçoit que l'empreinte du `code_verifier`, qui ne quitte le
// navigateur qu'à l'échange du code ; un code intercepté est donc inutilisable.
// `silencieux` : sans aucune page chez le fournisseur (prompt=none)
export async function demarreOidc (retour, { silencieux = false } = {}) {
  const state = crypto.randomUUID()
  const verifier = base64url(crypto.getRandomValues(new Uint8Array(32)))
  const empreinte = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier))
  const { data } = await api.get('/auth/oidc/authorize', {
    params: {
      state,
      code_challenge: base64url(new Uint8Array(empreinte)),
      ...(silencieux ? { silencieux: 1 } : {})
    }
  })
  sessionStorage.setItem(CLE_STATE, state)
  sessionStorage.setItem(CLE_VERIFIER, verifier)
  sessionStorage.setItem(CLE_RETOUR, retour || '/')
  ecrit(sessionStorage, CLE_SILENCIEUX, silencieux ? '1' : null)
  window.location.assign(data.url)
}

// tente de connecter sans interaction un visiteur déjà connecté à Échange,
// une fois par onglet entre deux connexions (une session expirée est donc
// rouverte tant qu'on est connecté à Échange). Retourne vrai si le
// navigateur part chez le fournisseur (qui le renverra sur /auth avec un
// code ou une erreur).
export async function tenteOidcSilencieux (retour) {
  if (lit(sessionStorage, CLE_TENTEE)) return false
  ecrit(sessionStorage, CLE_TENTEE, '1')
  if (lit(sessionStorage, CLE_TENTEE) !== '1') return false // stockage refusé : pas de boucle possible
  const conf = await configOidc()
  if (!conf?.enabled) return false
  try {
    await demarreOidc(retour, { silencieux: true })
    return true
  } catch (err) {
    return false
  }
}

// connecté : une prochaine perte de session pourra être rattrapée.
// déconnexion : pas de tentative avant le départ vers la déconnexion d'Échange.
export function autoriseOidcSilencieux (autorise) {
  ecrit(sessionStorage, CLE_TENTEE, autorise ? null : '1')
}

// vérifie le `state` renvoyé par le fournisseur ; retourne la page où revenir,
// le `code_verifier` à joindre au code et si la demande était silencieuse
// (null si le state ne correspond pas à celui de la demande)
export function termineOidc (state) {
  const attendu = sessionStorage.getItem(CLE_STATE)
  const verifier = sessionStorage.getItem(CLE_VERIFIER)
  const retour = sessionStorage.getItem(CLE_RETOUR) || '/'
  const silencieux = sessionStorage.getItem(CLE_SILENCIEUX) === '1'
  for (const cle of [CLE_STATE, CLE_VERIFIER, CLE_RETOUR, CLE_SILENCIEUX]) sessionStorage.removeItem(cle)
  return attendu && attendu === state && verifier ? { retour, verifier, silencieux } : null
}
