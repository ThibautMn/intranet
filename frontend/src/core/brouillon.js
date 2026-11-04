import { computed, ref } from 'vue'

import { copieProfonde } from '@/core/listes'

// Copie de travail d'une donnée enregistrée : `valeur` se modifie librement,
// `modifie` dit si elle diffère de ce qui a été pris en dernier par `prend`.
export function useBrouillon (initiale = []) {
  const valeur = ref(copieProfonde(initiale))
  const reference = ref(JSON.stringify(valeur.value))
  const modifie = computed(() => JSON.stringify(valeur.value) !== reference.value)

  function prend (donnees) {
    valeur.value = copieProfonde(donnees)
    reference.value = JSON.stringify(valeur.value)
  }

  return { valeur, modifie, prend }
}
