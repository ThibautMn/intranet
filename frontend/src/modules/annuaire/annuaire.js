import api from '@/core/api'

// Appels à l'annuaire (base de tizoutis, lecture seule)

// l'annuaire est-il configuré côté back ? (une seule requête par chargement de l'application)
let actif = null
export function annuaireActif () {
  if (actif === null) {
    actif = api.get('/annuaire/config')
      .then(({ data }) => data.enabled)
      .catch(() => false)
  }
  return actif
}

// paramètres répétés params=1&params=2 (axios écrirait params[]=…)
export function parametres (ids, autres = {}) {
  const p = new URLSearchParams(autres)
  ids.forEach((id) => p.append('params', id))
  return p
}

// télécharge un export (le jeton de session passe dans l'en-tête, d'où le blob)
export async function telecharge (url, params, nomFichier) {
  const { data } = await api.get(url, { params, responseType: 'blob' })
  const lien = document.createElement('a')
  lien.href = URL.createObjectURL(data)
  lien.download = nomFichier
  lien.click()
  URL.revokeObjectURL(lien.href)
}

// identifiants des critères de l'adresse (?s=12 ou ?s=12&s=34)
export function idsCriteres (s) {
  return [s ?? []].flat().map(Number).filter(Boolean)
}
