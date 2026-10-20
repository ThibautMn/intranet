import api from '@/core/api'

// clés des valeurs conservées pendant l'aller-retour chez le fournisseur
const CLE_STATE = 'intranet:oidc_state'
const CLE_RETOUR = 'intranet:oidc_retour'
const CLE_VERIFIER = 'intranet:oidc_verifier'

// base64url sans remplissage, comme l'exige PKCE (RFC 7636)
const base64url = (octets) =>
  btoa(String.fromCharCode(...octets)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')

// redirige le navigateur vers le fournisseur OpenID (« Échange »). PKCE : le
// fournisseur ne reçoit que l'empreinte du `code_verifier`, qui ne quitte le
// navigateur qu'à l'échange du code ; un code intercepté est donc inutilisable.
export async function demarreOidc (retour) {
  const state = crypto.randomUUID()
  const verifier = base64url(crypto.getRandomValues(new Uint8Array(32)))
  const empreinte = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier))
  sessionStorage.setItem(CLE_STATE, state)
  sessionStorage.setItem(CLE_VERIFIER, verifier)
  sessionStorage.setItem(CLE_RETOUR, retour || '/')
  const { data } = await api.get('/auth/oidc/authorize', {
    params: { state, code_challenge: base64url(new Uint8Array(empreinte)) }
  })
  window.location.assign(data.url)
}

// vérifie le `state` renvoyé par le fournisseur ; retourne la page où revenir
// et le `code_verifier` à joindre au code (null si le state ne correspond pas
// à celui de la demande)
export function termineOidc (state) {
  const attendu = sessionStorage.getItem(CLE_STATE)
  const verifier = sessionStorage.getItem(CLE_VERIFIER)
  const retour = sessionStorage.getItem(CLE_RETOUR) || '/'
  for (const cle of [CLE_STATE, CLE_VERIFIER, CLE_RETOUR]) sessionStorage.removeItem(cle)
  return attendu && attendu === state && verifier ? { retour, verifier } : null
}
