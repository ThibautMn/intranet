// Liens vers le Nextcloud « Échange » (origine : celle de ECHANGE).
// Seul un lien de partage public (/s/<jeton>) est lisible par tous : les
// adresses de l'application Fichiers ou WebDAV demandent une session Échange et
// les droits sur le fichier.

// null : pas une adresse d'Échange ; { video } : adresse directe du fichier
// partagé ; { video: null } : adresse d'Échange qui n'est pas un partage
export function lienEchange (adresse, origine) {
  let url
  try {
    url = new URL(/^https?:\/\//i.test(adresse) ? adresse : 'https://' + adresse)
  } catch {
    return null
  }
  if (!origine || url.host !== new URL(origine).host) return null
  const partage = url.pathname.match(/^((?:\/index\.php)?\/s\/[\w-]+)(?:\/download)?\/?$/)
  return { video: partage ? `${origine}${partage[1]}/download` : null }
}
