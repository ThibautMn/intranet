// Déplace d'un cran (sens -1 ou 1) l'élément `index` de `liste`, sur place.
// Renvoie faux, sans rien changer, s'il est déjà à l'extrémité.
export function deplaceDans (liste, index, sens) {
  const cible = index + sens
  if (cible < 0 || cible >= liste.length) return false
  const [element] = liste.splice(index, 1)
  liste.splice(cible, 0, element)
  return true
}

// Copie indépendante de `valeur` (clone JSON). Marche sur les proxys réactifs de Vue,
// contrairement à `structuredClone`.
export function copieProfonde (valeur) {
  return JSON.parse(JSON.stringify(valeur))
}
