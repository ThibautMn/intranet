import { ref } from 'vue'

import api from '@/core/api'

// dernière bannière du jour lue, gardée dans le navigateur pour l'afficher dès
// le chargement de la page, avant la réponse de l'API
const CLE = 'intranet:banniere'

function lueEnCache () {
  try {
    const valeur = localStorage.getItem(CLE)
    return valeur === null ? undefined : JSON.parse(valeur)
  } catch (err) {
    return undefined
  }
}

// bannière du jour du bandeau (EnTete), partagée avec la page de gestion qui
// la recharge après chaque changement ; null : image par défaut ; undefined :
// pas encore connue (le bandeau reste sans image plutôt que de montrer un
// instant l'image par défaut)
export const banniereDuJour = ref(lueEnCache())

export async function chargeBanniereDuJour () {
  try {
    banniereDuJour.value = (await api.get('/bannieres/du-jour')).data.banniere
  } catch (err) {
    if (banniereDuJour.value === undefined) banniereDuJour.value = null
    return
  }
  try {
    localStorage.setItem(CLE, JSON.stringify(banniereDuJour.value))
  } catch (err) {
    // sans stockage, le bandeau attendra la réponse de l'API à chaque chargement
  }
}
