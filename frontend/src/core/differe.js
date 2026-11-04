// Enregistrement différé : `planifie(cle, action)` lance `action` une fois la
// valeur stabilisée (un nouvel appel pour la même clé pendant `delai` ms
// remplace le précédent) ; `annule(cle)` abandonne l'appel en attente.
// Les minuteries ne sont pas vidées au démontage : un réglage fait juste avant
// de quitter la page est quand même enregistré.
export function useDiffere (delai = 500) {
  const minuteries = {}

  function annule (cle) {
    clearTimeout(minuteries[cle])
    delete minuteries[cle]
  }

  function planifie (cle, action) {
    annule(cle)
    minuteries[cle] = setTimeout(() => {
      delete minuteries[cle]
      action()
    }, delai)
  }

  return { planifie, annule }
}
