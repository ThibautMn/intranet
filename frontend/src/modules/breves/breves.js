// Adresse d'un dépôt de brèves dans l'API, suivie éventuellement d'une sous-ressource
export function adresseDepot (depot, suite = '') {
  return '/breves/' + encodeURIComponent(depot) + suite
}

// route qui affiche les brèves d'un dépôt : celles du dépôt « index » sont sur l'accueil
export function routeDepot (depot) {
  return depot === 'index' ? { name: 'accueil' } : { name: 'breves', params: { depot } }
}
