import { ref } from 'vue'

// État du chargement des données d'une vue, affiché par EtatChargement.vue :
// 'charge' | 'ok' | 'absent' (réponse 404, si demandé) | 'erreur'
//   const { etat, charge } = useChargement()
//   onMounted(() => charge(async () => { liste.value = (await api.get('/…')).data }))
export function useChargement (initial = 'charge') {
  const etat = ref(initial)

  // `lecture` : fonction asynchrone qui range elle-même les données reçues ;
  // avec `absent`, une erreur 404 (axios) donne l'état 'absent' au lieu de 'erreur'
  async function charge (lecture, { absent = false } = {}) {
    etat.value = 'charge'
    try {
      await lecture()
      etat.value = 'ok'
    } catch (err) {
      etat.value = absent && err.response?.status === 404 ? 'absent' : 'erreur'
    }
  }

  return { etat, charge }
}
