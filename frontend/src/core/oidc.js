import api from '@/core/api'

// clés des valeurs conservées pendant l'aller-retour chez le fournisseur
const CLE_STATE = 'intranet:oidc_state'
const CLE_RETOUR = 'intranet:oidc_retour'

// redirige le navigateur vers le fournisseur OpenID (« Échange »)
export async function demarreOidc (retour) {
  const state = crypto.randomUUID()
  sessionStorage.setItem(CLE_STATE, state)
  sessionStorage.setItem(CLE_RETOUR, retour || '/')
  const { data } = await api.get('/auth/oidc/authorize', { params: { state } })
  window.location.assign(data.url)
}

// vérifie le `state` renvoyé par le fournisseur et retourne la page où revenir
// (null si le state ne correspond pas à celui de la demande)
export function termineOidc (state) {
  const attendu = sessionStorage.getItem(CLE_STATE)
  const retour = sessionStorage.getItem(CLE_RETOUR) || '/'
  sessionStorage.removeItem(CLE_STATE)
  sessionStorage.removeItem(CLE_RETOUR)
  return attendu && attendu === state ? retour : null
}
