// Élément visé par la partie « #nom » d'une adresse : une ancre posée dans
// l'éditeur (<a name>) ou un titre (identifiant ajouté par le back) ; null si
// `racine` n'en contient pas.
export function cibleAncre (racine, hash) {
  let nom = hash.slice(1)
  if (!nom) return null
  try {
    nom = decodeURIComponent(nom)
  } catch {
    // « % » isolé : le nom est pris tel quel
  }
  return [...racine.querySelectorAll('[id], a[name]')]
    .find((element) => element.id === nom || element.getAttribute('name') === nom) ?? null
}
