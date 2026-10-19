// Adresse d'une page dans l'API, suivie éventuellement d'une sous-ressource
// (ex. adressePage(slug, '/revisions'))
export function adressePage (slug, suite = '') {
  return '/pages/' + encodeURIComponent(slug) + suite
}
